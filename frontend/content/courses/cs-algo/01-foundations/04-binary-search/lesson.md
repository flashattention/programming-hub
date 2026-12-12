---
title: "이진 탐색: 경계 찾기와 매개변수 탐색"
summary: "이진 탐색을 '값 찾기'가 아니라 '단조 조건이 처음 참이 되는 경계 찾기'로 일반화합니다. 반열린 구간 불변식으로 off-by-one 없는 템플릿을 만들고, 최적화 문제를 판정 문제로 바꾸는 매개변수 탐색을 익히며, 수십 년간 반복된 이진 탐색 버그의 원인을 짚습니다."
duration: 45
level: 초급
tags: [algorithm, binary-search, bisect, parametric-search, lower-bound]
requiresKey: false
objectives:
  - 문제를 단조 술어(거짓…거짓 참…참)의 경계 찾기로 바꿔 표현할 수 있다
  - 반열린 구간 불변식으로 lower_bound·upper_bound를 off-by-one 없이 구현하고 정확성을 설명할 수 있다
  - 최적화 문제를 판정 문제로 바꿔 답의 범위에서 이진 탐색하는 매개변수 탐색을 적용할 수 있다
  - 중간값 오버플로, 무한 루프, 비단조 조건 같은 흔한 버그를 찾아 고칠 수 있다
---

## 왜 필요한가요?

어제 배포 뒤로 API 응답 시간이 두 배가 됐습니다. 지난 배포와 이번 배포 사이에 커밋이 1,000개 있습니다. 하나씩 빌드해서 벤치마크를 돌리면 며칠이 걸립니다. `git bisect`는 중간 커밋 하나를 시험하고, 느리면 앞쪽 절반을, 빠르면 뒤쪽 절반을 남깁니다. 약 10번(log₂ 1000 ≈ 10)의 시험으로 범인 커밋을 찾습니다.

또 다른 장면입니다. 물류센터가 "주문 순서를 지키면서 5일 안에 모두 출고하려면 하루 출고 용량이 최소 얼마여야 하나요?"라고 묻습니다. 가능한 용량을 하나씩 늘려 가며 시뮬레이션하면 너무 느립니다. 그런데 용량 c로 가능하면 c보다 큰 용량으로도 반드시 가능합니다. 이 단조성 하나만 있으면 이진 탐색으로 답을 찾을 수 있습니다.

두 장면 모두 "정렬된 배열에서 값 찾기"가 아닙니다. 공통점은 **"어떤 조건이 한 번 참이 되면 그 뒤로 계속 참"** 이라는 구조이고, 이진 탐색의 본질은 이 경계를 찾는 일입니다.

## 핵심 개념 1: 단조 술어의 경계

인덱스(또는 후보 값) x에 대한 참/거짓 조건 P(x)가 다음 모양이면 **단조(monotone)** 라고 합니다.

```mermaid
flowchart LR
    A["P(0) 거짓"] --> B["P(1) 거짓"] --> C["P(2) 거짓"] --> D["P(3) 참<br/>← 찾는 경계"] --> E["P(4) 참"] --> F["P(5) 참"]
```

이진 탐색이 찾는 것은 **처음으로 참이 되는 위치** 입니다. 거의 모든 이진 탐색 문제가 이 틀로 바뀝니다.

| 문제 | 술어 P(x) |
|---|---|
| 정렬된 배열에서 target 이상인 첫 위치 | `a[x] >= target` |
| target보다 큰 첫 위치 | `a[x] > target` |
| 성능 회귀를 일으킨 첫 커밋 | `커밋 x가 느리다` |
| 5일 안에 출고 가능한 최소 용량 | `용량 x로 5일 안에 가능하다` |
| 정렬된 로그에서 09:00 이후 첫 줄 | `log[x].time >= "09:00"` |

"값이 있는가"는 경계를 찾은 뒤 그 위치의 값을 확인하면 됩니다. 문제를 이렇게 바꾸면 "같은 값이 여러 개면 어느 것을 찾나?", "없으면 무엇을 돌려주나?" 같은 질문에 자연스러운 답이 생깁니다.

## 핵심 개념 2: 반열린 구간 템플릿

