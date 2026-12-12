---
title: "힙과 우선순위 큐: 이진 힙, heapify, top-k"
summary: "가장 작은(또는 큰) 원소 하나만 빨리 꺼내면 되는 문제를 위한 우선순위 큐와, 그 표준 구현인 이진 힙을 배열 수준에서 이해합니다. sift-up·sift-down, O(n) heapify 의 이유, Python heapq 의 실전 사용법을 익히고, top-k·k-way 병합·작업 스케줄러에 힙을 적용합니다. d-ary 힙과 피보나치 힙이 언제 의미가 있는지도 판단할 수 있게 됩니다."
duration: 50
level: 중급
tags: [heap, priority-queue, heapq, heapify, top-k, d-ary-heap]
requiresKey: false
objectives:
  - 힙 속성과 완전 이진 트리 모양이 배열 표현과 O(log n) 연산을 가능하게 하는 이유를 설명할 수 있다
  - sift-up·sift-down 으로 삽입과 최솟값 추출을 수행하고, 상향식 heapify 가 O(n)인 이유를 설명할 수 있다
  - Python heapq 로 우선순위 작업 큐를 만들며 동점 처리·우선순위 변경(지연 삭제)을 올바르게 다룰 수 있다
  - top-k 와 k-way 병합을 크기 k 힙으로 메모리 효율적으로 풀 수 있다
  - d-ary 힙·피보나치 힙의 이론적 이점과 실무에서의 위치를 비교할 수 있다
---

## 왜 필요한가요?

하루 10억 줄의 API 접근 로그에서 "응답이 가장 느렸던 요청 100건"을 뽑아 달라는 요청이 왔습니다. 첫 번째 시도는 로그 전체를 리스트에 담아 정렬하는 것이었습니다.

```python
slowest = sorted(all_requests, key=lambda r: r.latency_ms, reverse=True)[:100]
```

이 코드는 10억 건을 모두 메모리에 올리려다 서버의 메모리를 다 쓰고 죽었습니다. 설령 메모리가 충분해도 O(n log n) 정렬로 10억 건 전체의 순서를 정하는데, 정작 필요한 것은 상위 100건뿐입니다. **크기 100짜리 힙** 을 유지하면서 로그를 한 줄씩 흘려보내면 메모리는 100건분, 시간은 O(n log 100) 으로 끝납니다.

비슷한 요구는 곳곳에 있습니다. 작업 스케줄러는 "가장 먼저 실행할 작업", 타이머는 "가장 먼저 만료될 타이머", 다익스트라 최단 경로는 "아직 확정 안 된 가장 가까운 정점"을 계속 꺼내야 합니다. 모두 **전체 정렬은 필요 없고, 최솟값 하나만 빨리 꺼내면 되는** 문제입니다. 이 강의는 그 문제의 표준 해법인 힙을 다룹니다.

## 핵심 개념 1: 우선순위 큐와 이진 힙

**우선순위 큐(priority queue)** 는 다음 연산을 제공하는 추상 자료형입니다.

- `push(x)`: 원소 추가
- `pop()`: 우선순위가 가장 높은(보통 값이 가장 작은) 원소를 꺼냄
- `peek()`: 꺼내지 않고 확인

구현 후보를 비교하면 힙이 왜 표준인지 보입니다.

| 구현 | push | pop | peek | 비고 |
|---|---|---|---|---|
| 정렬되지 않은 배열 | O(1) | O(n) | O(n) | pop 마다 전체 탐색 |
| 정렬된 배열 | O(n) | O(1) | O(1) | push 마다 이동 |
| 균형 BST | O(log n) | O(log n) | O(log n) (최소 노드 캐시 시 O(1)) | 필요 이상으로 강력하고 무거움 |
| **이진 힙** | O(log n) | O(log n) | O(1) | 배열 하나, 포인터 없음 |

균형 트리는 모든 원소의 순서를 유지하지만, 우선순위 큐는 **최솟값만** 알면 됩니다. 이진 힙은 이 약한 요구만 지키는 대신 훨씬 단순하고 빠릅니다.

