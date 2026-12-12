---
title: "투 포인터·슬라이딩 윈도·누적 합·단조 스택: 선형 시간 기법"
summary: "이중 루프 O(n²)를 O(n)으로 바꾸는 배열 기법들을 하나의 시각으로 정리합니다. 투 포인터가 후보를 안전하게 제거하는 논리, 슬라이딩 윈도가 성립하는 조건, 누적 합과 해시 맵으로 음수까지 다루는 법, 단조 스택·단조 덱으로 '다음 큰 값'과 '구간 최댓값'을 구하는 법을 익히고, 각각이 왜 선형인지 분할 상환으로 설명합니다."
duration: 50
level: 중급
tags: [algorithm, two-pointers, sliding-window, prefix-sum, monotonic-stack, monotonic-deque]
requiresKey: false
objectives:
  - 정렬된 배열의 투 포인터가 어떤 후보를 왜 안전하게 버리는지 설명하고 구현할 수 있다
  - 가변 슬라이딩 윈도가 성립하는 단조성 조건을 판단하고, 성립하지 않을 때 누적 합과 해시 맵으로 바꿀 수 있다
  - 누적 합과 차분 배열로 구간 합 질의와 구간 갱신을 O(1)에 처리할 수 있다
  - 단조 스택과 단조 덱으로 다음 큰 원소와 슬라이딩 윈도 최댓값을 O(n)에 구할 수 있다
  - 각 원소가 상수 번만 들어오고 나간다는 분할 상환 논증으로 선형 시간을 보일 수 있다
---

## 왜 필요한가요?

모니터링 대시보드에 "최근 5분간 API 지연 시간의 최댓값"을 1초마다 그리는 기능이 있습니다. 구현은 간단했습니다. 매초 최근 300개 값을 훑어 최댓값을 구합니다. 그런데 서비스가 늘어 지표가 수천 개가 되고, 같은 계산을 지난 30일치 데이터로 다시 돌리는 백필 작업이 생기자 이 O(n·k) 계산이 배치 시간의 대부분을 차지하게 됐습니다.

이 강의에서 다루는 기법을 쓰면 같은 계산이 O(n)이 됩니다. 창의 크기 k와 무관합니다. 비슷한 장면은 많습니다.

- 최근 1분간 요청 수로 판단하는 레이트 리미터
- 날짜 구간을 바꿔 가며 매출 합계를 즉시 보여 주는 대시보드
- 주가나 기온에서 "며칠 뒤에 처음으로 더 높아지는가"
- 정렬된 두 목록에서 조건을 만족하는 쌍 찾기

공통점은 "**이미 본 정보를 버리지 않고, 다시 볼 필요가 없는 후보는 영원히 버린다**"는 것입니다. 각 기법이 무엇을 버리고 왜 버려도 되는지가 이 강의의 핵심입니다.

## 핵심 개념 1: 투 포인터 — 후보 제거의 논리

정렬된 상품 가격 목록에서 합이 정확히 예산과 같은 두 상품을 찾습니다. 이중 루프는 O(n²)입니다. 양 끝에서 포인터 두 개를 좁혀 오면 O(n)입니다.

```python
def pair_with_sum(prices, budget):
    lo, hi = 0, len(prices) - 1
    # 불변식: 답이 되는 쌍 (i, j)가 있다면 lo <= i < j <= hi 이다
    while lo < hi:
        s = prices[lo] + prices[hi]
        if s == budget:
            return prices[lo], prices[hi]
        if s < budget:
            lo += 1          # prices[lo]는 남은 것 중 가장 큰 prices[hi]와 더해도 부족 → 누구와도 짝이 될 수 없다
        else:
            hi -= 1          # prices[hi]는 가장 작은 prices[lo]와 더해도 초과 → 누구와도 짝이 될 수 없다
    return None

catalog = [1200, 2500, 3900, 4100, 5600, 7300, 8800]
print(pair_with_sum(catalog, 9700))    # (4100, 5600)
print(pair_with_sum(catalog, 3000))    # None
```

정확성의 근거는 주석에 있는 **제거 논법** 입니다. 합이 부족할 때 `prices[lo]`를 버리는 것은 "lo와 짝이 될 수 있는 가장 큰 상대인 hi와 더해도 부족하니, 남은 어떤 상대와도 부족하다"는 이유입니다. 매 단계 후보 하나를 영원히 제거하므로 최대 n−1단계로 끝납니다. 정렬이 필요하면 전체는 O(n log n)입니다.

