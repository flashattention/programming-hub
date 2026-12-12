---
title: "정렬 2: 병합·퀵·힙 정렬, 하한, 그리고 Timsort·pdqsort"
summary: "O(n log n) 정렬 세 가지가 각각 무엇을 얻고 무엇을 포기하는지 비교하고, 비교 정렬이 n log n보다 빠를 수 없다는 결정 트리 논증을 이해합니다. 비교하지 않는 계수·기수 정렬로 그 한계를 피하는 법을 보고, 실제 언어 런타임이 쓰는 Timsort와 pdqsort가 이 재료들을 어떻게 조합했는지 살펴봅니다."
duration: 50
level: 중급
tags: [algorithm, sorting, merge-sort, quicksort, heapsort, radix-sort, timsort, pdqsort]
requiresKey: false
objectives:
  - 병합·퀵·힙 정렬의 시간·공간 복잡도, 안정성, 최악 사례를 비교해 상황에 맞게 고를 수 있다
  - 결정 트리 논증으로 비교 기반 정렬의 Ω(n log n) 하한을 설명할 수 있다
  - 키의 범위와 자릿수에 따라 계수 정렬·기수 정렬이 유리한 조건을 판단할 수 있다
  - Timsort와 pdqsort(인트로소트 계열)가 어떤 문제를 해결하려고 어떤 기법을 조합했는지 설명할 수 있다
  - 주요 언어 표준 정렬의 안정성과 내부 알고리즘을 알고 API를 올바르게 고를 수 있다
---

## 왜 필요한가요?

2011년 무렵 여러 웹 프레임워크에서 해시 충돌 공격이 화제가 됐습니다. 공격자가 특별히 고른 입력으로 서버의 해시 테이블을 최악 사례로 몰아넣어 CPU를 묶어 버리는 것이었습니다. 정렬에도 같은 위험이 있습니다. 첫 원소를 피벗으로 고르는 단순한 퀵 정렬은 이미 정렬된 입력에서 O(n²)이 됩니다. "최근 주문 순으로 이미 정렬된 목록을 다시 정렬하는" 평범한 코드가 데이터가 커지는 순간 수십 초씩 멈추는 이유가 될 수 있습니다.

반대 방향의 장면도 있습니다. 매일 밤 수억 건의 이벤트를 사용자 ID로 정렬하는 배치가 있습니다. 키는 64비트 정수이고 비교 정렬로는 n log n의 벽이 있습니다. 비교를 아예 하지 않는 정렬로 바꾸면 이 벽을 넘을 수 있을까요?

이 강의는 이런 판단의 근거를 다룹니다. O(n log n) 정렬 세 가지의 성격, 비교 정렬의 이론적 하한, 하한을 피하는 비교 없는 정렬, 그리고 실제 언어 런타임이 쓰는 하이브리드 정렬입니다.

## 핵심 개념 1: 병합 정렬

**병합 정렬(merge sort)** 은 배열을 반으로 나눠 각각 정렬한 뒤, 정렬된 두 배열을 하나로 합칩니다. 합치는 단계(merge)의 불변식은 "출력에 쓴 원소들은 두 입력에서 가장 작은 원소들이며 정렬되어 있다"입니다.

```python
def merge_sort(a):
    if len(a) <= 1:
        return a
    mid = len(a) // 2
    left, right = merge_sort(a[:mid]), merge_sort(a[mid:])
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:        # '<=' : 같으면 왼쪽 먼저 → 안정 정렬
            out.append(left[i]); i += 1
        else:
            out.append(right[j]); j += 1
    out.extend(left[i:]); out.extend(right[j:])
    return out

print(merge_sort([38, 27, 43, 3, 9, 82, 10]))   # [3, 9, 10, 27, 38, 43, 82]
```

