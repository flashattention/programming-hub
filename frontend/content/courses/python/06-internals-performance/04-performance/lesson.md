---
title: "성능 최적화: 측정하고, 자료구조를 고르고, 벡터화하기"
summary: "추측 대신 측정하는 절차, 알고리즘 복잡도와 상수 비용의 구분, list·set·dict·deque·heapq 선택, 내장 함수와 컴프리헨션의 C 속도, numpy 벡터화, lru_cache의 효율과 함정, 문자열 join과 지역 변수 최적화를 배웁니다."
duration: 60
level: 중급
tags: [python, performance, optimization, timeit, data-structures, numpy, lru-cache, vectorization]
requiresKey: false
objectives:
  - 측정 → 병목 선택 → 변경 → 재측정 절차로 최적화할 수 있다
  - 알고리즘 복잡도와 상수 비용을 구분해 판단할 수 있다
  - 문제에 맞는 자료구조(list·set·dict·deque·heapq)를 고를 수 있다
  - 내장 함수·컴프리헨션·numpy 벡터화로 루프 비용을 줄일 수 있다
  - lru_cache·문자열 join의 이득과 함정을 설명할 수 있다
---

## 왜 필요한가요?

"이 코드가 느린 것 같다"는 직감은 자주 틀립니다. 병목은 예상과 다른 곳에 있고, 최적화한 코드가 오히려 느려지기도 합니다. 성능 작업의 첫 단계는 **측정**입니다. 사용자 관점의 지표를 정하고, 프로파일러로 hot path를 찾고, 한 번에 하나씩 바꾸며 다시 측정합니다.

파이썬 최적화의 대부분은 미세한 트릭이 아니라 **알고리즘·자료구조 선택**에서 나옵니다. 리스트에서 `in`을 반복하면 O(n), 집합은 O(1)입니다. 문자열을 `+=`로 이어 붙이면 반복 복사가 일어나고, `join`은 한 번에 만듭니다. 내장 함수와 numpy는 C 루프로 실행되어 파이썬 루프보다 훨씬 빠릅니다.

이 강의는 **효과가 큰 순서**로 최적화하는 법을 다룹니다. 복잡도 → 자료구조 → 내장 함수·벡터화 → 캐시 → 미세 조정.

## 핵심 개념 1: 측정 절차

1. **지표를 정합니다.** 지연(p50/p95), 처리량, 메모리, 시작 시간 중 무엇인가.
2. **재현 가능한 벤치마크를 만듭니다.** 실제 데이터 크기·분포를 사용합니다.
3. **프로파일링합니다.** cProfile·py-spy·tracemalloc.
4. **가장 큰 병목 하나를 고칩니다.**
5. **다시 측정합니다.** 개선 폭과 부작용을 확인합니다.
6. **회귀 테스트를 추가합니다.** 성능 예산을 문서화합니다.

```python
import timeit

setup = "data = list(range(10_000))"
list_time = timeit.timeit("9999 in data", setup=setup, number=10_000)
set_time = timeit.timeit("9999 in set(data)", setup=setup, number=1)
print(f"list: {list_time:.6f}s")
print(f"set build+lookup: {set_time:.6f}s")
```

- `timeit`은 작은 조각의 상대 성능을 잽니다.
- 충분히 반복하고 워밍업합니다.
- 실제 워크로드와 다른 마이크로벤치마크는 일반화하지 않습니다.
- 타이밍 assert를 테스트에 넣지 않습니다. 환경에 따라 흔들립니다.

> [!WARNING]
> 최적화 전후를 같은 조건에서 측정하지 않으면 착각합니다. 캐시·백그라운드 프로세스·CPU 주파수·데이터 크기를 통제합니다.

## 핵심 개념 2: 복잡도와 상수

- O(n²) 알고리즘을 상수 최적화로 구제하기는 어렵습니다.
- n이 작으면 O(n²)이 O(n log n)보다 빠를 수 있습니다.
- 파이썬 루프의 상수 비용은 큽니다. 같은 O(n)이라도 내장 함수가 수십 배 빠를 수 있습니다.
- 메모리를 더 쓰면 시간을 줄이는 거래가 많습니다(캐시·인덱스·집합).

```python
# O(n²) 중복 확인
def has_duplicate_slow(items: list[int]) -> bool:
    for i, value in enumerate(items):
        if value in items[i + 1:]:
            return True
    return False

# O(n) 집합
def has_duplicate_fast(items: list[int]) -> bool:
    seen = set()
    for value in items:
        if value in seen:
            return True
        seen.add(value)
    return False
```