> [!NOTE]
> 정렬되지 않은 배열에서 합이 target인 쌍을 찾는 것은 해시 집합으로 O(n)에 할 수 있습니다(`target - x`가 이미 본 집합에 있는가). 투 포인터는 이미 정렬된 데이터이거나, "합이 target 이하인 쌍의 개수"처럼 해시로는 답하기 어려운 순서 기반 질문일 때 빛납니다.

같은 방향으로 움직이는 투 포인터도 흔합니다. 정렬된 두 목록의 병합(병합 정렬의 병합 단계), 정렬된 로그에서 중복 제거, 두 정렬된 ID 목록의 교집합이 그 예입니다.

```python
def intersect_sorted(a, b):
    i = j = 0
    out = []
    while i < len(a) and j < len(b):
        if a[i] == b[j]:
            out.append(a[i]); i += 1; j += 1
        elif a[i] < b[j]:
            i += 1           # a[i]는 b의 남은 원소(모두 b[j] 이상)와 같을 수 없다
        else:
            j += 1
    return out

premium = [102, 115, 130, 141, 177, 190]
active_today = [101, 115, 141, 150, 190, 205]
print(intersect_sorted(premium, active_today))   # [115, 141, 190]
```

검색 엔진이 두 단어의 역색인(정렬된 문서 ID 목록)을 교차할 때 쓰는 방식이 바로 이것입니다.

## 핵심 개념 2: 슬라이딩 윈도

**슬라이딩 윈도(sliding window)** 는 같은 방향으로 움직이는 투 포인터가 구간 [left, right]를 유지하는 형태입니다.

**고정 크기 윈도** 는 들어오는 값을 더하고 나가는 값을 빼서 구간 합을 O(1)에 갱신합니다.

```python
def moving_average(values, k):
    out, s = [], 0
    for i, v in enumerate(values):
        s += v                            # 들어오는 값
        if i >= k:
            s -= values[i - k]            # 나가는 값
        if i >= k - 1:
            out.append(s / k)
    return out

latency_ms = [120, 135, 980, 140, 128, 131, 125]
print(moving_average(latency_ms, 3))
```

**가변 크기 윈도** 는 조건에 따라 오른쪽을 늘리고 왼쪽을 줄입니다. "합이 목표 이상인 가장 짧은 연속 구간"을 봅시다. 하루 매출 목표를 가장 빨리 달성한 연속 시간대를 찾는 문제입니다.

```python
def shortest_window_at_least(sales, target):
    best = float("inf")
    left = s = 0
    for right, x in enumerate(sales):
        s += x                                  # 오른쪽 확장
        while s >= target:                      # 조건을 만족하는 동안 왼쪽을 줄여 본다
            best = min(best, right - left + 1)
            s -= sales[left]
            left += 1
    return 0 if best == float("inf") else best

hourly = [2, 3, 1, 2, 4, 3, 7, 1]               # 시간대별 매출(백만 원)
print(shortest_window_at_least(hourly, 7))      # 1 (7백만 원짜리 한 시간)
print(shortest_window_at_least(hourly, 12))     # 3 (4 + 3 + 7 = 14)
```

`while`이 `for` 안에 있어 O(n²)처럼 보이지만, `left`는 전체 실행 동안 0에서 n까지 **한 방향으로만** 움직입니다. 따라서 `while` 본문은 모두 합쳐 최대 n번 실행되고 전체는 O(n)입니다. 이것이 **분할 상환(amortized)** 논증입니다. 반복 한 번의 비용이 아니라 전체 실행 동안 포인터가 움직이는 총거리를 셉니다.

### 슬라이딩 윈도가 성립하는 조건

가변 윈도의 정확성은 **단조성** 에 기댑니다. 위 예에서 "구간이 조건을 만족하면, 그 구간을 포함하는 더 긴 구간도 만족한다"(값이 모두 양수라 구간을 넓히면 합이 늘어남)가 성립하기 때문에 왼쪽을 줄였다가 다시 늘릴 필요가 없습니다.

값에 **음수** 가 섞이면 이 성질이 깨집니다. 환불이 섞인 매출 데이터에서 "합이 정확히 k인 구간의 개수"는 윈도로 풀 수 없습니다. 구간을 넓혔는데 합이 줄어들 수 있기 때문입니다. 이때는 다음 절의 누적 합과 해시 맵을 씁니다.

또 다른 대표 유형은 "중복 없는 가장 긴 구간"입니다. 조건(중복 없음)이 구간을 줄이면 계속 성립하는 단조성을 가집니다.