- 깊이 log₂ n의 각 층에서 합치는 일이 O(n)이므로 **항상 Θ(n log n)** 입니다. 최악 사례가 없습니다.
- `<=`로 왼쪽을 먼저 내보내면 **안정적** 입니다.
- 합칠 때 **O(n) 추가 메모리** 가 필요합니다. 제자리 병합 기법도 있지만 복잡하고 느려서 실무에서는 잘 쓰지 않습니다.
- 순차 접근만 하므로 연결 리스트나 디스크·네트워크의 큰 파일을 정렬하는 **외부 정렬(external sort)** 에 알맞습니다. 메모리에 들어가는 조각을 정렬해 파일로 쓰고, 그 파일들을 k-way 병합하는 방식은 DB의 `ORDER BY`가 메모리를 넘칠 때 쓰는 방식이기도 합니다.

병합 단계는 정렬 말고도 쓸모가 있습니다. 오른쪽 원소가 먼저 나갈 때, 왼쪽에 남은 원소 수만큼 역전 쌍이 있다는 것을 알 수 있습니다. 앞 강의에서 O(n²)으로 셌던 역전 쌍을 O(n log n)에 셀 수 있습니다.

```python
def sort_and_count(a):
    if len(a) <= 1:
        return a, 0
    mid = len(a) // 2
    left, x = sort_and_count(a[:mid])
    right, y = sort_and_count(a[mid:])
    out, i, j, cross = [], 0, 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            out.append(left[i]); i += 1
        else:
            out.append(right[j]); j += 1
            cross += len(left) - i     # right[j] 보다 큰 왼쪽 원소들이 모두 역전 쌍
    out.extend(left[i:]); out.extend(right[j:])
    return out, x + y + cross

print(sort_and_count([5, 2, 9, 1, 5, 6])[1])   # 6 — 앞 강의의 삽입 정렬 밀기 횟수와 같다
```

추천 시스템에서 두 순위표가 얼마나 비슷한지 재는 켄달 타우(Kendall tau) 거리가 바로 이 역전 쌍 개수입니다.

## 핵심 개념 2: 퀵 정렬

**퀵 정렬(quicksort)** 은 순서가 반대입니다. 먼저 **분할(partition)** 로 피벗보다 작은 것과 큰 것을 나눈 뒤, 양쪽을 각각 정렬합니다. 합치는 단계가 필요 없습니다.

```python
import random

def quicksort(a, lo=0, hi=None, rng=random.Random(0)):
    """3-way 분할 퀵 정렬(제자리). a[lo..hi] 를 정렬한다."""
    if hi is None:
        hi = len(a) - 1
    while lo < hi:
        p = a[rng.randint(lo, hi)]                 # 무작위 피벗
        lt, i, gt = lo, lo, hi
        # 불변식: a[lo..lt) < p,  a[lt..i) == p,  a[i..gt] 미확인,  a(gt..hi] > p
        while i <= gt:
            if a[i] < p:
                a[lt], a[i] = a[i], a[lt]; lt += 1; i += 1
            elif a[i] > p:
                a[i], a[gt] = a[gt], a[i]; gt -= 1
            else:
                i += 1
        # 작은 쪽만 재귀하고 큰 쪽은 반복으로 처리 → 재귀 깊이 O(log n)
        if lt - lo < hi - gt:
            quicksort(a, lo, lt - 1, rng); lo = gt + 1
        else:
            quicksort(a, gt + 1, hi, rng); hi = lt - 1
    return a

print(quicksort([3, 1, 3, 3, 2, 5, 3, 0, 3]))   # [0, 1, 2, 3, 3, 3, 3, 3, 5]
```

이 코드에는 교과서 퀵 정렬의 세 가지 함정에 대한 대응이 들어 있습니다.

| 함정 | 증상 | 대응 |
|---|---|---|
| 피벗을 항상 첫 원소로 고름 | 이미 정렬된 입력에서 분할이 1 : n−1이 되어 Θ(n²) | 무작위 피벗, 세 값의 중앙값(median-of-3) |
| 같은 값이 아주 많음 | 2-way 분할은 같은 값들을 한쪽에 몰아 Θ(n²) | 3-way 분할(네덜란드 국기 문제): 피벗과 같은 값은 재귀에서 제외 |
| 재귀 깊이 | 최악에 깊이 n → 스택 오버플로 | 작은 쪽만 재귀, 큰 쪽은 반복 |

