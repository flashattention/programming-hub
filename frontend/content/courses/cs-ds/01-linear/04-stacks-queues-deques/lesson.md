---
title: "스택·큐·덱: 원형 버퍼, 단조 구조, 호출 스택"
summary: "넣고 빼는 위치만으로 정의되는 추상 자료형인 스택·큐·덱을 배우고, 같은 큐를 리스트·두 스택·원형 버퍼로 구현했을 때의 차이를 비교합니다. CPython deque 와 Rust VecDeque 의 실제 구조, 단조 스택·단조 큐로 O(n²) 문제를 O(n)으로 푸는 기법, 그리고 재귀가 쓰는 호출 스택의 한계까지 다룹니다."
duration: 50
level: 초급
tags: [stack, queue, deque, ring-buffer, monotonic-stack, call-stack]
requiresKey: false
objectives:
  - 추상 자료형(인터페이스)과 구현을 구분하고 스택·큐·덱의 연산 규칙을 설명할 수 있다
  - 원형 버퍼로 큐를 구현하는 방법(인덱스 순환, 가득 참/빔 구분)을 설명할 수 있다
  - 언어별 표준 큐·덱의 내부 구조를 알고 list.pop(0) 같은 함정을 피할 수 있다
  - 단조 스택·단조 큐를 적용해 '다음 큰 값', '구간 최댓값' 문제를 O(n)으로 풀 수 있다
  - 호출 스택의 한계를 이해하고 깊은 재귀를 명시적 스택으로 바꿀 수 있다
---

## 왜 필요한가요?

웹훅 처리 워커가 있습니다. 들어온 이벤트를 파이썬 리스트에 쌓고, 앞에서부터 꺼내 처리합니다.

```python
pending = []
def on_event(e): pending.append(e)
def worker():
    while pending:
        handle(pending.pop(0))     # 맨 앞에서 꺼내기
```

평소에는 대기열이 수십 개라 문제가 없습니다. 어느 날 외부 장애가 풀리면서 이벤트 50만 건이 한꺼번에 밀려들자 워커의 CPU 가 100% 에 붙었는데, 정작 처리 속도는 평소보다 훨씬 느렸습니다. `pop(0)` 은 꺼낼 때마다 나머지 원소를 모두 한 칸씩 당기므로, 대기열이 길수록 꺼내는 비용 자체가 커집니다. 50만 건을 모두 처리하려면 원소 이동만 1,000억 번이 넘습니다. `collections.deque` 와 `popleft()` 로 바꾸자 문제가 사라졌습니다.

또 다른 장면입니다. 사용자가 올린 JSON 을 재귀 함수로 검사하는 API 에, 누군가 `[[[[...]]]]` 처럼 10만 단계로 중첩된 문서를 보냈습니다. 서버는 `RecursionError` 로 요청을 실패시켰고, 다른 언어로 짠 서비스였다면 스택 오버플로로 프로세스 전체가 죽었을 수도 있습니다.

둘 다 "넣고 빼는 위치"에 대한 자료구조 문제입니다. 이 강의는 스택·큐·덱을 인터페이스와 구현으로 나눠 이해하고, 실제 시스템에서 이것들이 어떤 모습인지 봅니다.

## 핵심 개념 1: 인터페이스와 구현은 다르다

스택·큐·덱은 **추상 자료형(ADT, Abstract Data Type)** 입니다. 어떤 연산을 지원하는지만 정의하고, 메모리에 어떻게 놓을지는 정하지 않습니다.

| ADT | 규칙 | 핵심 연산 | 쓰임 |
|---|---|---|---|
| 스택(stack) | 후입선출(LIFO) | push, pop, peek (모두 한쪽 끝) | 호출 스택, 되돌리기(undo), 괄호 짝 검사, DFS |
| 큐(queue) | 선입선출(FIFO) | enqueue(뒤), dequeue(앞) | 작업 대기열, BFS, 버퍼, 메시지 큐 |
| 덱(deque) | 양쪽 끝 모두 | 양 끝 push/pop | 슬라이딩 윈도, 작업 훔치기(work stealing), 최근 N개 |

같은 큐를 여러 방식으로 구현할 수 있고, 구현에 따라 비용이 완전히 달라집니다. 앞 장면의 `pop(0)` 리스트도 "큐 인터페이스"는 만족했지만 구현이 나빴던 것입니다.

**스택** 은 동적 배열이면 충분합니다. 끝에서만 넣고 빼므로 `append`·`pop` 이 분할 상환 O(1) 이고 캐시 효율도 좋습니다. 파이썬에서는 `list` 가 곧 스택입니다.

**큐** 는 양쪽 끝을 모두 써야 하므로 단순 배열로는 한쪽이 O(n) 이 됩니다. 해법은 세 가지입니다.

