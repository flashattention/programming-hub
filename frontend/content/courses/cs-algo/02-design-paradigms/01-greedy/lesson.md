---
title: "그리디: 교환 논법으로 증명하는 탐욕 알고리즘"
summary: "매 순간 가장 좋아 보이는 선택만 하는 그리디 알고리즘이 언제 최적해를 내는지, 그리고 그것을 어떻게 증명하는지 배웁니다. 활동 선택·작업 순서·회의실 배정·허프만 코딩을 교환 논법으로 증명하고, 동전 거스름돈과 0/1 배낭처럼 그리디가 틀리는 경우를 반례로 확인합니다."
duration: 45
level: 중급
tags: [algorithm, greedy, exchange-argument, interval-scheduling, huffman-coding]
requiresKey: false
objectives:
  - 그리디 알고리즘의 두 조건(탐욕 선택 속성, 최적 부분 구조)을 설명할 수 있다
  - 여러 후보 그리디 규칙 중 반례로 틀린 것을 걸러내고 옳은 규칙을 고를 수 있다
  - 교환 논법으로 활동 선택과 작업 순서 문제의 그리디 해가 최적임을 증명할 수 있다
  - 허프만 코딩을 힙으로 구현하고 왜 최적의 접두사 코드를 만드는지 설명할 수 있다
  - 동전 거스름돈·0/1 배낭처럼 그리디가 실패하는 문제를 알아보고 대안을 고를 수 있다
---

## 왜 필요한가요?

사내 회의실 예약 시스템에 "대회의실 하나에 신청된 회의를 최대한 많이 넣어 달라"는 기능을 만듭니다. 첫 구현은 "짧은 회의부터 넣기"였습니다. 직관적으로 그럴듯했지만, 한 팀장이 이의를 제기합니다. "짧은 회의 하나 때문에 긴 회의 둘이 모두 밀렸는데요?" 계산해 보니 그 말이 맞았습니다.

해외 결제 앱에서도 비슷한 일이 있었습니다. 거스름돈을 "큰 동전부터 최대한" 주는 코드는 원화(10·50·100·500원)에서는 항상 최소 개수를 냈는데, 액면가가 1·3·4인 가상 화폐 포인트 체계에 그대로 적용하자 6포인트를 4+1+1, 세 개로 줬습니다. 3+3, 두 개면 되는데 말입니다.

**그리디(greedy, 탐욕) 알고리즘** 은 매 단계에서 지금 가장 좋아 보이는 선택을 하고 되돌아보지 않습니다. 빠르고 구현이 쉽지만, 옳은 경우와 틀린 경우가 겉보기로 구별되지 않습니다. 그래서 그리디의 핵심 기술은 알고리즘을 짜는 것이 아니라 **증명하는 것** 입니다.

## 핵심 개념 1: 그리디가 옳기 위한 두 조건

그리디가 최적해를 내려면 두 성질이 필요합니다.

1. **탐욕 선택 속성(greedy-choice property)**: 지금 탐욕적으로 고른 선택을 포함하는 최적해가 존재한다.
2. **최적 부분 구조(optimal substructure)**: 그 선택을 한 뒤 남은 문제의 최적해와 합치면 전체의 최적해가 된다.

두 번째 성질은 다음 강의의 동적 계획법도 요구합니다. 차이는 첫 번째에 있습니다. 동적 계획법은 "어떤 선택이 최선인지 모르니 모두 시도해 본다"이고, 그리디는 "이 선택이 안전하다는 것을 증명했으니 하나만 본다"입니다.

탐욕 선택 속성을 증명하는 가장 강력한 도구가 **교환 논법(exchange argument)** 입니다.

> 임의의 최적해를 하나 잡는다. 그것이 그리디의 선택과 다르다면, 최적해의 일부를 그리디의 선택으로 **바꿔 넣어도** 해가 여전히 유효하고 더 나빠지지 않음을 보인다. 그러면 그리디의 선택을 포함하는 최적해가 존재한다.

## 핵심 개념 2: 활동 선택 — 규칙 고르기와 증명

회의실 문제를 정식화하면 **활동 선택(activity selection)** 문제입니다. 시작·종료 시각 [s, f)를 가진 회의들 중 서로 겹치지 않는 최대 개수를 고릅니다. 그럴듯한 그리디 규칙이 여럿 있습니다.