무작위 피벗을 쓰면 평균 비교 횟수는 약 2n ln n ≈ 1.39 n log₂ n입니다. 병합 정렬보다 비교는 약간 많지만, 제자리에서 연속 메모리를 순차적으로 훑기 때문에 캐시 효율이 좋아 실제로는 대개 더 빠릅니다. 다만 **최악 Θ(n²)을 완전히 없애지는 못하고**, 먼 거리 교환 때문에 **불안정** 합니다.

## 핵심 개념 3: 힙 정렬

**힙 정렬(heapsort)** 은 배열을 최대 힙으로 만든 뒤(O(n)), 루트(최댓값)를 끝으로 보내고 힙을 줄이는 일을 반복합니다. 힙 자체는 [힙과 우선순위 큐](/courses/cs-ds/02-trees/03-heaps-priority-queues)에서 다룹니다.

```python
def heapsort(a):
    def sift_down(i, size):
        while (c := 2 * i + 1) < size:
            if c + 1 < size and a[c + 1] > a[c]:
                c += 1                                # 더 큰 자식
            if a[i] >= a[c]:
                return
            a[i], a[c] = a[c], a[i]
            i = c
    n = len(a)
    for i in range(n // 2 - 1, -1, -1):              # 상향식 힙 만들기: O(n)
        sift_down(i, n)
    for end in range(n - 1, 0, -1):
        # 불변식: a[end+1..n) 은 가장 큰 원소들이 정렬된 상태, a[0..end] 는 최대 힙
        a[0], a[end] = a[end], a[0]
        sift_down(0, end)
    return a

print(heapsort([38, 27, 43, 3, 9, 82, 10]))   # [3, 9, 10, 27, 38, 43, 82]
```

힙 정렬은 **제자리이면서 최악 O(n log n)** 이라는, 병합·퀵 정렬 어느 쪽도 갖지 못한 조합을 가집니다. 대신 부모-자식 사이를 멀리 뛰어다니는 접근 패턴 때문에 캐시 효율이 나쁘고, 불안정하며, 적응성도 없습니다. 그래서 단독으로는 잘 쓰이지 않고, 뒤에서 볼 인트로소트·pdqsort의 **안전장치** 로 쓰입니다.

| | 병합 정렬 | 퀵 정렬(무작위 피벗) | 힙 정렬 |
|---|---|---|---|
| 평균 시간 | Θ(n log n) | Θ(n log n) | Θ(n log n) |
| 최악 시간 | Θ(n log n) | Θ(n²) | Θ(n log n) |
| 추가 메모리 | O(n) | O(log n) 스택 | O(1) |
| 안정성 | 안정 | 불안정 | 불안정 |
| 캐시 효율 | 좋음(순차) | 매우 좋음 | 나쁨 |
| 쓰이는 곳 | 안정 정렬, 외부 정렬 | 범용 불안정 정렬의 핵심 | 최악 사례 방어 |

## 핵심 개념 4: 비교 정렬의 하한

세 정렬 모두 n log n에 머무는 것은 우연이 아닙니다. 원소끼리의 **비교만으로** 순서를 알아내는 모든 알고리즘은 최악의 경우 Ω(n log n)번 비교해야 합니다.

근거는 **결정 트리(decision tree)** 입니다. 비교 정렬의 실행은 "a < b인가?"라는 질문에 예/아니오로 갈라지는 이진 트리로 그릴 수 있습니다. 원소 3개라면 다음과 같습니다.

```mermaid
flowchart TD
    R{"a < b ?"} -->|예| L{"b < c ?"}
    R -->|아니오| RR{"a < c ?"}
    L -->|예| O1["a b c"]
    L -->|아니오| L2{"a < c ?"}
    L2 -->|예| O2["a c b"]
    L2 -->|아니오| O3["c a b"]
    RR -->|예| O4["b a c"]
    RR -->|아니오| R2{"b < c ?"}
    R2 -->|예| O5["b c a"]
    R2 -->|아니오| O6["c b a"]
```