1. **연결 리스트**: 앞에서 빼고 뒤(tail)에 붙이면 O(1). 하지만 원소마다 할당과 포인터 추적 비용이 듭니다(앞 강의).
2. **스택 두 개**: 넣을 때는 `inbox` 에, 뺄 때 `outbox` 가 비어 있으면 `inbox` 를 통째로 뒤집어 옮깁니다. 각 원소는 최대 두 번 이동하므로 분할 상환 O(1) 입니다. 함수형 언어의 불변 큐가 이 방식을 씁니다.
3. **원형 버퍼**: 배열 하나에서 시작 위치를 움직입니다. 실무 표준입니다.

```python
class TwoStackQueue:
    def __init__(self):
        self.inbox, self.outbox = [], []
    def enqueue(self, x):
        self.inbox.append(x)
    def dequeue(self):
        if not self.outbox:                 # 비었을 때만 한 번에 옮김
            while self.inbox:
                self.outbox.append(self.inbox.pop())
        return self.outbox.pop()            # 비어 있으면 IndexError
```

## 핵심 개념 2: 원형 버퍼

**원형 버퍼(ring buffer, circular buffer)** 는 고정 크기 배열의 끝과 처음을 이어 붙였다고 보고, `head`(꺼낼 위치)와 `tail`(넣을 위치)을 계속 앞으로 돌립니다. 원소는 움직이지 않고 인덱스만 움직이므로 양 끝 연산이 모두 O(1) 이고, 메모리가 연속이라 캐시 효율도 좋습니다.

```mermaid
flowchart LR
    subgraph buf["용량 8 배열"]
        s0["0: ·"] --- s1["1: ·"] --- s2["2: A ← head"] --- s3["3: B"] --- s4["4: C"] --- s5["5: ← tail"] --- s6["6: ·"] --- s7["7: ·"]
    end
    s7 -. "다음은 0번으로 돌아감" .-> s0
```

```python
class RingQueue:
    def __init__(self, capacity):
        self.buf = [None] * capacity
        self.head = 0          # 꺼낼 위치
        self.size = 0          # 현재 원소 수

    def push(self, x):
        if self.size == len(self.buf):
            raise OverflowError("가득 참")       # 또는 2배로 키워 재배치
        tail = (self.head + self.size) % len(self.buf)
        self.buf[tail] = x
        self.size += 1

    def pop(self):
        if self.size == 0:
            raise IndexError("비어 있음")
        x = self.buf[self.head]
        self.buf[self.head] = None              # 참조를 끊어 GC 가 회수하게
        self.head = (self.head + 1) % len(self.buf)
        self.size -= 1
        return x
```

### 흔한 실수: 가득 참과 비어 있음을 구분하지 못함

`head` 와 `tail` 두 인덱스만 저장하면, 가득 찬 상태와 빈 상태 모두 `head == tail` 이 되어 구분할 수 없습니다. 해법은 위처럼 **원소 수(size)를 따로 저장** 하거나, **한 칸을 항상 비워 두어** "tail 다음이 head 면 가득 참"으로 정의하는 것입니다.

> [!TIP]
> 용량을 2의 거듭제곱으로 잡으면 `% capacity` 대신 `& (capacity - 1)` 로 인덱스를 계산할 수 있습니다. 나눗셈보다 훨씬 싼 비트 연산입니다. 성능에 민감한 원형 버퍼(리눅스 커널의 `kfifo`, 많은 ring buffer 라이브러리)가 이 방식을 씁니다. 해시 테이블 크기를 2의 거듭제곱으로 두는 것도 같은 이유입니다(다음 강의).

### 표준 라이브러리는 어떻게 하나

| 구현 | 내부 구조 | 비고 |
|---|---|---|
| Python `collections.deque` | 원소 64개짜리 **블록들의 이중 연결 리스트** | 양 끝 O(1), 중간 인덱싱은 O(n). `maxlen` 지정 시 반대쪽이 자동으로 버려짐 |
| Rust `VecDeque` | 늘어나는 원형 버퍼 | 가득 차면 재할당. `make_contiguous` 로 연속 슬라이스를 얻을 수 있음 |
| Java `ArrayDeque` | 늘어나는 원형 배열 | 스택·큐 모두 `Stack`·`LinkedList` 보다 권장됨 |
| Go 채널(버퍼 있는) | 고정 크기 원형 버퍼 + 대기 고루틴 목록 | 가득 차면 보내는 쪽이 블록 → 자연스러운 배압 |

CPython 의 `deque` 는 원형 버퍼가 아니라 **블록 연결 리스트** 라는 점이 흥미롭습니다. 원소 하나마다 노드를 만드는 대신 64칸짜리 블록을 이어서, 연결 리스트의 "재할당 없는 성장"과 배열의 "블록 안 연속성"을 절충했습니다. 그래서 `deque` 는 커지거나 줄어들 때 전체 복사가 없지만, `d[i]` 같은 중간 접근은 블록을 따라가야 해서 O(n) 입니다(양 끝에서 가까운 쪽부터 찾습니다).