| 규칙 | 반례 |
|---|---|
| 가장 일찍 **시작** 하는 회의부터 | 아침부터 저녁까지 이어지는 회의 하나가 나머지를 모두 막는다 |
| 가장 **짧은** 회의부터 | 짧은 회의 하나가 긴 회의 두 개의 경계에 걸쳐 둘 다 막는다 |
| **충돌이 가장 적은** 회의부터 | 더 정교하지만 역시 반례가 있다 |
| 가장 일찍 **끝나는** 회의부터 | 반례 없음 — 아래에서 증명 |

규칙을 고를 때는 작은 입력의 전수 조사와 비교해 반례를 찾는 것이 첫 단계입니다.

```python
from itertools import combinations
import random

def compatible(chosen):
    chosen = sorted(chosen)
    return all(a[1] <= b[0] for a, b in zip(chosen, chosen[1:]))

def brute_max(meetings):
    for k in range(len(meetings), 0, -1):
        if any(compatible(c) for c in combinations(meetings, k)):
            return k
    return 0

def greedy(meetings, key):
    chosen = []
    for m in sorted(meetings, key=key):
        if compatible(chosen + [m]):     # 지금까지 고른 것과 겹치지 않으면 선택
            chosen.append(m)
    return len(chosen)

rules = {"일찍 시작": lambda m: m[0], "짧은 것": lambda m: m[1] - m[0], "일찍 끝남": lambda m: m[1]}
rng = random.Random(0)
for name, key in rules.items():
    counterexample = None
    for _ in range(3000):
        ms = []
        for _ in range(rng.randint(1, 6)):
            s = rng.randint(0, 10)
            ms.append((s, s + rng.randint(1, 5)))
        if greedy(ms, key) != brute_max(ms):
            counterexample = ms
            break
    print(f"{name}: {'반례 ' + str(counterexample) if counterexample else '반례 없음'}")
```

반례를 찾지 못했다고 옳은 것은 아닙니다. "일찍 끝남" 규칙은 증명이 필요합니다.

**탐욕 선택 속성.** 가장 일찍 끝나는 회의를 g라 하고, 임의의 최적해 O를 생각합니다. O에서 가장 일찍 끝나는 회의를 o₁이라 하면 f(g) ≤ f(o₁)입니다. O에서 o₁을 g로 바꾼 O′ = O − {o₁} ∪ {g}를 봅시다. O의 나머지 회의들은 모두 o₁이 끝난 뒤에 시작하므로 f(o₁) 이후, 따라서 f(g) 이후에 시작합니다. 그러므로 O′도 겹치지 않고, 크기는 O와 같아 역시 최적입니다. 즉 g를 포함하는 최적해가 존재합니다.

**최적 부분 구조.** g를 고른 뒤 남은 문제는 "f(g) 이후에 시작하는 회의들 중 최대 개수"이고, 이것은 원래 문제와 같은 꼴입니다. 남은 문제의 최적해에 g를 더하면 전체 최적해입니다(그렇지 않다면 더 큰 해에서 g 대신 원래 해를 꺼내 모순).

두 성질을 귀납적으로 반복하면 그리디가 매 단계 최적해의 일부를 고르므로 전체가 최적입니다. 정렬이 O(n log n), 한 번 훑기가 O(n)입니다.

## 핵심 개념 3: 작업 순서 — 인접 교환

고객 문의 처리 담당자가 한 명이고, 문의마다 처리 시간이 다릅니다. 모든 고객의 **대기 시간 합** (각자 처리가 끝날 때까지의 시간 합)을 최소화하려면 어떤 순서로 처리해야 할까요? 답은 **처리 시간이 짧은 것부터(SPT, Shortest Processing Time first)** 입니다.

증명은 **인접 교환(adjacent swap)** 형태의 교환 논법입니다. 어떤 순서에서 이웃한 두 작업 i, j(i가 먼저)의 처리 시간이 tᵢ > tⱼ라 합시다. 둘을 바꾸면 두 작업 앞뒤의 작업들의 완료 시각은 그대로이고, 두 작업의 완료 시각 합만 바뀝니다.

- 바꾸기 전: (T + tᵢ) + (T + tᵢ + tⱼ)
- 바꾼 후: (T + tⱼ) + (T + tⱼ + tᵢ)

차이는 tᵢ − tⱼ > 0이므로 바꾸면 엄격히 좋아집니다. 따라서 최적 순서에는 "긴 작업이 짧은 작업 바로 앞에 오는" 쌍이 없고, 그런 순서는 처리 시간 오름차순뿐입니다(같은 길이끼리는 순서가 무관).