```python
def longest_unique_run(events):
    last_seen, left, best = {}, 0, (0, 0)
    for right, e in enumerate(events):
        if e in last_seen and last_seen[e] >= left:
            left = last_seen[e] + 1              # 중복이 생긴 위치 바로 다음으로 왼쪽을 점프
        last_seen[e] = right
        if right - left + 1 > best[1] - best[0]:
            best = (left, right + 1)
    return events[best[0]:best[1]]

clicks = ["home", "search", "item", "cart", "search", "pay", "done", "home"]
print(longest_unique_run(clicks))   # ['item', 'cart', 'search', 'pay', 'done', 'home']
```

## 핵심 개념 3: 누적 합과 차분 배열

**누적 합(prefix sum)** `P[i] = a[0] + … + a[i-1]` (P[0] = 0)를 O(n)에 한 번 만들어 두면, 구간 합 `a[l] + … + a[r-1] = P[r] - P[l]`을 O(1)에 답할 수 있습니다. 날짜 구간을 바꿔 가며 매출 합계를 수천 번 묻는 대시보드라면, 매번 O(구간 길이)로 더하는 대신 질의당 O(1)입니다.

```python
from itertools import accumulate

daily = [120, -30, 80, 45, -10, 200, 60, -20, 90]     # 환불이 반영된 일 매출(음수 가능)
P = [0, *accumulate(daily)]
def range_sum(l, r):                                   # 반열린 구간 [l, r)
    return P[r] - P[l]
print(range_sum(2, 6), sum(daily[2:6]))               # 315 315
```

### 음수가 있어도 되는 구간 개수 세기

"합이 정확히 k인 구간의 개수"는 누적 합으로 바꾸면 "P[r] − P[l] = k인 (l, r) 쌍의 개수", 즉 각 r에 대해 "**앞에서 P[r] − k가 몇 번 나왔는가**"입니다. 해시 맵으로 세면 한 번 훑기로 끝나고, 값의 부호와 무관합니다.

```python
from collections import Counter

def count_subarrays_with_sum(a, k):
    seen = Counter({0: 1})                 # P[0] = 0
    prefix = count = 0
    for x in a:
        prefix += x
        count += seen[prefix - k]          # 앞의 어떤 l에서 P[l] = prefix - k 였다면 구간 합이 k
        seen[prefix] += 1
    return count

def count_brute(a, k):
    return sum(1 for i in range(len(a)) for j in range(i + 1, len(a) + 1) if sum(a[i:j]) == k)

print(count_subarrays_with_sum(daily, 90), count_brute(daily, 90))   # 2 2 — [120, -30] 과 [90]
```

### 차분 배열: 구간 갱신

반대 방향의 문제도 있습니다. 회의실 예약 m건이 각각 "l일부터 r일 전날까지 하루 c명"을 더할 때, 날짜별 총인원을 구하려면 예약마다 구간을 돌면 O(m·길이)입니다. **차분 배열(difference array)** 은 구간의 시작에 +c, 끝에 −c만 표시하고 마지막에 누적 합을 한 번 구합니다. 누적 합의 역연산입니다.

```python
def daily_headcount(days, bookings):
    diff = [0] * (days + 1)
    for l, r, c in bookings:               # [l, r) 구간에 c명
        diff[l] += c
        diff[r] -= c
    return list(accumulate(diff))[:days]

print(daily_headcount(7, [(0, 3, 10), (2, 5, 4), (4, 7, 6)]))   # [10, 10, 14, 4, 10, 6, 6]
```

갱신 m건과 집계를 합쳐 O(m + days)입니다. 앞 강의의 회의실 겹침 계산(시작 +1, 종료 −1 이벤트)이 같은 아이디어입니다. 2차원으로 확장하면 지도 격자의 구간 합(히트맵)도 O(1)에 구할 수 있습니다.

> [!WARNING]
> 부동소수점 값의 누적 합은 오차가 쌓입니다. 큰 누적값 두 개를 빼서 작은 구간 합을 구하면 유효 숫자가 사라질 수 있습니다(파국적 상쇄). 금액은 정수(원 단위)로 저장하고, 실수라면 질의 정밀도 요구를 확인하세요. 일정 간격마다 누적값을 다시 정확히 계산하는 방법도 있습니다.

## 핵심 개념 4: 단조 스택 — 다음 큰 값