이진 탐색은 짧지만 틀리기 쉬운 코드로 악명이 높습니다. 존 벤틀리(Jon Bentley)의 『Programming Pearls』에는 전문 프로그래머들에게 이진 탐색을 짜게 했더니 대부분이 버그를 냈다는 일화가 실려 있습니다. 해결책은 **불변식을 먼저 정하고 코드를 그에 맞추는 것** 입니다.

```python
def first_true(lo: int, hi: int, pred) -> int:
    """[lo, hi) 에서 pred 가 처음 참인 위치. 모두 거짓이면 hi.
    전제: pred 는 단조(거짓...거짓 참...참)."""
    # 불변식: lo 왼쪽(원래 lo부터 lo-1까지)은 모두 거짓, hi 부터 오른쪽은 모두 참
    while lo < hi:
        mid = (lo + hi) // 2           # lo <= mid < hi
        if pred(mid):
            hi = mid                   # mid 가 참 → 경계는 mid 이하
        else:
            lo = mid + 1               # mid 가 거짓 → 경계는 mid+1 이상
    return lo                          # lo == hi : 거짓과 참이 만나는 곳

def lower_bound(a, target):            # target 이상인 첫 위치
    return first_true(0, len(a), lambda i: a[i] >= target)

def upper_bound(a, target):            # target 초과인 첫 위치
    return first_true(0, len(a), lambda i: a[i] > target)

prices = [1200, 1500, 1500, 1500, 2800, 3100]
print(lower_bound(prices, 1500), upper_bound(prices, 1500))   # 1 4
print(upper_bound(prices, 1500) - lower_bound(prices, 1500))  # 3  ← 1500원 상품 개수
print(lower_bound(prices, 9999))                              # 6  ← 없으면 len(a)
```

정확성을 앞서 배운 세 단계로 확인합니다.

- **초기화**: 처음에는 lo 왼쪽도, hi 오른쪽도 비어 있으므로 불변식은 자명하게 참입니다.
- **유지**: `mid`는 항상 `[lo, hi)` 안에 있습니다. `pred(mid)`가 참이면 단조성에 의해 mid 이후가 모두 참이므로 `hi = mid`로 옮겨도 불변식이 유지됩니다. 거짓이면 mid 이하가 모두 거짓이므로 `lo = mid + 1`이 안전합니다.
- **종료**: 매 반복 `hi - lo`가 엄격히 줄어듭니다(변량). `lo == hi`가 되면 왼쪽은 모두 거짓, 그 자리부터는 모두 참이므로 lo가 바로 경계입니다.

반복마다 구간이 절반으로 줄어 O(log n)입니다. 10억 개에서도 30번이면 끝납니다.

> [!TIP]
> `[lo, hi)` 반열린 구간을 쓰면 "구간이 비었다"가 `lo == hi`, "원소 개수"가 `hi - lo`로 깔끔하게 표현되고, Python의 `range`·슬라이스와도 일치합니다. 닫힌 구간 `[lo, hi]`를 쓰는 코드도 맞게 짤 수 있지만, 한 코드 안에서 두 관례를 섞는 순간 off-by-one 버그가 생깁니다.

### 표준 라이브러리: bisect

Python에서는 직접 짤 필요 없이 `bisect` 모듈을 씁니다. `bisect_left`가 lower_bound, `bisect_right`가 upper_bound입니다. Python 3.10부터는 `key` 인자도 받습니다.

```python
import bisect

assert bisect.bisect_left(prices, 1500) == lower_bound(prices, 1500)
assert bisect.bisect_right(prices, 1500) == upper_bound(prices, 1500)

logs = [("08:58:10", "health ok"), ("08:59:59", "deploy start"),
        ("09:00:00", "deploy done"), ("09:00:03", "latency p99 820ms"), ("09:01:30", "rollback")]
start = bisect.bisect_left(logs, "09:00:00", key=lambda r: r[0])     # 3.10+ : key 인자
end = bisect.bisect_left(logs, "09:01:00", key=lambda r: r[0])
print(logs[start:end])   # [('09:00:00', 'deploy done'), ('09:00:03', 'latency p99 820ms')]
```

정렬된 로그에서 시간 범위를 자르는 이 패턴은 실무에서 자주 쓰입니다. `[start, end)` 반열린 구간이라 경계 시각이 겹치는 일도 없습니다.

## 핵심 개념 3: 매개변수 탐색 — 최적화를 판정으로