```python
from itertools import permutations

def total_completion(durations):
    t = total = 0
    for d in durations:
        t += d
        total += t
    return total

tickets = [12, 3, 7, 1, 9]                                  # 분 단위 처리 시간
spt = sorted(tickets)
best = min(total_completion(p) for p in permutations(tickets))
print(total_completion(tickets), total_completion(spt), best)   # 104 68 68
```

이 논증은 앞 정렬 강의의 "역전 쌍"과 같은 구조입니다. 나쁜 인접 쌍 하나를 고칠 때마다 비용이 줄어들고, 나쁜 쌍이 없는 상태가 곧 정렬된 상태입니다. 실무의 스케줄러에서 "짧은 작업 우선"이 평균 대기 시간을 줄이는 이유이자, 긴 작업이 계속 밀리는 **기아(starvation)** 가 생기는 이유이기도 합니다([CPU 스케줄링](/courses/cs-os/01-processes/05-scheduling)).

## 핵심 개념 4: 회의실 몇 개가 필요한가

이번에는 반대 질문입니다. 모든 회의를 열어야 할 때 **최소 몇 개의 회의실** 이 필요할까요(구간 분할, interval partitioning)? 그리디는 "시작 시각 순으로 보면서, 비어 있는 회의실이 있으면 거기 넣고 없으면 새로 연다"입니다. 비어 있는 회의실은 가장 일찍 끝나는 회의실이므로 최소 힙으로 관리합니다.

```python
import heapq

def rooms_needed(meetings):
    ends = []                                  # 사용 중인 회의실들의 종료 시각(최소 힙)
    for s, f in sorted(meetings):
        if ends and ends[0] <= s:              # 가장 일찍 비는 방을 재사용
            heapq.heapreplace(ends, f)
        else:
            heapq.heappush(ends, f)            # 새 방
    return len(ends)

def max_overlap(meetings):                     # 같은 시각에 진행 중인 회의 수의 최댓값
    events = sorted([(s, 1) for s, _ in meetings] + [(f, -1) for _, f in meetings])
    cur = peak = 0
    for _, delta in events:                    # 같은 시각이면 종료(-1)가 먼저 정렬된다
        cur += delta
        peak = max(peak, cur)
    return peak

day = [(9, 10), (9, 12), (10, 11), (11, 13), (12, 14), (13, 15), (9, 11)]
print(rooms_needed(day), max_overlap(day))     # 3 3
```

증명은 **하한과 일치시키기** 입니다. 어떤 시각에 k개 회의가 동시에 진행 중이면 어떤 방법으로도 방이 k개 이상 필요합니다(하한). 한편 그리디가 새 방을 여는 순간은 기존 방이 모두 사용 중일 때뿐이므로, 그 시각에 진행 중인 회의 수가 곧 방의 수입니다. 그리디가 쓴 방 수가 하한과 같으므로 최적입니다. 교환 논법과 함께 그리디 증명의 또 다른 표준 틀입니다.

## 핵심 개념 5: 허프만 코딩

텍스트를 압축하려면 자주 나오는 글자에 짧은 비트열을, 드문 글자에 긴 비트열을 주면 됩니다. 단, 어떤 코드도 다른 코드의 앞부분이 되어서는 안 됩니다. 그래야 구분자 없이 이어 붙여도 해독할 수 있습니다. 이것이 **접두사 코드(prefix code)** 이고, 이진 트리의 잎에 글자를 놓고 왼쪽 0, 오른쪽 1로 경로를 읽으면 만들어집니다.

**허프만 코딩(Huffman coding)** 은 최적의 접두사 코드를 그리디로 만듭니다. "빈도가 가장 낮은 두 노드를 합쳐 새 노드로 만든다"를 노드가 하나 남을 때까지 반복합니다.

```python
import heapq
from collections import Counter

def huffman_codes(text):
    freq = Counter(text)
    # (빈도, 순번, 노드) — 순번은 빈도가 같을 때 노드끼리 비교하지 않게 하는 동점 처리용
    heap = [(f, i, ch) for i, (ch, f) in enumerate(sorted(freq.items()))]
    heapq.heapify(heap)
    count = len(heap)
    while len(heap) > 1:
        f1, _, a = heapq.heappop(heap)          # 가장 드문 두 개
        f2, _, b = heapq.heappop(heap)
        heapq.heappush(heap, (f1 + f2, count, (a, b)))
        count += 1
    codes = {}
    def walk(node, prefix):
        if isinstance(node, tuple):
            walk(node[0], prefix + "0")
            walk(node[1], prefix + "1")
        else:
            codes[node] = prefix or "0"         # 글자가 한 종류뿐인 경우
    walk(heap[0][2], "")
    return codes, freq

log_line = "ERROR ERROR WARN INFO INFO INFO INFO INFO DEBUG"
codes, freq = huffman_codes(log_line)
bits = sum(freq[ch] * len(codes[ch]) for ch in freq)
fixed = len(log_line) * (len(freq) - 1).bit_length()   # 고정 길이 코드
print(f"허프만 {bits}비트 vs 고정 길이 {fixed}비트")
for ch in sorted(codes, key=lambda c: (len(codes[c]), c)):
    print(repr(ch), freq[ch], codes[ch])
```