알고리즘을 바꾸는 것이 가장 큰 개선입니다. 그다음 자료구조, 그다음 내장 함수, 마지막이 미세 조정입니다.

## 핵심 개념 3: 자료구조 선택

| 연산 | list | set | dict | deque | heap |
|---|---|---|---|---|---|
| 인덱스 접근 | O(1) | - | - | O(n) | - |
| 값 포함 | O(n) | O(1) | O(1) | O(n) | - |
| 양끝 삽입/삭제 | O(n)/O(1) | - | - | O(1) | - |
| 최솟값 | O(n) | - | - | - | O(1) |
| 정렬 유지 | - | - | - | - | 부분 |

- 멤버십 검사가 많으면 `set`·`dict`를 씁니다.
- 양끝 큐는 `collections.deque`를 씁니다. `list.pop(0)`은 O(n)입니다.
- 우선순위 큐는 `heapq`를 씁니다.
- 정렬된 리스트 검색은 `bisect`를 씁니다.
- 카운팅은 `collections.Counter`를 씁니다.
- 순서 보장이 필요한 딕셔너리는 기본 dict(3.7+ 삽입 순서 보존)를 씁니다.

```python
from collections import Counter, deque
import heapq

print(Counter("banana").most_common(2))
dq = deque([1, 2, 3])
dq.appendleft(0)
print(dq)

nums = [5, 1, 9, 3]
print(heapq.nlargest(2, nums))
```

## 핵심 개념 4: 내장 함수와 컴프리헨션

파이썬 루프는 인터프리터 오버헤드가 있습니다. 내장 함수는 C로 구현되어 빠릅니다.

```python
numbers = list(range(1_000_000))

total_loop = 0
for n in numbers:
    total_loop += n

total_builtin = sum(numbers)
print(total_loop == total_builtin)

squares_loop = []
for n in numbers[:1000]:
    squares_loop.append(n * n)

squares_comp = [n * n for n in numbers[:1000]]
print(squares_loop == squares_comp)
```

- `sum`·`min`·`max`·`any`·`all`·`sorted`·`map`·`filter`는 C 루프를 씁니다.
- 리스트 컴프리헨션은 `for`+`append`보다 빠르고 간결합니다.
- 제너레이터는 메모리를 아끼지만 한 번만 순회합니다.
- `map`/`filter`에 람다를 쓰면 호출 오버헤드가 생깁니다. 컴프리헨션이 더 빠를 때가 많습니다.
- `str.join`은 문자열 리스트를 한 번에 합칩니다.

### 문자열

```python
parts = [str(i) for i in range(10_000)]
joined = "".join(parts)

result = ""
for part in parts:
    result += part   # 반복 복사로 느려질 수 있음
```

CPython은 일부 `+=`를 최적화하지만, 보장되지 않습니다. `join`이 명확하고 빠릅니다.

## 핵심 개념 5: numpy 벡터화

수치 배열 연산은 numpy가 C 루프로 처리합니다.

```python
import numpy as np

arr = np.arange(1_000_000)
total_np = int(arr.sum())
squares_np = arr[:1000] ** 2
print(total_np, squares_np[:3])
```

- 파이썬 루프 대신 배열 연산을 씁니다.
- 벡터화는 임시 배열 메모리를 쓸 수 있습니다.
- 작은 배열은 numpy 오버헤드가 더 클 수 있습니다.
- `dtype`을 지정해 메모리·속도를 조절합니다.
- pandas·polars도 내부 벡터화를 제공합니다.

## 핵심 개념 6: 캐시

```python
from functools import lru_cache

@lru_cache(maxsize=128)
def fib(n: int) -> int:
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)

print(fib(50))
print(fib.cache_info())
```

- 같은 입력의 반복 계산을 캐시합니다.
- `maxsize`를 지정해 메모리를 제한합니다.
- 인자는 해시 가능해야 합니다.
- 부작용이 있거나 결과가 입력 외 상태에 의존하면 캐시하면 안 됩니다.
- `cache_clear()`로 무효화합니다.
- 무제한 캐시(`maxsize=None`)는 누수 위험이 있습니다.
- TTL·용량 기반 캐시는 `cachetools`·Redis 등을 검토합니다.

> [!TIP]
> 캐시는 "느린 함수"에만 붙이지 말고, **호출 빈도와 입력 재사용률**을 확인합니다. 입력이 매번 다르면 캐시는 메모리만 씁니다.

## 핵심 개념 7: 미세 최적화

- 뜨거운 루프에서 전역·속성 조회를 지역 변수로 옮깁니다.
- `for i in range(len(x))` 대신 직접 순회·`enumerate`·`zip`을 씁니다.
- 불필요한 중간 리스트를 만들지 않습니다.
- 조건을 루프 밖으로 이동합니다.
- 문자열 포매팅은 f-string을 씁니다.
- I/O는 배치로 묶습니다.
- `__slots__`로 메모리를 줄입니다.