"일별 최고 지연 시간에서, 각 날 이후 처음으로 더 높은 날이 며칠 뒤인가?"를 구합니다. 이중 루프면 O(n²)입니다. **단조 스택(monotonic stack)** 은 "아직 자기보다 큰 값을 만나지 못한 날"들을 스택에 쌓아 둡니다. 이 날들의 값은 스택 아래에서 위로 갈수록 **감소** 합니다(크거나 같은 값이 오면 이미 꺼내졌을 것이므로).

```python
def days_until_higher(values):
    answer = [0] * len(values)
    stack = []                                   # 인덱스. 값은 아래→위로 감소(단조)
    for i, v in enumerate(values):
        while stack and values[stack[-1]] < v:   # v가 '처음 만나는 더 큰 값'인 날들을 모두 해결
            j = stack.pop()
            answer[j] = i - j
        stack.append(i)
    return answer                                # 스택에 남은 날은 더 큰 날이 없음(0)

peak = [73, 74, 75, 71, 69, 72, 76, 73]
print(days_until_higher(peak))   # [1, 1, 4, 2, 1, 1, 0, 0]
```

```mermaid
flowchart LR
    S1["i=3 이후 스택<br/>[75, 71]"] --> S2["i=4: 69 push<br/>[75, 71, 69]"]
    S2 --> S3["i=5: 72 도착<br/>69, 71 pop (답 확정)<br/>[75, 72]"]
    S3 --> S4["i=6: 76 도착<br/>72, 75 pop<br/>[76]"]
```

정확성의 근거는 다음과 같습니다. 어떤 날 j가 스택에서 꺼내지는 순간은 j 이후 처음으로 values[j]보다 큰 값을 만난 순간입니다. j와 i 사이의 날들은 모두 values[j] 이하였을 것입니다(더 큰 값이 있었다면 그때 이미 꺼내졌을 테니까요). 복잡도는 분할 상환으로 셉니다. 각 인덱스는 **정확히 한 번 push되고 최대 한 번 pop** 되므로, `while`의 총 실행 횟수는 n 이하이고 전체 O(n)입니다.

단조 스택은 "왼쪽/오른쪽에서 처음 나오는 더 큰(작은) 값"을 묻는 모든 문제의 도구입니다. 히스토그램에서 가장 큰 직사각형, 주가 스팬(오늘 이전으로 연속해서 오늘 이하였던 일수) 등이 그 변형입니다. 스택 자체는 [스택·큐·덱](/courses/cs-ds/01-linear/04-stacks-queues-deques)에서 다뤘습니다.

## 핵심 개념 5: 단조 덱 — 슬라이딩 윈도 최댓값

이제 처음의 대시보드 문제, "길이 k인 창마다 최댓값"을 풉니다. 덱(deque)에 인덱스를 담되, 값이 **감소** 하는 순서를 유지합니다.

- 새 값이 들어오면 뒤에서부터 자기보다 작거나 같은 값을 모두 버립니다. 그 값들은 새 값보다 먼저 창을 떠나면서 새 값보다 작으므로 **앞으로 어떤 창에서도 최댓값이 될 수 없습니다.**
- 앞쪽 인덱스가 창을 벗어나면 앞에서 버립니다.
- 덱의 맨 앞이 항상 현재 창의 최댓값입니다.

```python
from collections import deque

def window_max(values, k):
    dq, out = deque(), []                         # 인덱스, 값은 앞→뒤로 감소
    for i, v in enumerate(values):
        while dq and values[dq[-1]] <= v:         # 영원히 최댓값이 될 수 없는 후보 제거
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:                        # 창을 벗어난 앞쪽 제거
            dq.popleft()
        if i >= k - 1:
            out.append(values[dq[0]])
    return out

def window_max_brute(values, k):
    return [max(values[i:i + k]) for i in range(len(values) - k + 1)]

import random
rng = random.Random(2)
for _ in range(500):
    vals = [rng.randint(0, 20) for _ in range(rng.randint(1, 30))]
    k = rng.randint(1, len(vals))
    assert window_max(vals, k) == window_max_brute(vals, k)
print(window_max([120, 135, 980, 140, 128, 131, 125, 990, 101], 3))
# [980, 980, 980, 140, 131, 990, 990]
```

각 인덱스는 덱에 한 번 들어가고 최대 한 번 나오므로 전체 O(n)이며, k와 무관합니다. 우선순위 큐(힙)로도 풀 수 있지만 O(n log k)이고 창을 벗어난 원소를 지연 삭제하는 처리가 필요합니다. 단조 덱이 더 빠르고 단순합니다.

## 패턴을 알아보는 신호