- 서로 다른 입력 순서는 n!가지이고, 각각 다른 재배치가 필요하므로 잎(leaf)이 적어도 n!개 있어야 합니다.
- 높이 h인 이진 트리의 잎은 최대 2ʰ개입니다. 따라서 2ʰ ≥ n!, 즉 h ≥ log₂(n!)입니다.
- 스털링 근사로 log₂(n!) = n log₂ n − n log₂ e + O(log n) ≈ n log₂ n − 1.44n입니다.

```python
import math

for n in [10, 1_000, 1_000_000]:
    lower = math.lgamma(n + 1) / math.log(2)        # log2(n!)
    print(f"n={n:>9,}  log2(n!)={lower:>14,.0f}  n*log2(n)={n * math.log2(n):>14,.0f}")
# n=       10  log2(n!)=            22  n*log2(n)=            33
# n=    1,000  log2(n!)=         8,529  n*log2(n)=         9,966
# n=1,000,000  log2(n!)=    18,488,885  n*log2(n)=    19,931,569
```

트리의 높이는 최악의 비교 횟수이므로 어떤 비교 정렬도 이보다 적게 비교할 수 없습니다. 평균에 대해서도 같은 하한이 성립합니다. 병합 정렬은 이 하한에 상수까지 매우 가깝습니다.

> [!NOTE]
> 하한은 **최악·평균** 에 대한 것입니다. 이미 정렬된 입력에서 n−1번만 비교하고 끝나는 적응형 정렬은 하한과 모순되지 않습니다. 정확한 말은 "역전 쌍이나 런(run) 구조가 적은 입력은 더 빨리 정렬할 수 있다"이고, Timsort가 바로 이 점을 노립니다.

## 핵심 개념 5: 비교하지 않는 정렬

하한의 전제는 "비교만으로"입니다. 키가 작은 범위의 정수이거나 자릿수로 쪼갤 수 있으면 비교 없이 위치를 바로 계산할 수 있습니다.

**계수 정렬(counting sort)** 은 키가 0 이상 k 미만의 정수일 때 각 값의 개수를 센 뒤, 누적 합으로 각 키가 들어갈 시작 위치를 계산합니다. O(n + k) 시간과 O(n + k) 메모리가 듭니다. 뒤에서부터 채우거나(아래처럼) 시작 위치를 앞에서부터 증가시키면 **안정적** 입니다.

**기수 정렬(radix sort)** 의 LSD(Least Significant Digit) 방식은 가장 낮은 자리부터 안정 계수 정렬을 반복합니다. 앞 강의의 "덜 중요한 기준부터 안정 정렬" 원리 그대로입니다.

```python
def counting_sort_by(a, key, k):
    count = [0] * (k + 1)
    for x in a:
        count[key(x) + 1] += 1
    for d in range(k):                       # 누적 합 → 각 키의 시작 위치
        count[d + 1] += count[d]
    out = [None] * len(a)
    for x in a:                              # 앞에서부터 채우므로 안정적
        out[count[key(x)]] = x
        count[key(x)] += 1
    return out

def radix_sort(a, base=256):
    if not a:
        return a
    shift, biggest = 0, max(a)
    while (biggest >> shift) > 0:             # 8비트씩 끊어 낮은 자리부터
        a = counting_sort_by(a, lambda x: (x >> shift) & (base - 1), base)
        shift += 8
    return a

user_ids = [905_113, 12, 77_001, 905_100, 3, 77_001, 400_000_000]
print(radix_sort(user_ids))   # [3, 12, 77001, 77001, 905100, 905113, 400000000]
```

32비트 키를 8비트씩 나누면 4번의 패스로 끝나므로 O(4·(n + 256)) = O(n)입니다. 그러나 이것이 항상 빠른 것은 아닙니다.