예를 들어 빈도가 a:45, b:13, c:12, d:16, e:9, f:5인 고전 예제에서는 다음 트리가 만들어집니다.

```mermaid
flowchart TD
    R["100"] -->|0| A["a:45"]
    R -->|1| N55["55"]
    N55 -->|0| N25["25"]
    N55 -->|1| N30["30"]
    N25 -->|0| C["c:12"]
    N25 -->|1| B["b:13"]
    N30 -->|0| N14["14"]
    N30 -->|1| D["d:16"]
    N14 -->|0| F["f:5"]
    N14 -->|1| E["e:9"]
```

가장 흔한 a는 1비트, 가장 드문 e·f는 4비트를 받습니다.

**왜 최적인가.** 두 단계의 논증입니다.

1. **탐욕 선택(교환 논법)**: 가장 드문 두 글자 x, y가 가장 깊은 곳에서 형제인 최적 트리가 존재합니다. 임의의 최적 트리에서 가장 깊은 형제 잎 두 개를 x, y와 맞바꾸면, 빈도가 낮은 글자가 더 깊이 가므로 총비트 수(빈도 × 깊이의 합)가 늘지 않습니다.
2. **최적 부분 구조**: x, y를 빈도 f(x) + f(y)인 새 글자 z로 합친 문제의 최적 트리에서 z를 x, y 두 잎으로 펼치면 원래 문제의 최적 트리가 됩니다. 펼칠 때 비용이 정확히 f(x) + f(y)만큼 늘어나는데, 이 증가량은 트리 모양과 무관하기 때문입니다.

글자가 k종류면 힙 연산 O(k log k)입니다. 허프만 코딩은 지금도 현역입니다. gzip·PNG·ZIP이 쓰는 DEFLATE는 LZ77로 반복을 줄인 뒤 결과를 허프만 코드로 인코딩하고, Zstandard도 리터럴 인코딩에 허프만 코드를 씁니다(다른 부분에는 유한 상태 엔트로피 코딩을 씁니다).

## 핵심 개념 6: 그리디가 틀리는 경우

그리디가 틀리는 문제들은 공통적으로 **지금의 선택이 나중의 선택지를 좁히는 방식이 단순 비교로 드러나지 않습니다.**

**동전 거스름돈.** 큰 액면가부터 최대한 주는 그리디는 원화처럼 액면가가 서로 배수 관계인 체계에서는 최적이지만, 일반적으로는 아닙니다. 다음 강의의 동적 계획법과 비교해 보겠습니다.

```python
def greedy_coins(amount, coins):
    used = []
    for c in sorted(coins, reverse=True):
        while amount >= c:
            amount -= c
            used.append(c)
    return used if amount == 0 else None

def dp_min_coins(amount, coins):             # 다음 강의에서 자세히 다룬다
    INF = float("inf")
    best = [0] + [INF] * amount
    for x in range(1, amount + 1):
        best[x] = min((best[x - c] + 1 for c in coins if c <= x), default=INF)
    return best[amount]

print(greedy_coins(6, [1, 3, 4]), dp_min_coins(6, [1, 3, 4]))     # [4, 1, 1] 2
won = [10, 50, 100, 500]
assert all(len(greedy_coins(x, won)) == dp_min_coins(x, won) for x in range(10, 5001, 10))
print("원화 체계에서는 그리디가 항상 최적")
```

**0/1 배낭.** 가방 용량 안에서 물건 가치 합을 최대화할 때, 물건을 쪼갤 수 있으면(분할 배낭) "무게당 가치가 높은 순"의 그리디가 최적입니다. 쪼갤 수 없으면(0/1 배낭) 같은 그리디가 틀립니다. 용량 50에 (무게 10, 가치 60), (20, 100), (30, 120)이 있으면 그리디는 무게당 가치 순으로 앞의 둘을 담아 160이지만, 최적은 뒤의 둘로 220입니다. 무게당 가치가 높은 물건이 남긴 빈 공간을 채울 수 없기 때문입니다.