```python
from collections import deque
recent = deque(maxlen=3)          # 최근 3개만 유지하는 원형 버퍼처럼 동작
for req_id in ["r1", "r2", "r3", "r4"]:
    recent.append(req_id)
print(recent)                     # deque(['r2', 'r3', 'r4'], maxlen=3)
```

### 무한 큐는 없다: 배압

큐의 용량을 제한하지 않으면 생산자가 소비자보다 빠를 때 메모리가 끝없이 늘다가 OOM 으로 끝납니다. **유한 큐(bounded queue)** 는 가득 차면 생산자를 기다리게 하거나(블록), 요청을 거절하거나, 오래된 것을 버리는 정책을 강제합니다. 이것을 **배압(backpressure)** 이라고 합니다. `asyncio.Queue(maxsize=...)`, `queue.Queue(maxsize=...)`, Go 의 버퍼 채널이 모두 이 역할을 합니다. 실무에서 대기열을 만들 때 "가득 차면 어떻게 할 것인가"를 정하지 않은 설계는 미완성입니다.

## 핵심 개념 3: 단조 스택과 단조 큐

스택과 덱은 그 자체로 알고리즘 도구이기도 합니다. 가장 실용적인 것이 **단조 스택(monotonic stack)** 입니다. 스택 안의 값이 항상 증가(또는 감소) 순서를 유지하도록, 새 원소를 넣기 전에 규칙을 어기는 원소를 꺼냅니다.

**문제**: 일별 서버 응답 시간 목록에서, 각 날마다 "응답 시간이 더 나빠지는 첫 날"이 며칠 뒤인지 구하기. 단순하게 풀면 각 날마다 뒤를 훑어 O(n²) 입니다.

```python
def days_until_worse(latency):
    answer = [0] * len(latency)
    stack = []                         # 아직 '더 나쁜 날'을 못 찾은 날의 인덱스 (값이 감소하는 순서)
    for i, v in enumerate(latency):
        while stack and latency[stack[-1]] < v:
            j = stack.pop()            # j 의 답이 i 로 확정
            answer[j] = i - j
        stack.append(i)
    return answer

print(days_until_worse([120, 95, 110, 130, 90, 140]))   # [3, 1, 1, 2, 1, 0]
```

이중 루프처럼 보이지만 **각 인덱스는 스택에 한 번 들어가고 최대 한 번 나오므로** 전체 연산은 O(n) 입니다. 앞에서 배운 분할 상환 분석(총계 분석)이 그대로 쓰입니다.

같은 아이디어를 덱에 적용하면 **단조 큐(monotonic queue)** 가 됩니다. "최근 k개 구간의 최댓값"(슬라이딩 윈도 최댓값)을 매번 다시 구하면 O(nk) 지만, 덱 앞쪽에 현재 윈도의 최댓값 후보를 감소 순으로 유지하면 O(n) 입니다.

```python
from collections import deque
def window_max(xs, k):
    dq, out = deque(), []                  # 인덱스 저장, 값은 감소 순
    for i, x in enumerate(xs):
        while dq and xs[dq[-1]] <= x:      # 뒤에서: 나보다 작은 후보는 영원히 최댓값이 될 수 없다
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:                 # 앞에서: 윈도를 벗어난 후보 제거
            dq.popleft()
        if i >= k - 1:
            out.append(xs[dq[0]])
    return out
```

모니터링 대시보드의 "최근 5분 최대 지연", 레이트 리미터의 구간 집계 같은 스트리밍 계산에 그대로 쓰입니다. 이런 선형 시간 기법은 [투 포인터·슬라이딩 윈도·누적 합](/courses/cs-algo/02-design-paradigms/05-two-pointers-patterns)에서 더 많이 다룹니다.

## 핵심 개념 4: 호출 스택

프로그램 자체도 스택 위에서 돌아갑니다. 함수를 호출하면 지역 변수, 인자, 돌아갈 주소를 담은 **스택 프레임(stack frame)** 이 **호출 스택(call stack)** 에 push 되고, 반환하면 pop 됩니다. 마지막에 호출된 함수가 먼저 끝나야 하므로 LIFO 가 정확히 맞습니다.

```mermaid
flowchart TB
    subgraph CS["호출 스택 (위가 최신)"]
        f3["validate(depth=3) — 지역 변수, 반환 주소"]
        f2["validate(depth=2)"]
        f1["validate(depth=1)"]
        m["main()"]
    end
    f3 --> f2 --> f1 --> m
```