**이진 힙(binary heap)** 은 두 가지 조건을 지키는 이진 트리입니다.

1. **모양 조건**: 완전 이진 트리 (마지막 층만 빼고 꽉 차 있고, 마지막 층은 왼쪽부터 채움)
2. **힙 속성**: 모든 노드는 자식보다 작거나 같다 (최소 힙, min-heap). 최대 힙은 반대.

BST 와 달리 **형제 사이에는 순서가 없습니다.** 루트가 최솟값이라는 것만 보장됩니다. 모양 조건 덕분에 높이는 ⌊log₂ n⌋ 이고, 앞 강의에서 본 것처럼 완전 이진 트리는 **빈칸 없는 배열** 로 표현됩니다.

```mermaid
flowchart TB
    a0["[0] 3"] --> a1["[1] 8"]
    a0 --> a2["[2] 5"]
    a1 --> a3["[3] 12"]
    a1 --> a4["[4] 9"]
    a2 --> a5["[5] 7"]
    a2 --> a6["[6] 6"]
```

```text
배열: [3, 8, 5, 12, 9, 7, 6]
i 의 자식: 2i+1, 2i+2      i 의 부모: (i-1)//2
```

포인터가 없으니 메모리는 원소 자체뿐이고, 배열이라 캐시 효율도 좋습니다.

## 핵심 개념 2: sift-up, sift-down, heapify

### push: 끝에 넣고 위로 올리기

모양 조건을 지키려면 새 원소는 배열 **끝** 에 들어가야 합니다. 그러면 힙 속성이 깨질 수 있으므로, 부모보다 작은 동안 부모와 자리를 바꾸며 올라갑니다(**sift-up**). 최대 높이만큼 올라가므로 O(log n) 입니다.

### pop: 루트를 꺼내고, 끝 원소를 루트로 내려보내기

루트(최솟값)를 꺼내면 구멍이 생깁니다. 배열 **마지막 원소** 를 루트로 옮기면 모양은 유지되고, 이 원소를 두 자식 중 **더 작은 쪽** 과 바꾸며 내려보냅니다(**sift-down**). 더 작은 자식과 바꿔야 새 부모가 다른 자식보다도 작다는 것이 보장됩니다.

```python
def heap_push(h, x):
    h.append(x)
    i = len(h) - 1
    while i > 0 and h[(i - 1) // 2] > h[i]:          # sift-up
        p = (i - 1) // 2
        h[i], h[p] = h[p], h[i]
        i = p

def sift_down(h, i, n):
    while True:
        smallest, l, r = i, 2 * i + 1, 2 * i + 2
        if l < n and h[l] < h[smallest]: smallest = l
        if r < n and h[r] < h[smallest]: smallest = r
        if smallest == i:
            return
        h[i], h[smallest] = h[smallest], h[i]
        i = smallest

def heap_pop(h):
    last = h.pop()
    if not h:
        return last
    top, h[0] = h[0], last                            # 끝 원소를 루트로
    sift_down(h, 0, len(h))
    return top
```

### heapify: n 개를 한 번에 힙으로 — O(n)