- 키가 정수(또는 고정 길이 바이트열)여야 합니다. 임의의 비교 함수로 정렬하는 범용 API에는 쓸 수 없습니다.
- 패스마다 입력 전체를 읽고 쓰며 O(n) 추가 메모리가 필요합니다. n이 작으면 상수 비용 때문에 비교 정렬이 빠릅니다.
- 계수 정렬은 k가 n보다 훨씬 크면(예: 키 범위 10⁹, 원소 1,000개) 오히려 손해입니다.

그래서 기수 정렬은 수억 개의 정수 키, GPU 정렬, DB 내부의 정규화된 키 정렬처럼 조건이 맞는 곳에서 주로 쓰입니다.

## 핵심 개념 6: 실제 런타임의 정렬 — Timsort와 pdqsort

실무 정렬은 한 가지 알고리즘이 아니라, 지금까지 본 재료들의 장점만 조합한 **하이브리드** 입니다. 크게 두 계열이 있습니다.

### 인트로소트에서 pdqsort로 (불안정 정렬 계열)

**인트로소트(introsort)** 는 1997년 데이비드 머서(David Musser)가 제안했습니다. 퀵 정렬로 시작하되 재귀 깊이가 약 2·log₂ n을 넘으면 "피벗 운이 나쁘다"고 보고 그 구간을 힙 정렬로 바꾸고, 작은 구간은 삽입 정렬로 마무리합니다. 평균은 퀵 정렬만큼 빠르고 최악은 O(n log n)으로 보장됩니다. GCC의 libstdc++ `std::sort`가 대표적인 구현입니다.

**pdqsort(pattern-defeating quicksort)** 는 오슨 피터스(Orson Peters)가 인트로소트를 발전시킨 것입니다.

```mermaid
flowchart TD
    S["구간 정렬 요청"] --> SM{"작은 구간인가?"}
    SM -->|예| INS["삽입 정렬"]
    SM -->|아니오| PV["피벗 선택<br/>(중앙값-3, 큰 구간은 ninther)"]
    PV --> PT["분할<br/>(키가 단순하면 분기 없는 블록 분할)"]
    PT --> CK{"분할 결과 검사"}
    CK -->|"교환이 거의 없었다<br/>(이미 정렬된 패턴 의심)"| PI["부분 삽입 정렬 시도<br/>(이동이 많아지면 중단)"]
    CK -->|"한쪽으로 크게 치우침"| BAD["일부 원소를 섞어 패턴 깨기<br/>나쁜 분할이 누적되면 힙 정렬"]
    CK -->|정상| REC["양쪽 재귀"]
```

- 이미 정렬된 입력, 역순 입력, 같은 값이 많은 입력 같은 **패턴을 감지** 해 선형에 가깝게 처리합니다.
- 나쁜 분할이 반복되면 원소 일부를 섞어 적대적 패턴을 깨고, 그래도 계속되면 힙 정렬로 넘어가 **최악 O(n log n)** 을 보장합니다.
- 비교가 싼 기본형 키에 대해서는 BlockQuicksort의 분기 없는(branchless) 분할로 분기 예측 실패를 줄입니다.

Go는 1.19부터 `sort` 패키지에 pdqsort를 쓰고, Rust의 `sort_unstable`은 pdqsort를 쓰다가 1.81(2024년 9월)부터 그 후속인 ipnsort로 바뀌었습니다.

### Timsort (안정 정렬 계열)

**Timsort** 는 팀 피터스(Tim Peters)가 2002년 Python을 위해 만든 안정 정렬입니다. 출발점은 "실제 데이터는 무작위가 아니라 이미 정렬된 구간이 많다"는 관찰입니다.