물류센터 문제로 돌아갑니다. 주문 무게가 순서대로 주어지고, 하루에 실을 수 있는 총무게(용량) c 안에서 앞에서부터 순서대로 출고합니다. 며칠 안에 끝내려면 최소 c가 얼마인지 묻습니다.

"최소 c를 구하라"는 **최적화 문제** 는 어렵지만, "c로 D일 안에 가능한가?"라는 **판정 문제** 는 앞에서부터 담아 보면 O(n)에 풀립니다. 그리고 판정 결과는 c에 대해 단조입니다. c로 가능하면 더 큰 용량으로는 같은 배치를 그대로 쓸 수 있으니까요. 그러므로 "가능한 첫 c"를 이진 탐색으로 찾으면 됩니다. 이것이 **매개변수 탐색(parametric search)** 입니다.

```python
def days_needed(weights, cap):
    days, load = 1, 0
    for w in weights:
        if load + w > cap:          # 오늘 더 못 싣는다 → 다음 날
            days, load = days + 1, 0
        load += w
    return days

def min_capacity(weights, max_days):
    lo = max(weights)               # 이보다 작으면 가장 무거운 주문을 못 싣는다
    hi = sum(weights) + 1           # sum 이면 하루에 끝나므로 반드시 참 (반열린 구간 끝)
    return first_true(lo, hi, lambda cap: days_needed(weights, cap) <= max_days)

orders = [120, 340, 80, 260, 410, 150, 90, 300, 220, 170]   # kg, 출고 순서 고정
for d in [1, 3, 5]:
    c = min_capacity(orders, d)
    print(f"{d}일 → 최소 {c}kg/일 (검증: {days_needed(orders, c)}일, c-1이면 {days_needed(orders, c - 1)}일)")
# 1일 → 최소 2140kg/일 (검증: 1일, c-1이면 2일)
# 3일 → 최소 800kg/일 (검증: 3일, c-1이면 4일)
# 5일 → 최소 540kg/일 (검증: 5일, c-1이면 6일)
```

탐색 범위를 정하는 근거가 중요합니다. 하한은 가장 무거운 주문(이보다 작으면 어떤 날에도 못 실음), 상한은 전체 합(하루에 끝남)입니다. 판정 한 번이 O(n)이고 반복은 log₂(합계)번이므로 전체 O(n log S)입니다.

```python
import random

def min_capacity_brute(weights, max_days):     # 대조용: 하나씩 늘려 보기
    cap = max(weights)
    while days_needed(weights, cap) > max_days:
        cap += 1
    return cap

rng = random.Random(3)
for _ in range(300):
    ws = [rng.randint(1, 50) for _ in range(rng.randint(1, 12))]
    d = rng.randint(1, len(ws))
    assert min_capacity(ws, d) == min_capacity_brute(ws, d)
print("매개변수 탐색 결과가 전수 조사와 일치")
```

매개변수 탐색이 쓰이는 전형적인 질문은 "**최소 몇이면 가능한가**" 또는 "**최대 몇까지 가능한가**"입니다. 최소 서버 수, 최대 허용 지연, 최소 배터리 용량, 최대 동시 접속 수 같은 용량 계획 질문이 모두 이 모양입니다. 조건은 단 하나, 판정이 단조여야 합니다.

### 실수 범위의 이진 탐색

답이 실수라면 "lo와 hi가 같아질 때까지"는 끝나지 않을 수 있습니다. 부동소수점에서는 오차 범위로 멈추거나, **반복 횟수를 고정** 하는 편이 안전합니다. 100번 반복하면 구간이 2¹⁰⁰분의 1로 줄어 double 정밀도를 넘어섭니다.

```python
def solve_rate(target_total, principal=1_000_000, months=12):
    """월 복리 이율 r 을 찾는다: principal * (1+r)^months == target_total"""
    lo, hi = 0.0, 1.0
    for _ in range(100):             # 종료 조건을 오차가 아니라 횟수로
        mid = (lo + hi) / 2
        if principal * (1 + mid) ** months >= target_total:
            hi = mid
        else:
            lo = mid
    return hi

r = solve_rate(1_120_000)
print(f"월 이율 {r:.6%}")           # 약 0.948879%
```

## 핵심 개념 4: 흔한 버그와 원인