원소 n 개로 힙을 만들 때 push 를 n 번 하면 O(n log n) 입니다. 그런데 **아래에서 위로(bottom-up)** 만들면 O(n) 에 됩니다. 잎은 그 자체로 힙이므로, 마지막 내부 노드(n//2 − 1)부터 루트까지 거꾸로 sift-down 합니다.

```python
def heapify(h):
    for i in range(len(h) // 2 - 1, -1, -1):
        sift_down(h, i, len(h))
```

왜 O(n) 일까요? sift-down 비용은 노드의 **높이** 에 비례하는데, 높이가 큰 노드는 아주 적습니다. 노드의 절반은 잎(비용 0), 4분의 1은 높이 1, 8분의 1은 높이 2 … 입니다. 합하면

```text
Σ (높이 h 인 노드 수 ≈ n / 2^(h+1)) × h  =  n × Σ h / 2^(h+1)  ≤  n
```

이 되어 O(n) 입니다. 반대로 push 를 반복하는 방식은 많은 수의 노드(아래층)가 **긴 거리를 올라가야** 하므로 O(n log n) 입니다. "많은 쪽이 짧게 움직이게" 만드는 것이 핵심입니다. 이미 데이터가 다 있다면 하나씩 push 하지 말고 `heapq.heapify` 를 씁니다.

> [!NOTE]
> 힙으로 정렬하는 **힙 정렬(heapsort)** 은 heapify(O(n)) 후 pop 을 n 번(O(n log n)) 하는 제자리 정렬입니다. 최악 O(n log n) 이 보장되지만 메모리 접근이 배열 여기저기로 튀어 캐시 효율이 나빠, 실무 정렬기는 퀵 정렬 계열이 느려질 때의 안전장치로만 씁니다. 자세한 비교는 [정렬 2](/courses/cs-algo/01-foundations/03-sorting-advanced)에서 다룹니다.

## 핵심 개념 3: Python heapq 실전

Python 의 `heapq` 는 별도 클래스 없이 **일반 리스트를 최소 힙으로 다루는 함수 모음** 입니다.

```python
import heapq

jobs = []
heapq.heappush(jobs, (2, "send-invoice"))
heapq.heappush(jobs, (1, "charge-card"))
heapq.heappush(jobs, (3, "update-stats"))
print(heapq.heappop(jobs))            # (1, 'charge-card')
print(jobs[0])                        # 다음 최솟값 엿보기: (2, 'send-invoice')
```

### 흔한 실수 1: 동점에서 비교 불가능한 객체

튜플은 앞 원소가 같으면 다음 원소를 비교합니다. 우선순위가 같은 두 작업의 두 번째 원소가 dict 나 비교 불가능한 객체라면 `TypeError` 가 납니다. 또 동점 순서가 삽입 순서와 무관해집니다. **단조 증가 카운터를 사이에 끼우는 것** 이 표준 해법입니다.

```python
import itertools
counter = itertools.count()
heapq.heappush(jobs, (priority, next(counter), job))   # 동점이면 먼저 넣은 것이 먼저(FIFO)
```

### 흔한 실수 2: 우선순위를 바꾸려고 힙 안의 원소를 직접 수정

힙 안 원소의 우선순위를 바꾸면 힙 속성이 조용히 깨집니다. 이진 힙은 "원소가 배열 어디에 있는지" 찾는 것이 O(n) 이라 **decrease-key** 연산이 기본으로 없습니다. 실무에서는 **지연 삭제(lazy deletion)** 를 씁니다. 기존 항목을 무효로 표시만 하고 새 우선순위로 다시 넣은 뒤, 꺼낼 때 무효 항목을 건너뜁니다.

```python
entries = {}                          # job_id -> 힙 안의 항목(리스트, 수정 가능)
REMOVED = "<removed>"

def schedule(job_id, priority):
    if job_id in entries:
        entries.pop(job_id)[-1] = REMOVED       # 기존 항목은 무효 표시만
    entry = [priority, next(counter), job_id]
    entries[job_id] = entry
    heapq.heappush(jobs, entry)

def next_job():
    while jobs:
        *_, job_id = heapq.heappop(jobs)
        if job_id is not REMOVED:
            del entries[job_id]
            return job_id
    raise KeyError("빈 큐")
```

`heapq` 공식 문서에 실린 방식이기도 합니다. 무효 항목이 너무 많이 쌓이면 메모리를 차지하므로, 비율이 커지면 유효 항목만 모아 다시 heapify 합니다.

### 최대 힙

오랫동안 `heapq` 는 최소 힙만 공개 API 로 제공해서, 최대 힙이 필요하면 값에 −1 을 곱해 넣는 관용구를 썼습니다. Python 3.14 부터는 `heapify_max`, `heappush_max`, `heappop_max` 같은 최대 힙 함수가 공개 API 로 추가되었습니다. 다른 언어의 기본값은 제각각이라 주의가 필요합니다.

| 언어 | 기본 우선순위 큐 | 기본 방향 |
|---|---|---|
| Python `heapq` | 리스트 + 함수 | 최소 (3.14 부터 `_max` 함수 추가) |
| Java `PriorityQueue` | 이진 힙 | 최소 (Comparator 로 변경) |
| C++ `std::priority_queue` | 이진 힙 | **최대** |
| Rust `BinaryHeap` | 이진 힙 | **최대** (`Reverse` 로 감싸 최소 힙) |

## 핵심 개념 4: top-k 와 k-way 병합

### top-k: 크기 k 의 "반대" 힙

"가장 **큰** k 개"를 구하려면 크기 k 의 **최소** 힙을 유지합니다. 힙의 루트는 지금까지 본 상위 k 개 중 가장 작은 값, 즉 **입장 커트라인** 입니다. 새 값이 커트라인보다 크면 루트를 밀어내고 들어갑니다.

```python
def slowest_k(latencies, k):
    h = []
    for ms in latencies:                  # 스트림: 한 번에 하나씩
        if len(h) < k:
            heapq.heappush(h, ms)
        elif ms > h[0]:                   # 커트라인보다 느리면 입장
            heapq.heapreplace(h, ms)      # pop + push 를 한 번에
    return sorted(h, reverse=True)
```

시간 O(n log k), 메모리 O(k) 입니다. n = 10억, k = 100 이면 log k ≈ 7 이고 메모리는 100칸뿐입니다. 서두의 장애가 이렇게 해결됩니다. 표준 라이브러리에는 `heapq.nlargest(k, iterable, key=...)` 와 `nsmallest` 가 같은 일을 합니다. 참고로 k 가 n 에 가까우면 그냥 정렬이 낫고, k 가 1 이면 `max()` 가 낫습니다. `heapq` 문서도 이 점을 안내합니다.

### k-way 병합

정렬된 목록 k 개를 하나로 합치는 문제도 힙의 단골입니다. 각 목록의 현재 맨 앞 원소를 힙에 넣고, 최솟값을 꺼낼 때마다 그 목록의 다음 원소를 넣습니다. 전체 N 개에 대해 O(N log k) 입니다.

```mermaid
flowchart LR
    A["서버 A 로그 (시간순)"] --> H["크기 k 최소 힙<br/>(각 목록의 맨 앞)"]
    B["서버 B 로그 (시간순)"] --> H
    C["서버 C 로그 (시간순)"] --> H
    H --> O["전체 시간순 로그"]
```

여러 서버의 시간순 로그 합치기, 메모리보다 큰 데이터를 덩어리별로 정렬한 뒤 합치는 **외부 정렬(external sort)**, LSM 트리 데이터베이스의 **컴팩션** 이 모두 k-way 병합입니다. 파이썬에서는 `heapq.merge(*iterables)` 가 지연 평가로 이를 제공해, 입력 전체를 메모리에 올리지 않습니다.

## 핵심 개념 5: d-ary 힙과 피보나치 힙

**d-ary 힙** 은 자식이 d 개인 힙입니다. 높이가 log_d n 으로 낮아져 sift-up(push, decrease-key)이 빨라지고, 대신 sift-down(pop)은 매 층에서 자식 d 개를 비교해야 합니다. 자식들이 배열에 연속으로 붙어 있어 캐시 라인 하나에 들어가기 때문에, d = 4 정도면 실제로 이진 힙보다 빠른 경우가 많습니다. **Go 런타임의 타이머가 4-ary 힙** 을 쓰는 것이 대표적인 예입니다. push 가 pop 보다 훨씬 많은 작업에서 특히 유리합니다.

**피보나치 힙(Fibonacci heap)** 은 이론의 스타입니다. push 와 decrease-key 가 분할 상환 O(1), pop 이 분할 상환 O(log n) 이어서, 다익스트라 알고리즘의 복잡도를 O(E log V) 에서 **O(E + V log V)** 로 낮춥니다. 하지만 노드마다 포인터가 여럿이고 구조가 복잡해 **상수가 매우 크고 캐시 효율이 나쁩니다.** 실무 그래프 라이브러리와 경로 탐색 엔진은 대부분 이진 힙이나 d-ary 힙에 지연 삭제를 조합합니다. 1강에서 말한 "빅오가 좋아도 상수가 지배한다"의 대표 사례입니다. 단순하면서 실제 성능이 좋은 **페어링 힙(pairing heap)** 이 중간 지점의 대안으로 쓰이기도 합니다. 최단 경로는 [최단 경로](/courses/cs-algo/03-graphs-strings/02-shortest-paths)에서 다룹니다.

| 힙 | push | pop | decrease-key | 실무 평가 |
|---|---|---|---|---|
| 이진 힙 | O(log n) | O(log n) | O(log n) (위치를 알 때) | 표준 |
| 4-ary 힙 | O(log₄ n) | O(4 log₄ n) | O(log₄ n) | 캐시 친화, 타이머 등 |
| 피보나치 힙 | O(1)* | O(log n)* | O(1)* | 이론적 최적, 실제로는 느린 경우 많음 |

\* 분할 상환

## 실무에서는

**스케줄러와 타이머에 힙을 씁니다.** "다음 실행 시각"을 키로 한 최소 힙이면 가장 먼저 깨어날 작업을 O(1) 에 보고, 그 시각까지만 잠들면 됩니다. asyncio 이벤트 루프도 예약된 콜백(`call_later`)을 `heapq` 로 관리합니다. 다만 타이머가 수백만 개이고 대부분 실행 전에 취소되는 환경(네트워크 타임아웃)에서는 리눅스 커널과 Kafka 처럼 **타이밍 휠(timing wheel)** 이라는 버킷 배열 구조가 더 효율적일 수 있습니다.

**우선순위 큐에는 기아(starvation)를 고려합니다.** 낮은 우선순위 작업이 영원히 밀리지 않도록, 대기 시간에 따라 우선순위를 올리는 **에이징(aging)** 을 넣거나 우선순위별로 큐를 나누고 비율을 정해 꺼냅니다.

**스트림에서 상위 k 개는 힙, 정확한 백분위는 다른 도구.** "응답 시간 p99" 같은 분위수를 대규모 스트림에서 근사하려면 t-digest 같은 스케치 구조가 쓰입니다. 힙은 정확한 top-k 에 적합합니다.

**힙은 정렬된 순회를 주지 않습니다.** `for x in heap` 은 배열 순서일 뿐 정렬 순서가 아닙니다. 정렬된 결과가 필요하면 pop 을 반복하거나 `sorted()` 를 씁니다.

## 정리

- 우선순위 큐는 최솟값만 빠르게 꺼내면 되는 문제를 위한 추상 자료형이고, **이진 힙** 은 완전 이진 트리 + 힙 속성으로 이를 배열 하나에 구현합니다.
- push 는 sift-up, pop 은 끝 원소를 루트로 옮긴 뒤 sift-down 이며 둘 다 O(log n) 입니다. **상향식 heapify 는 O(n)** 입니다.
- `heapq` 에서는 동점을 위해 카운터를 끼우고, 우선순위 변경은 **지연 삭제** 로 처리합니다. 언어마다 최소/최대 기본값이 다릅니다.
- 상위 k 개는 **크기 k 의 반대 방향 힙** 으로 O(n log k) 시간, O(k) 메모리에 구합니다. 정렬된 목록 k 개의 병합도 힙으로 O(N log k) 입니다.
- d-ary 힙은 캐시 친화적이라 실무에서 쓰이고, 피보나치 힙은 이론적으로 우수하지만 상수 때문에 드물게 쓰입니다.

## 다음 강의 예고

지금까지의 트리는 모두 메모리 안에 있었습니다. 다음 강의 [B-트리와 B+트리](/courses/cs-ds/02-trees/04-b-trees)에서는 데이터가 디스크에 있을 때, 즉 노드 하나를 읽는 데 메모리보다 수천 배 비싼 I/O 가 들 때 트리를 어떻게 설계해야 하는지 봅니다. 데이터베이스 인덱스가 왜 거의 예외 없이 B+트리인지 그 이유를 따라갑니다.