```python
def process(items: list[int]) -> int:
    total = 0
    append = total  # 지역 변수 별칭 예시(실제로는 리스트 메서드)
    for item in items:
        total += item
    return total
```

미세 최적화는 마지막 단계입니다. 가독성을 해치면서 1~2% 개선하는 것은 대개 가치가 없습니다.

## 핵심 개념 8: 병목 유형별 접근

```mermaid
flowchart TB
    A["느리다"] --> B{"CPU인가 I/O인가?"}
    B -->|"CPU"| C{"알고리즘이 문제인가?"}
    C -->|"예"| D["복잡도·자료구조 변경"]
    C -->|"아니오"| E["내장 함수·벡터화·캐시"]
    B -->|"I/O"| F{"대기인가 전송량인가?"}
    F -->|"대기"| G["동시성·배치·연결 재사용"]
    F -->|"전송량"| H["압축·필터·페이지네이션"]
    D --> I["재측정"]
    E --> I
    G --> I
    H --> I
```

병목이 CPU인지 I/O인지 먼저 가릅니다. CPU라면 알고리즘·자료구조·벡터화, I/O라면 동시성·배치·전송량을 봅니다. 둘을 동시에 바꾸면 무엇이 효과였는지 알 수 없습니다.

### 메모리 최적화

- 큰 리스트 대신 제너레이터·이터레이터를 씁니다.
- `__slots__`·dataclass(slots=True)로 객체 오버헤드를 줄입니다.
- `array`·numpy `dtype`으로 원소 크기를 줄입니다.
- 문자열을 조각내어 보관하기보다 필요할 때 만듭니다.
- 캐시 크기를 제한합니다.
- `tracemalloc`으로 증가 추세를 확인합니다.

```python
import sys

numbers = list(range(1_000_000))
print("list bytes:", sys.getsizeof(numbers))
gen = (n for n in range(1_000_000))
print("gen bytes:", sys.getsizeof(gen))
```

### I/O 최적화

- 작은 요청을 여러 번 보내기보다 배치로 묶습니다.
- 연결을 재사용합니다(HTTP keep-alive, DB 커넥션 풀).
- 압축·필터·페이지네이션으로 전송량을 줄입니다.
- 파일은 버퍼링·청크 단위로 읽고 씁니다.
- 직렬화 형식을 봅니다(JSON보다 바이너리·Parquet이 빠를 수 있음).
- 동시성은 상대 시스템의 한도 안에서 제한합니다.

### 벤치마크 설계

- 실제 데이터 크기·분포를 사용합니다.
- 워밍업 후 측정합니다(적응형 인터프리터·JIT·캐시).
- 여러 번 반복해 중앙값·최솟값을 봅니다.
- 시스템 부하·CPU 주파수·백그라운드 작업을 통제합니다.
- 측정 코드 자체의 오버헤드를 고려합니다.
- 결과를 기록해 회귀를 추적합니다.

### 성능 회귀 방지

- 핵심 경로에 벤치마크를 두고 CI에서 추세를 봅니다.
- 절대 시간보다 이전 커밋 대비 비율을 봅니다.
- 임계치를 넘으면 알림을 보냅니다.
- 프로덕션에서는 p50·p95·p99 지연과 처리량을 모니터링합니다.
- 최적화 코드에는 이유·측정값·날짜를 주석으로 남깁니다.

### 병렬화 판단

- CPU 병렬은 프로세스·네이티브·free-threading을 검토합니다.
- I/O 병렬은 스레드·asyncio를 검토합니다.
- 직렬화·복사·동기화 비용이 이득보다 클 수 있습니다.
- 작은 작업을 잘게 나누면 오버헤드가 지배합니다.
- 공유 상태가 많으면 병렬화보다 구조 개선이 먼저입니다.

### 정렬과 키 함수

```python
rows = [{"id": "HB-2", "amount": 2500}, {"id": "HB-1", "amount": 1000}]
by_amount = sorted(rows, key=lambda r: r["amount"])
by_id = sorted(rows, key=lambda r: r["id"])
print(by_amount)
print(by_id)
```

- `sorted`는 C로 구현된 안정 정렬입니다.
- 키 함수 호출 비용이 있으므로, 복잡한 키는 미리 계산하거나 `operator.itemgetter`를 씁니다.
- 여러 기준은 튜플 키로 표현합니다.
- 정렬이 반복되면 정렬된 상태를 유지하는 자료구조를 검토합니다.