| 버그 | 원인 | 예방 |
|---|---|---|
| 무한 루프 | `lo = mid`로 갱신하는데 `mid = (lo+hi)//2`가 lo와 같아질 수 있음 | 구간이 반드시 줄어드는지(변량) 확인. 템플릿은 `lo = mid + 1`, `hi = mid` |
| 정답 하나 차이 | 닫힌 구간과 반열린 구간을 섞음 | 한 가지 관례만, 불변식을 주석으로 |
| 중간값 오버플로 | 고정 폭 정수에서 `lo + hi`가 넘침 | `lo + (hi - lo) / 2` |
| 틀린 답, 하지만 가끔만 | 술어가 단조가 아님 | 단조성을 증명하거나 무작위 대조 테스트 |
| 찾는 값이 없을 때 오류 | 반환값 `len(a)`를 확인하지 않고 인덱싱 | 경계를 찾은 뒤 `i < len(a) and a[i] == target` 확인 |
| 실수 탐색이 끝나지 않음 | 부동소수점에서 `lo == hi`가 오지 않음 | 반복 횟수 고정 |

중간값 오버플로에는 유명한 사연이 있습니다. 2006년 조슈아 블로크(Joshua Bloch)가 Java 표준 라이브러리 `Arrays.binarySearch`에 이 버그가 9년 가까이 숨어 있었다고 밝혔습니다. 원소가 2³⁰개(약 10억 개)를 넘는 배열에서 `(low + high) / 2`가 int 범위를 넘어 음수가 되는 것이었습니다. 『Programming Pearls』의 이진 탐색 코드에도 같은 문제가 있었습니다. 당시에는 그런 크기의 배열이 드물어 아무도 몰랐던 것입니다. Python 정수는 크기 제한이 없어 이 문제가 없지만, Java·C·Rust의 고정 폭 정수에서는 여전히 유효합니다.

무한 루프 버그는 "최대값 찾기" 변형을 짤 때 자주 나옵니다.

```python
def last_true_buggy(lo, hi, pred, limit=50):
    """[lo, hi] 에서 마지막으로 참인 위치(참...참 거짓...거짓)를 찾으려는 잘못된 코드"""
    steps = 0
    while lo < hi:
        steps += 1
        if steps > limit:
            return "무한 루프!"
        mid = (lo + hi) // 2          # 내림 → lo + 1 == hi 일 때 mid == lo
        if pred(mid):
            lo = mid                  # 구간이 줄지 않는다
        else:
            hi = mid - 1
    return lo

def last_true(lo, hi, pred):
    while lo < hi:
        mid = (lo + hi + 1) // 2      # 올림 → mid > lo 가 보장되어 lo = mid 가 진행한다
        if pred(mid):
            lo = mid
        else:
            hi = mid - 1
    return lo

within_budget = lambda servers: servers * 3_000 <= 20_000      # 예산 안에서 최대 서버 수
print(last_true_buggy(0, 100, within_budget))   # 무한 루프!
print(last_true(0, 100, within_budget))         # 6
```

가장 깔끔한 해법은 아예 이 변형을 쓰지 않는 것입니다. "마지막으로 참인 위치"는 "`not pred`가 처음 참인 위치 − 1"이므로 앞의 `first_true` 템플릿 하나로 모든 경우를 처리할 수 있습니다.

```python
print(first_true(0, 101, lambda s: not within_budget(s)) - 1)   # 6
```

> [!WARNING]
> 술어가 단조가 아니면 이진 탐색은 **아무 경계나** 돌려주며, 오류도 내지 않습니다. 예를 들어 "이 커밋에서 테스트가 실패한다"는 술어는 중간에 다른 이유로 잠깐 깨졌다 고쳐진 커밋이 있으면 단조가 아닙니다. `git bisect`가 엉뚱한 커밋을 지목한다면 이 가능성을 먼저 의심하고, 빌드가 안 되는 커밋은 `git bisect skip`으로 건너뜁니다.

## 핵심 개념 5: 끝을 모를 때 — 지수 탐색