| 문제 | 그리디 | 이유 |
|---|---|---|
| 활동 선택(최대 개수) | 최적 | 일찍 끝나는 것이 남은 시간을 가장 많이 남긴다(교환 논법) |
| 대기 시간 합 최소화 | 최적 | 인접 교환이 항상 개선 |
| 구간 분할(최소 방 수) | 최적 | 최대 겹침이라는 하한과 일치 |
| 허프만 코딩 | 최적 | 가장 드문 둘이 가장 깊은 형제인 최적해 존재 |
| 최소 신장 트리 | 최적 | 컷 속성([최소 신장 트리](/courses/cs-algo/03-graphs-strings/03-mst)) |
| 분할 배낭 | 최적 | 단위 가치 순으로 교환 논법 |
| 0/1 배낭 | 틀림 | 남는 공간 문제 → 동적 계획법 |
| 일반 동전 체계 | 틀림 | → 동적 계획법 |
| 가중치 있는 활동 선택 | 틀림 | 가치가 큰 긴 회의 → 동적 계획법 |
| 집합 덮개(set cover) | 근사만 | NP-난해, 그리디는 약 ln n배 근사 |

> [!IMPORTANT]
> "증명할 수 없다면 그리디를 믿지 마세요." 실무에서 그리디 규칙을 쓸 때는 (1) 작은 입력의 전수 조사와 대조해 반례를 찾고, (2) 반례가 없으면 교환 논법이나 하한 일치로 증명을 시도합니다. 증명이 막히는 지점이 대개 반례가 숨어 있는 곳입니다.

## 실무에서는

- **최적이 아니어도 그리디를 쓰는 경우가 많습니다.** Kubernetes 스케줄러가 노드에 점수를 매겨 가장 높은 곳에 파드를 배치하는 것, 메모리 할당기의 first-fit처럼 전체 최적을 구하는 것이 너무 비싸거나 입력이 실시간으로 들어올 때는 "충분히 좋은" 그리디가 표준입니다. 이때는 최적이라고 주장하지 말고, 최악의 경우 얼마나 나쁠 수 있는지(근사 비율)를 알아 두세요([NP-완전성·근사·랜덤 알고리즘](/courses/cs-algo/04-theory-practice/02-np-approximation-randomized)).
- **요구사항이 바뀌면 그리디가 깨집니다.** 회의 "개수"를 최대화하던 것이 "중요도 합"을 최대화하는 것으로 바뀌는 순간, 일찍 끝나는 순 그리디는 더 이상 옳지 않습니다. 목적 함수가 바뀌면 증명을 다시 하세요.
- **동점 처리를 명시하세요.** 같은 시각에 끝나는 회의, 같은 빈도의 글자처럼 동점일 때의 순서가 정해져 있지 않으면 결과가 실행마다 달라질 수 있습니다. 허프만 구현에서 순번을 넣은 이유가 이것입니다.
- **경계 조건: 반열린 구간.** 9시–10시 회의와 10시–11시 회의를 같은 방에 넣을 수 있는지는 `s >= end`(반열린 구간)인지 `s > end`(닫힌 구간)인지로 결정됩니다. 명세에서 정하세요.

## 정리

- 그리디는 탐욕 선택 속성과 최적 부분 구조가 있을 때만 최적입니다.
- 후보 규칙은 작은 입력의 전수 조사로 반례를 걸러내고, 남은 규칙은 증명합니다.
- 교환 논법은 임의의 최적해를 그리디의 선택으로 바꿔도 나빠지지 않음을 보입니다. 인접 교환과 하한 일치도 자주 쓰는 증명 틀입니다.
- 허프만 코딩은 가장 드문 두 노드를 합치는 그리디로 최적 접두사 코드를 만들며, DEFLATE 등에서 지금도 쓰입니다.
- 일반 동전 체계, 0/1 배낭, 가중치 있는 구간 선택에서는 그리디가 틀리며 동적 계획법이 필요합니다.

## 다음 강의 예고

그리디가 틀린 동전 문제를 어떻게 정확히 풀까요? 모든 선택을 시도하되 같은 하위 문제를 두 번 풀지 않는 **동적 계획법** 이 답입니다. 다음 강의에서는 최적 부분 구조와 중복 하위 문제를 알아보는 법, 메모이제이션과 타뷸레이션의 차이, 그리고 동적 계획법의 핵심인 상태 설계를 다룹니다.