| 문제의 신호 | 떠올릴 기법 | 선형인 이유 |
|---|---|---|
| 정렬된 배열, 쌍·세 쌍의 합 | 양끝 투 포인터 | 매 단계 후보 하나를 영구 제거 |
| 정렬된 두 목록의 병합·교집합 | 같은 방향 투 포인터 | 포인터가 각자 한 방향으로만 이동 |
| 연속 구간 + 조건이 구간 확장에 단조(양수 합, 중복 없음) | 가변 슬라이딩 윈도 | left, right 모두 최대 n번 이동 |
| 고정 길이 구간의 합·평균 | 고정 윈도 | 들어오는 값 더하고 나가는 값 빼기 |
| 여러 번의 구간 합 질의 | 누적 합 | 전처리 O(n), 질의 O(1) |
| 음수 포함 + 합이 정확히 k인 구간 | 누적 합 + 해시 맵 | 한 번 훑기, 해시 O(1) |
| 여러 번의 구간 갱신 후 집계 | 차분 배열 | 갱신 O(1), 마지막에 누적 합 |
| 다음/이전의 더 큰(작은) 값 | 단조 스택 | 각 원소 push·pop 한 번씩 |
| 슬라이딩 윈도의 최댓값·최솟값 | 단조 덱 | 각 원소 들어오고 나가기 한 번씩 |

## 실무에서는

- **SQL 윈도 함수가 같은 일을 합니다.** `SUM(amount) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)`는 고정 슬라이딩 윈도, `SUM(...) OVER (ORDER BY day)`는 누적 합입니다. 데이터가 DB에 있다면 애플리케이션으로 가져오기 전에 윈도 함수를 검토하세요([조인·집계·윈도](/courses/cs-db/01-relational/03-joins-aggregation-windows)). pandas의 `rolling`, `cumsum`, `diff`도 이 기법의 구현입니다.
- **레이트 리미터** 는 슬라이딩 윈도의 실무형입니다. 요청 시각을 모두 저장하는 "슬라이딩 로그"는 정확하지만 메모리가 많이 들고, 직전 고정 구간과 현재 구간의 카운트를 가중 평균하는 "슬라이딩 카운터"는 근사지만 O(1) 메모리입니다. 정확도와 메모리의 교환입니다.
- **스트리밍 데이터에서 빛납니다.** 이 강의의 기법은 모두 데이터를 한 번, 앞에서부터 읽습니다. 그래서 전체를 메모리에 올리지 않고 실시간 스트림(메트릭, 로그, 센서)에 그대로 적용할 수 있습니다. 단조 덱의 메모리는 창 크기 k 이하입니다.
- **경계와 동점을 명시하세요.** 단조 스택에서 `<`와 `<=`의 선택은 "같은 값을 더 큰 값으로 볼 것인가"를 정합니다. 단조 덱에서 `<=`로 같은 값을 버리는 것은 결과에 영향이 없지만, 인덱스를 답으로 돌려준다면 어느 쪽 인덱스를 원하는지에 따라 달라집니다.

## 정리

- 투 포인터는 "이 후보는 남은 누구와도 답이 될 수 없다"는 제거 논법으로 매 단계 후보를 영구히 버려 O(n)을 얻습니다.
- 슬라이딩 윈도는 조건이 구간 확장·축소에 대해 단조일 때만 성립합니다. 두 포인터가 각각 최대 n번 움직이므로 분할 상환 O(n)입니다.
- 누적 합은 구간 합 질의를 O(1)로, 차분 배열은 구간 갱신을 O(1)로 만듭니다. 음수가 있으면 누적 합과 해시 맵으로 "합이 k인 구간"을 셉니다.
- 단조 스택은 다음/이전의 더 큰 값을, 단조 덱은 슬라이딩 윈도 최댓값을 O(n)에 구합니다. 각 원소가 한 번 들어오고 한 번 나간다는 것이 선형의 근거입니다.
- 이 기법들은 한 번 앞에서부터 읽는 구조라 스트리밍 데이터와 SQL 윈도 함수로 그대로 이어집니다.

## 다음 강의 예고

설계 패러다임 모듈을 마쳤습니다. 다음 모듈에서는 배열을 넘어 **그래프** 로 갑니다. 첫 강의에서는 BFS와 DFS로 그래프를 탐색하고, 의존 관계를 정렬하는 위상 정렬, 순환 의존을 찾는 사이클 탐지, 서로 오갈 수 있는 정점 묶음을 찾는 강한 연결 요소를 다룹니다. 이번 모듈의 그리디·DP·백트래킹이 그래프 위에서 어떻게 다시 나타나는지도 함께 봅니다.