탐색 범위의 상한을 모를 때가 있습니다. 무한 스트림이나 크기를 모르는 API 페이지, 혹은 답이 작을 가능성이 높은 경우입니다. 이때는 1, 2, 4, 8, …로 상한을 두 배씩 늘려 처음 참이 되는 구간을 찾은 뒤, 그 안에서 이진 탐색합니다. 이것이 **지수 탐색(exponential search)** 이고, 경계 위치가 k일 때 O(log k)입니다. 전체 크기 n이 아니라 **답의 위치** 에 비례한다는 점이 핵심입니다.

```python
def first_true_unbounded(pred):
    hi = 1
    while not pred(hi):              # 1, 2, 4, 8, ... 상한 찾기
        hi *= 2
    return first_true(hi // 2, hi + 1, pred)

print(first_true_unbounded(lambda x: x * x >= 1_000_000))   # 1000
```

앞 강의의 Timsort 갤로핑 모드가 바로 이 기법입니다. 병합할 때 한쪽 런에서 몇 개를 연속으로 가져갈 수 있는지를 지수 탐색으로 찾기 때문에, 겹치지 않는 런의 병합이 비교 몇 번으로 끝납니다.

## 실무에서는

- **`bisect`를 먼저 떠올리세요.** 정렬된 타임스탬프 목록에서 범위 자르기, 구간표(요금 구간·세율 구간)에서 해당 구간 찾기, 정렬 상태를 유지하며 삽입(`insort`)이 대표적인 쓰임입니다.
- **판정 비용이 비싼 이진 탐색** 도 많습니다. `git bisect`의 판정은 빌드와 테스트이고, 부하 테스트로 "최대 허용 RPS"를 찾는 판정은 몇 분짜리 실험입니다. 이때는 반복 횟수 log₂(범위)를 미리 계산해 일정을 잡고, 판정이 결정적인지(같은 커밋을 두 번 시험하면 같은 결과인지)부터 확인하세요. 노이즈가 있는 판정은 단조성을 깨뜨립니다. `git bisect run <스크립트>`로 판정을 자동화할 수 있습니다.
- **DB는 이진 탐색 대신 B+트리를 씁니다.** 디스크나 캐시 라인 단위로 읽는 환경에서는 한 번에 여러 키를 비교하는 넓은 노드가 유리합니다([B-트리와 B+트리](/courses/cs-ds/02-trees/04-b-trees)). 메모리의 큰 정렬 배열에서도 이진 탐색은 접근 위치가 멀리 뛰어 캐시 미스가 많습니다.
- **정렬이 한 번이면 이진 탐색, 자주 바뀌면 다른 구조.** 삽입·삭제가 잦은 데이터에서 매번 정렬 배열을 유지하면 삽입이 O(n)입니다. 이때는 균형 트리나 정렬된 컨테이너 라이브러리를 씁니다.

## 정리

- 이진 탐색의 본질은 단조 술어(거짓…참)에서 **처음 참이 되는 경계** 를 찾는 것입니다.
- 반열린 구간 `[lo, hi)`와 "lo 왼쪽은 거짓, hi부터는 참"이라는 불변식으로 짜면 off-by-one과 무한 루프를 피할 수 있습니다.
- 매개변수 탐색은 "최소 몇이면 가능한가"를 판정 문제로 바꿔 답의 범위에서 이진 탐색합니다. 판정의 단조성이 유일한 조건입니다.
- 중간값 오버플로, 구간이 줄지 않는 갱신, 비단조 술어, 실수 탐색의 종료 조건이 대표적인 버그입니다.
- 상한을 모르면 지수 탐색으로 O(log k)에 경계를 찾습니다.

## 다음 강의 예고

이진 탐색은 문제를 절반으로 줄여 한쪽만 푸는 기법이었습니다. 다음 강의에서는 문제를 여러 조각으로 나눠 **모두** 풀고 합치는 **분할 정복** 을 다룹니다. 재귀의 비용을 점화식으로 세우고 마스터 정리로 한 번에 푸는 법, 곱셈 횟수를 줄여 큰 수 곱셈을 빠르게 하는 카라츠바 알고리즘, 그리고 가장 가까운 점 쌍을 O(n log n)에 찾는 고전 기법을 봅니다.

## 더 읽을거리

- [Joshua Bloch, "Extra, Extra - Read All About It: Nearly All Binary Searches and Mergesorts are Broken" (Google Research Blog, 2006)](https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/)
- [Python 문서: bisect — 배열 이진 분할 알고리즘](https://docs.python.org/3/library/bisect.html)