1. **런 찾기**: 입력을 훑어 이미 오름차순이거나 엄격한 내림차순인 구간(런)을 찾습니다. 내림차순 런은 뒤집습니다. 엄격한 내림차순만 뒤집는 것은 같은 값의 순서를 뒤바꾸지 않기 위해서, 즉 안정성 때문입니다.
2. **짧은 런 늘리기**: 런이 너무 짧으면 이진 삽입 정렬로 일정 길이(minrun, 전통적으로 32~64 사이에서 n에 맞춰 계산)까지 늘립니다.
3. **병합 정책**: 런을 스택에 쌓으면서, 길이가 비슷한 런끼리 병합되도록 규칙을 지킵니다. 불균형한 병합을 피해야 전체가 O(n log n)이 됩니다.
4. **갤로핑(galloping)**: 병합 중 한쪽 런에서 연달아 여러 번(초기 기준 7번) 원소가 나오면, 하나씩 비교하는 대신 지수 탐색으로 "몇 개를 한꺼번에 옮길 수 있는지" 찾습니다. 서로 겹치지 않는 런의 병합이 비교 몇 번으로 끝납니다.

결과적으로 Timsort는 최악 O(n log n), 이미 정렬된 입력에서 n−1번 비교의 O(n)이며, 런이 적을수록 빨라집니다. 직접 확인해 보겠습니다.

```python
from functools import cmp_to_key

def comparisons(data):
    count = 0
    def cmp(x, y):
        nonlocal count
        count += 1
        return (x > y) - (x < y)
    sorted(data, key=cmp_to_key(cmp))
    return count

n = 100_000
rng = random.Random(1)
ascending = list(range(n))
two_runs = list(range(0, n, 2)) + list(range(1, n, 2))      # 정렬된 런 2개를 이어 붙임
shuffled = ascending[:]; rng.shuffle(shuffled)
print("정렬됨  :", comparisons(ascending))    # 99,999 = n-1
print("역순    :", comparisons(ascending[::-1]))
print("런 2개  :", comparisons(two_runs))
print("무작위  :", comparisons(shuffled))     # log2(n!) ≈ 1,516,705 보다 조금 많다
```

정렬된 입력과 역순 입력은 n−1번(99,999번), 런 두 개짜리 입력은 약 2n번(199,999번)이면 끝나지만, 무작위 입력은 약 153만 번으로 결정 트리 하한(약 152만 번)에 바짝 붙습니다.

Timsort의 병합 정책에는 흥미로운 역사가 있습니다. 2015년 연구진이 형식 검증 도구(KeY)로 Java의 Timsort 구현을 검증하다가, 런 스택이 지키려던 불변식이 특정 런 길이 패턴에서 깨진다는 것을 발견했습니다. 이 때문에 Java 구현에서는 미리 잡아 둔 스택 크기를 넘어 예외가 날 수 있었고, Python과 Java가 각각 수정했습니다. 이후 CPython 3.11은 병합 순서를 정하는 규칙 자체를 먼로(Munro)와 와일드(Wild)의 **powersort** 정책으로 바꿨습니다. 런 찾기·이진 삽입 정렬·갤로핑 병합은 그대로이고, "어느 런끼리 언제 합칠지"만 증명 가능한 거의 최적의 규칙으로 바뀐 것입니다. 불변식을 정확히 세우는 일이 얼마나 미묘한지 보여 주는 사례입니다.

### 언어별 표준 정렬 정리

| 언어·API | 안정성 | 알고리즘 |
|---|---|---|
| Python `list.sort`, `sorted` | 안정 | Timsort (3.11부터 powersort 병합 정책) |
| Java `Arrays.sort(Object[])`, `List.sort` | 안정 | Timsort (JDK 7부터) |
| Java `Arrays.sort(int[])` 등 기본형 | (구별 불필요) | 듀얼 피벗 퀵 정렬 계열 |
| JavaScript V8 `Array.prototype.sort` | 안정 (ES2019 명세) | Timsort (V8 7.0부터) |
| Rust `slice::sort` / `sort_unstable` | 안정 / 불안정 | driftsort / ipnsort (1.81부터, 이전은 병합 계열 / pdqsort) |
| Go `sort.Sort`, `slices.Sort` | 불안정 | pdqsort (1.19부터) |
| Go `sort.Stable`, `slices.SortStableFunc` | 안정 | 삽입 정렬 + 제자리 병합 |
| C++ `std::sort` / `std::stable_sort` | 불안정 / 안정 | 구현마다 다름(libstdc++는 인트로소트) / 병합 정렬 |