스택은 크기가 제한되어 있습니다. 리눅스에서 메인 스레드의 기본 스택 한도는 보통 8MB(`ulimit -s`)이고, Rust 가 새로 만드는 스레드는 기본 2MiB 입니다. CPython 은 그와 별개로 기본 재귀 한도 1,000(`sys.getrecursionlimit()`)을 두어, 한도를 넘으면 `RecursionError` 를 냅니다. 한도를 무작정 올리면 C 스택이 실제로 넘쳐 프로세스가 죽을 수 있습니다. 스레드와 스택의 관계는 [스레드](/courses/cs-os/01-processes/04-threads)에서 다룹니다.

**외부 입력의 깊이에 비례하는 재귀는 서비스 거부 공격의 통로** 입니다. 장면 2처럼 중첩된 JSON·XML, 깊은 트리 구조를 받는 코드라면 재귀를 **명시적 스택** 으로 바꿉니다. 힙 메모리를 쓰므로 한도가 훨씬 넉넉하고, 깊이 제한도 직접 걸 수 있습니다.

```python
def max_depth(doc, limit=1000):
    stack = [(doc, 1)]               # 호출 스택 대신 직접 관리하는 스택
    deepest = 0
    while stack:
        node, depth = stack.pop()
        if depth > limit:
            raise ValueError("문서가 너무 깊게 중첩됨")
        deepest = max(deepest, depth)
        children = node.values() if isinstance(node, dict) else node if isinstance(node, list) else ()
        for child in children:
            stack.append((child, depth + 1))
    return deepest
```

> [!NOTE]
> 꼬리 호출 최적화(TCO)가 있는 언어(Scheme 등)는 함수의 마지막 동작이 자기 호출이면 프레임을 재사용해 스택이 자라지 않습니다. CPython, Rust, Java 는 언어 차원에서 TCO 를 보장하지 않으므로 깊은 재귀를 반복문으로 바꾸는 것이 원칙입니다.

## 실무에서는

**파이썬에서 큐가 필요하면 `deque` 입니다.** `list.pop(0)` 과 `list.insert(0, x)` 는 코드 리뷰에서 바로 지적할 패턴입니다. 스레드 간 큐는 `queue.Queue`, 코루틴 간 큐는 [asyncio](/courses/python/07-concurrency-parallelism/05-asyncio-basics)의 `asyncio.Queue` 를 쓰는데, 둘 다 내부에 `deque` 를 씁니다.

**대기열에는 항상 상한을 둡니다.** 상한을 넘었을 때의 정책(대기, 거절, 오래된 것 버리기)을 명시하고, 큐 길이를 지표로 노출해 경보를 겁니다. 큐 길이가 계속 늘어난다는 것은 소비자가 따라가지 못한다는 가장 이른 신호입니다.

**원형 버퍼는 최근 N개 기록에 이상적입니다.** 최근 로그 1,000줄, 최근 요청 지연 시간 샘플처럼 오래된 것이 자동으로 밀려나야 하는 곳에서 메모리를 고정할 수 있습니다. 리눅스 `dmesg` 의 커널 로그 버퍼, io_uring 의 제출·완료 큐도 원형 버퍼입니다.

**재귀 깊이는 입력이 정합니다.** 재귀 함수를 리뷰할 때는 "최대 깊이를 누가 결정하는가"를 묻습니다. 신뢰할 수 없는 입력이라면 명시적 스택과 깊이 제한을 씁니다.

## 정리

- 스택(LIFO)·큐(FIFO)·덱(양 끝)은 **인터페이스** 이고, 비용은 **구현** 이 결정합니다. 스택은 동적 배열이면 충분합니다.
- 큐는 원형 버퍼가 표준입니다. 인덱스를 모듈러로 돌리고, 가득 참과 빔을 size 나 빈 칸 하나로 구분합니다. 두 스택 큐도 분할 상환 O(1) 입니다.
- CPython `deque` 는 64칸 블록의 이중 연결 리스트, Rust `VecDeque`·Java `ArrayDeque` 는 늘어나는 원형 버퍼입니다. 큐에는 상한과 배압 정책이 필요합니다.
- 단조 스택·단조 큐는 각 원소가 한 번 들어가고 한 번 나오는 성질로 '다음 큰 값', '구간 최댓값'을 O(n) 에 풉니다.
- 호출 스택은 유한합니다. 외부 입력에 따라 깊어지는 재귀는 명시적 스택으로 바꿉니다.

## 다음 강의 예고

다음 강의 [해시 테이블](/courses/cs-ds/01-linear/05-hash-tables)에서는 키로 값을 평균 O(1) 에 찾는 구조를 파고듭니다. 해시 함수의 조건, 체이닝과 개방 주소법, 로드 팩터와 리해싱을 거쳐 CPython dict, Java HashMap, Rust HashMap(Swiss Table)이 실제로 어떻게 생겼는지, 그리고 해시 충돌 공격을 어떻게 막는지 살펴봅니다.