### 함수 호출과 람다

- 아주 작은 람다는 호출 오버헤드가 있습니다.
- `map`·`filter`에 람다를 넘기기보다 컴프리헨션이 빠를 때가 많습니다.
- `operator` 모듈의 `itemgetter`·`attrgetter`는 C 구현이라 빠릅니다.
- 메서드를 루프 밖에서 지역 변수로 바인딩하면 속성 조회를 줄일 수 있습니다.

```python
from operator import itemgetter

rows = [("HB-1", 1000), ("HB-2", 500)]
print(sorted(rows, key=itemgetter(1)))
```

### 프로파일러 선택

| 도구 | 용도 | 오버헤드 |
|---|---|---|
| timeit | 작은 코드 조각 | 낮음 |
| cProfile | 함수별 호출·시간 | 중간~높음 |
| py-spy | 실행 중 샘플링 | 낮음 |
| tracemalloc | 메모리 할당 | 중간 |
| perf | 네이티브·CPU | 낮음 |

개발 중에는 cProfile·timeit, 운영에서는 샘플링·APM을 씁니다.

### 캐시 계층

- 프로세스 내부: `lru_cache`·딕셔너리.
- 프로세스 간: Redis·Memcached.
- CDN·HTTP 캐시: `Cache-Control`·ETag.
- DB 쿼리 캐시·구체화 뷰.

캐시는 **무효화**가 어렵습니다. TTL·버전 키·이벤트 기반 무효화를 설계합니다. 캐시 미스 시 원본 부하가 몰리지 않도록 스탬피드 방지를 고려합니다.

### 측정 결과 해석

- `tottime`이 큰 함수는 자체 연산이 많습니다.
- `cumtime`이 큰 함수는 하위 호출을 포함해 전체 시간이 큽니다.
- 호출 횟수가 많은 작은 함수는 인라인·배치를 검토합니다.
- I/O 대기는 프로파일러에 따라 다르게 보입니다. wall time과 CPU time을 구분합니다.
- 메모리 증가는 시간 프로파일러에 보이지 않습니다. tracemalloc을 함께 봅니다.

## 실무에서는

**지표와 예산을 정합니다.** "p95 200ms 이하"처럼 목표를 정하고, 초과하면 프로파일링합니다.

**알고리즘을 먼저.** 자료구조·복잡도를 바꾸는 것이 마이크로 최적화보다 훨씬 큽니다.

**내장 함수·벡터화를 활용합니다.** 루프를 C로 옮기는 효과가 큽니다. numpy·pandas·polars의 연산을 우선 검토합니다.

**캐시는 측정 후.** 재사용률·메모리·무효화 정책을 확인합니다.

**가독성을 지킵니다.** 최적화 코드에는 이유와 측정 결과를 주석으로 남깁니다. 다음 사람이 되돌리지 않게 합니다.

**흔한 실수**를 정리합니다.

- 측정 없이 추측으로 최적화합니다.
- 작은 n에서 복잡도만 보고 과도하게 설계합니다.
- 리스트 멤버십 검사를 반복합니다.
- 문자열을 루프에서 `+=`합니다.
- 무제한 캐시로 메모리를 누수합니다.
- 타이밍 테스트를 CI에 넣어 불안정하게 만듭니다.
- 가독성을 크게 해치고 미미한 이득을 얻습니다.

## 정리

- 최적화는 측정 → 병목 → 변경 → 재측정 순서로 진행합니다.
- 알고리즘·자료구조 선택이 가장 큰 개선을 만듭니다.
- 내장 함수·컴프리헨션·numpy 벡터화로 파이썬 루프 비용을 줄입니다.
- `lru_cache`는 재사용률이 높을 때 효과적이며, 무효화·메모리를 관리합니다.
- 문자열은 `join`, 큐는 `deque`, 우선순위는 `heapq`, 검색은 `set`/`dict`/`bisect`를 씁니다.

## 다음 강의 예고

다음 강의 [네이티브 확장](/courses/python/06-internals-performance/05-native-extensions)에서는 C API·ctypes·Cython·Rust(PyO3)로 파이썬 밖으로 내려가는 기준과 방법을 다룹니다.

## 더 읽을거리

- [Python — timeit](https://docs.python.org/3/library/timeit.html)
- [Python — functools.lru_cache](https://docs.python.org/3/library/functools.html#functools.lru_cache)
- [Python — collections](https://docs.python.org/3/library/collections.html)
- [numpy — Vectorization](https://numpy.org/doc/stable/user/basics.broadcasting.html)
- [Python — Performance Tips](https://wiki.python.org/moin/PythonSpeed/PerformanceTips)