## 실무에서는

- **직접 퀵 정렬을 짜지 마세요.** 표준 정렬은 위의 함정을 모두 방어한 결과물입니다. 직접 구현해야 한다면(임베디드, 특수 자료형) 최소한 무작위 피벗·3-way 분할·깊이 제한을 넣으세요.
- **안정성이 필요하면 안정 API를 명시적으로 고르세요.** Rust의 `sort`와 `sort_unstable`, C++의 `stable_sort`와 `sort`처럼 이름이 나뉜 언어에서는 "불안정 쪽이 더 빠르다"는 이유만으로 바꾸기 전에 동점 순서에 의존하는 코드가 없는지 확인해야 합니다.
- **비교 함수는 일관되어야 합니다.** 비대칭이거나 추이성이 없는 비교 함수(예: 무작위를 섞는 비교, NaN이 섞인 부동소수점 비교)는 정렬 결과를 망가뜨리고, 일부 구현에서는 예외를 일으킵니다. Java의 "Comparison method violates its general contract!" 오류가 이 경우입니다.
- **비교 정렬로 충분한지 먼저 재세요.** 수천만 개 이하는 표준 정렬이 대개 충분합니다. 기수 정렬은 키가 고정 길이 정수이고 데이터가 매우 크며, 정렬이 실제 병목으로 측정된 경우에 검토합니다.
- **다 정렬할 필요가 없을 수도 있습니다.** 상위 k개만 필요하면 힙(`heapq.nlargest`)으로 O(n log k), 중앙값 하나만 필요하면 선택 알고리즘(quickselect, C++ `nth_element`)으로 평균 O(n)입니다.

## 정리

- 병합 정렬은 항상 Θ(n log n)이고 안정적이지만 O(n) 메모리가 필요합니다. 병합 단계로 역전 쌍도 셀 수 있습니다.
- 퀵 정렬은 제자리이고 실제로 빠르지만 최악 Θ(n²)과 불안정성이 있습니다. 무작위 피벗, 3-way 분할, 작은 쪽 재귀로 방어합니다.
- 힙 정렬은 제자리이면서 최악 O(n log n)이지만 캐시 효율이 나빠 주로 안전장치로 쓰입니다.
- 비교 정렬은 결정 트리의 잎이 n!개 필요하므로 최악·평균 Ω(n log n)번 비교합니다.
- 계수·기수 정렬은 키 구조를 이용해 하한을 피하지만, 키의 종류와 범위에 제약이 있습니다.
- 실제 런타임은 하이브리드입니다. 불안정 계열은 인트로소트 → pdqsort, 안정 계열은 Timsort(→ powersort 정책, driftsort)로 발전했습니다.

## 다음 강의 예고

정렬된 데이터가 있으면 할 수 있는 가장 강력한 일, **이진 탐색** 을 다룹니다. 단순히 값을 찾는 것을 넘어 "조건이 처음 참이 되는 경계"를 찾는 틀로 일반화하고, 이를 이용해 최적화 문제를 판정 문제로 바꾸는 매개변수 탐색, 그리고 수십 년간 반복된 이진 탐색의 흔한 버그를 살펴봅니다.

## 더 읽을거리

- [Objects/listsort.txt — CPython의 Timsort 설계 문서](https://github.com/python/cpython/blob/main/Objects/listsort.txt)
- [bpo-34561: powersort 병합 정책으로 전환한 커밋 안내](https://www.python.org/pipermail/python-checkins/2021-September/172195.html)
- [Go issue 50154: sort 패키지에 pdqsort 도입](https://golang.org/issue/50154)
- [Rust PR #124032: driftsort·ipnsort 도입](https://github.com/rust-lang/rust/pull/124032)
