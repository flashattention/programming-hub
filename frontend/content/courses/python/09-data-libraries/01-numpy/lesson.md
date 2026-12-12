---
title: "NumPy: ndarray·브로드캐스팅·뷰와 dtype"
summary: "ndarray의 shape·dtype·strides, 벡터화와 브로드캐스팅 규칙, 기본 슬라이싱이 만드는 뷰와 팬시 인덱싱이 만드는 복사의 차이, 정수 오버플로와 dtype 승격, 축(axis)을 기준으로 한 집계와 마스킹을 배웁니다. 주문·매출 데이터로 실제 계산을 구성합니다."
duration: 60
level: 중급
tags: [python, numpy, ndarray, broadcasting, vectorization, dtype, views, axis]
requiresKey: false
objectives:
  - ndarray의 shape·dtype·strides를 확인하고 배열을 원하는 형태로 만들 수 있다
  - 브로드캐스팅 규칙을 적용해 반복문 없는 배열 연산을 작성할 수 있다
  - 기본 슬라이싱(뷰)과 팬시 인덱싱(복사)의 차이를 설명하고 안전하게 다룰 수 있다
  - dtype과 축(axis)을 의식해 집계·마스킹·형변환을 수행할 수 있다
  - NumPy 연산에서 흔한 메모리·정밀도 함정을 피할 수 있다
---

## 왜 필요한가요?

파이썬 리스트로 수백만 건의 매출을 합산하면 반복문마다 인터프리터 오버헤드가 붙습니다. NumPy의 `ndarray`는 같은 타입의 값을 연속된 메모리에 저장하고, 연산을 C 루프로 실행합니다. 그래서 `sum`·`mean`·곱셈 같은 작업이 파이썬 루프보다 훨씬 빠릅니다.

NumPy는 pandas·Polars·scikit-learn·PyTorch 같은 라이브러리의 공통 기반입니다. 이 라이브러리들이 주고받는 배열의 규칙을 이해하지 못하면 "값은 맞는데 모양이 이상하다", "복사한 줄 알았는데 원본이 바뀌었다", "int8에서 값이 음수로 뒤집혔다" 같은 문제를 만납니다.

이 강의는 API 목록이 아니라 **배열을 바라보는 관점**을 다룹니다. 모양(shape), 타입(dtype), 메모리 배치(strides), 그리고 연산이 어느 축을 따라가는지를 이해하면 NumPy 코드를 읽고 디버깅할 수 있습니다.

## 핵심 개념 1: ndarray의 구조

`ndarray`는 다음 속성으로 요약됩니다.

| 속성 | 의미 | 예 |
|---|---|---|
| `shape` | 축별 길이 | `(3, 4)` |
| `ndim` | 축의 수 | `2` |
| `dtype` | 원소 타입 | `float64` |
| `itemsize` | 원소 하나의 바이트 | `8` |
| `nbytes` | 전체 바이트 | `shape 곱 × itemsize` |
| `strides` | 축을 따라 한 칸 이동할 때의 바이트 | `(32, 8)` |

```python
import numpy as np

orders = np.array([[1000, 2000, 1500], [1200, 1800, 900]], dtype=np.int32)
print(orders.shape)       # (2, 3)
print(orders.dtype)       # int32
print(orders.itemsize)    # 4
print(orders.nbytes)      # 24
print(orders.strides)     # (12, 4)
```

`strides`는 메모리에서 다음 원소로 가기 위해 몇 바이트를 건너뛰는지를 나타냅니다. 행을 따라가면 3개 원소 × 4바이트 = 12바이트, 열을 따라가면 4바이트입니다. 전치(`orders.T`)는 데이터를 복사하지 않고 shape와 strides만 바꿉니다.

배열을 만드는 방법은 용도에 따라 나뉩니다.

```python
print(np.arange(6))                 # [0 1 2 3 4 5]
print(np.linspace(0, 1, 5))         # [0. 0.25 0.5 0.75 1.]
print(np.zeros((2, 3), dtype=np.float32))
print(np.ones(4, dtype=np.int64))
print(np.full((2, 2), 7))
print(np.eye(3))
```

- `arange`는 간격 기반, `linspace`는 개수 기반입니다. 부동소수점 구간을 만들 때는 `linspace`가 경계를 정확히 보장합니다.
- `zeros`·`ones`·`full`은 초기값을 명시합니다. `empty`는 초기화하지 않으므로 값을 바로 채울 때만 씁니다.
- `reshape`는 원소 수가 같아야 합니다. `-1`은 한 축을 자동 계산합니다.
- `astype`은 새 배열을 만듭니다. 캐스팅 규칙을 확인하지 않으면 값이 잘리거나 반올림됩니다.

> [!TIP]
> 배열을 출력할 때 `shape`와 `dtype`을 함께 확인하는 습관이 디버깅 시간을 크게 줄입니다. `print(arr)`만 보면 모양이 맞는지 놓치기 쉽습니다.

## 핵심 개념 2: 벡터화와 브로드캐스팅

벡터화는 반복문을 배열 연산으로 바꾸는 것입니다.

```python
prices = np.array([1000, 2500, 1800])
quantities = np.array([3, 1, 2])
print(prices * quantities)          # [3000 2500 3600]
print(prices.sum())                 # 5300
```

브로드캐스팅은 모양이 다른 배열을 **규칙에 따라 확장**해 연산합니다. 두 배열의 shape를 뒤에서부터 비교합니다.

1. 차원 수가 다르면 앞쪽에 1을 붙입니다.
2. 각 축에서 길이가 같거나, 한쪽이 1이면 확장합니다.
3. 둘 다 1이 아니고 다르면 오류입니다.

```python
daily = np.array([[10, 20, 30], [15, 25, 35]])   # (2, 3) 일자×지역
weight = np.array([1.0, 0.5, 2.0])               # (3,) 지역 가중치
print(daily * weight)                            # (2, 3)으로 확장
```

```mermaid
flowchart LR
    A["(2, 3)"] --> C{"축 비교"}
    B["(3,) → (1, 3)"] --> C
    C --> D["(2, 3) 결과"]
    E["(2, 3)"] --> F{"축 비교"}
    G["(2,) → (1, 2)"] --> F
    F --> H["오류: 3 ≠ 2"]
```

`(3,)`는 앞에 1이 붙어 `(1, 3)`이 되고, 행 방향으로 2번 반복됩니다. 반면 `(2,)`는 `(1, 2)`가 되어 `(2, 3)`의 마지막 축 3과 맞지 않아 오류입니다. 열 단위로 곱하려면 `(2, 1)`로 명시합니다.

```python
col = np.array([[1.0], [2.0]])      # (2, 1)
print(daily * col)
```

브로드캐스팅은 메모리를 실제로 복제하지 않고 논리적으로 확장합니다. 하지만 결과 배열은 새로 만들어집니다. 큰 배열끼리 연산하면 결과 크기만큼 메모리가 필요합니다.

마스킹도 벡터화의 핵심입니다.

```python
amounts = np.array([1000, 2500, 800, 4000])
mask = amounts >= 2000
print(mask)                 # [False  True False  True]
print(amounts[mask])        # [2500 4000]
print(amounts[mask].mean())
```

`np.where(condition, x, y)`는 조건에 따라 값을 고르고, `np.select`는 여러 조건을 순서대로 적용합니다. `if` 문을 원소별로 반복하는 대신 배열 전체에 적용합니다.

> [!WARNING]
> 브로드캐스팅 오류는 "operands could not be broadcast together"로 나옵니다. 이때 shape를 출력해 보면 대부분 축 순서나 `keepdims` 누락이 원인입니다.

## 핵심 개념 3: 뷰와 복사

NumPy에서 가장 자주 발생하는 버그는 **뷰(view)와 복사(copy)**의 혼동입니다.

- 기본 슬라이싱(`arr[1:3]`, `arr[:, 0]`)은 **뷰**를 만듭니다. 데이터를 공유합니다.
- 팬시 인덱싱(`arr[[0, 2]]`), 불리언 마스킹(`arr[mask]`)은 **복사**를 만듭니다.
- `reshape`는 가능하면 뷰, 불가능하면 복사입니다.
- `astype`은 항상 복사합니다.
- `arr.copy()`는 명시적 복사입니다.

```python
base = np.arange(6).reshape(2, 3)
view = base[:, 1:]
view[0, 0] = 99
print(base)          # 원본도 바뀜

fancy = base[[0, 1]]
fancy[0, 0] = -1
print(base)          # 원본 유지
```

`np.shares_memory(base, view)`로 공유 여부를 확인할 수 있습니다. `view.base`가 원본을 가리키는지도 단서입니다.

```python
print(np.shares_memory(base, view))    # True
print(np.shares_memory(base, fancy))   # False
```

뷰는 메모리를 아끼고 빠르지만, 의도치 않은 변경이 원본에 전파됩니다. 함수에 배열을 넘길 때 다음을 구분합니다.

- 읽기만 한다면 뷰여도 괜찮습니다.
- 원본을 보존해야 한다면 `copy()`를 명시합니다.
- 반환값이 뷰인지 문서화합니다.

```python
def discount(amounts: np.ndarray, rate: float) -> np.ndarray:
    result = amounts.astype(np.float64, copy=True)
    result *= (1 - rate)
    return result
```

`astype(copy=True)`는 원본과 타입이 같아도 복사합니다. `amounts * (1 - rate)`처럼 새 배열을 만드는 연산도 원본을 바꾸지 않습니다. 반면 `amounts *= 0.9`는 원본을 제자리에서 수정합니다.

> [!CAUTION]
> `arr += 1`과 `arr = arr + 1`은 다릅니다. 전자는 뷰를 통해 원본까지 바꿀 수 있고, 후자는 새 배열을 바인딩합니다. 공유 중인 배열에서는 제자리 연산을 특히 주의합니다.

## 핵심 개념 4: dtype과 메모리

NumPy는 원소 타입을 명시합니다. 정수는 `int8`·`int16`·`int32`·`int64`, 부동소수점은 `float16`·`float32`·`float64`, 불리언은 `bool`, 문자열은 고정 길이 `U` 타입 등이 있습니다.

```python
small = np.array([120, 127], dtype=np.int8)
print(small + 1)          # 127 + 1은 -128로 넘침
print((small + 1).dtype)  # int8
```

정수 오버플로는 예외를 내지 않고 조용히 순환합니다. 금액·수량처럼 범위가 중요한 값은 `int64`를 기본으로 쓰고, 메모리를 줄여야 할 때만 작은 타입을 검토합니다.

부동소수점도 정밀도가 다릅니다.

```python
a = np.float32(0.1)
b = np.float64(0.1)
print(a == b)             # False
print(np.array([1, 2], dtype=np.float32) / 3)
```

`float32`는 메모리와 속도에서 유리하지만 정밀도가 낮습니다. 누적 합·금융 계산처럼 오차가 중요한 곳은 `float64`를 씁니다. `np.isclose`·`np.allclose`로 허용 오차를 두고 비교합니다.

dtype 승격 규칙도 알아야 합니다.

```python
print((np.int32(1) + np.float32(2)).dtype)   # float64 (환경에 따라 float32)
print(np.result_type(np.int8, np.float32))
```

정수와 부동소수점을 섞으면 부동소수점으로 승격되고, 작은 정수끼리 연산하면 더 큰 정수로 승격될 수 있습니다. `np.result_type`으로 결과 타입을 미리 확인할 수 있습니다.

`object` dtype은 파이썬 객체를 담습니다. 유연하지만 벡터화 이점이 거의 없고 메모리도 많이 씁니다. 문자열·날짜·결측치가 섞인 데이터는 pandas 같은 도구가 더 적합합니다.

> [!NOTE]
> NumPy 2.x에서는 일부 오래된 별칭(`np.float_` 등)이 제거되었습니다. 코드를 마이그레이션할 때는 `np.float64`처럼 명시적인 이름을 사용합니다.

## 핵심 개념 5: 축(axis)과 집계

`axis`는 "어느 축을 따라 연산할 것인가"입니다. 결과에서 그 축이 사라집니다.

```python
sales = np.array([
    [100, 200, 300],   # 월
    [150, 250, 350],   # 화
])
print(sales.sum(axis=0))        # [250 450 650]  요일을 합쳐 지역별
print(sales.sum(axis=1))        # [600 750]      지역을 합쳐 요일별
print(sales.mean(axis=0, keepdims=True).shape)  # (1, 3)
```

- `axis=0`은 행 방향으로 내려가며 합칩니다. 결과는 열별 값입니다.
- `axis=1`은 각 행 안에서 합칩니다. 결과는 행별 값입니다.
- `keepdims=True`는 결과의 차원을 유지해 브로드캐스팅에 쓰기 쉽게 합니다.

정규화는 축과 `keepdims`를 함께 쓰는 대표 예입니다.

```python
mean = sales.mean(axis=0, keepdims=True)
std = sales.std(axis=0, keepdims=True)
z = (sales - mean) / np.where(std == 0, 1, std)
print(z.mean(axis=0))
```

`argmax`·`argsort`도 축을 받습니다. `np.nanmean`처럼 결측치를 무시하는 함수도 있지만, `NaN`은 전파되므로 데이터에 `NaN`이 있는지 먼저 확인합니다.

```python
scores = np.array([0.8, 0.95, 0.7, 0.9])
print(np.argsort(-scores, kind="stable")[:2])   # 상위 2개 인덱스
```

## 핵심 개념 6: 선형대수와 성능 습관

행렬 곱은 `@` 또는 `np.matmul`을 씁니다. `*`는 원소별 곱입니다.

```python
a = np.array([[1, 2], [3, 4]])
b = np.array([[5, 6], [7, 8]])
print(a * b)     # 원소별
print(a @ b)     # 행렬 곱
print(np.linalg.inv(a))
```

- `np.linalg.solve(A, b)`는 역행렬을 직접 곱하는 것보다 수치적으로 안정적입니다.
- 조건수가 큰 행렬은 해가 불안정할 수 있습니다. `np.linalg.cond`로 확인합니다.
- 고유값·특이값 분해는 `np.linalg.eig`·`np.linalg.svd`를 씁니다.

난수는 `np.random.default_rng(seed)`를 씁니다.

```python
rng = np.random.default_rng(42)
print(rng.normal(size=3))
print(rng.integers(0, 10, size=5))
```

전역 `np.random.seed`보다 Generator 객체를 쓰는 편이 재현성과 격리에 좋습니다. 테스트에서는 시드를 고정합니다.

성능 습관은 다음과 같습니다.

- 파이썬 루프 대신 배열 연산을 씁니다.
- 가능하면 임시 배열을 줄입니다(`out=` 인자 활용).
- 큰 배열은 dtype을 낮춰 메모리를 줄입니다.
- 연속 메모리(C order) 접근이 빠릅니다. 전치 후 반복하면 캐시 효율이 떨어집니다.
- `np.vectorize`는 편의 함수일 뿐 속도를 보장하지 않습니다.
- 작은 배열에서는 NumPy 오버헤드가 파이썬보다 클 수 있습니다.

```mermaid
flowchart TB
    A["계산 요구"] --> B{"배열 크기"}
    B -->|"작음"| C["리스트·스칼라 연산도 고려"]
    B -->|"큼"| D{"반복문인가?"}
    D -->|"예"| E["벡터화·브로드캐스팅"]
    D -->|"아니오"| F{"메모리 병목인가?"}
    F -->|"예"| G["dtype 축소·청크 처리"]
    F -->|"아니오"| H["BLAS·캐시 레이아웃 확인"]
```

## 실무에서는

**경계에서 dtype을 명확히 합니다.** CSV·JSON에서 읽은 값은 문자열일 수 있습니다. `np.asarray(values, dtype=np.float64)`처럼 의도를 적고, 변환 실패를 검증합니다.

**금액은 정수 최소 단위로 저장합니다.** 원 단위 정수 또는 `Decimal`을 쓰고, 부동소수점 합산 오차를 피합니다. 통계·ML에서는 `float64`가 기본입니다.

**복사 여부를 문서화합니다.** 함수가 입력을 수정하는지, 뷰를 반환하는지 명시합니다. 테스트에서 입력 배열이 변하지 않았는지 확인합니다.

**NaN을 먼저 셉니다.** `np.isnan(...).sum()`으로 결측치를 확인하고, 처리 정책(제거·대체·무시)을 정합니다. `nanmean`은 모든 값이 NaN인 열에서 경고와 NaN을 냅니다.

**축을 이름으로 검증합니다.** shape를 로그에 남기고, `axis` 결과의 shape가 기대와 맞는지 assert합니다. 브로드캐스팅 사고는 대부분 축 혼동입니다.

**pandas와의 경계를 의식합니다.** pandas DataFrame에서 `.to_numpy()`로 꺼낸 배열이 뷰인지 복사인지 버전에 따라 다를 수 있습니다. 수정이 필요하면 `.copy()`를 명시합니다.

흔한 실수는 다음과 같습니다.

- `int8`·`int32`에서 오버플로를 방치합니다.
- 슬라이스가 복사라고 생각하고 원본을 수정합니다.
- `axis=0`과 `axis=1`을 반대로 씁니다.
- `float32` 누적 합에서 정밀도 손실을 겪습니다.
- `np.vectorize`를 성능 도구로 오해합니다.
- 빈 배열·0으로 나누기·all-NaN 열을 처리하지 않습니다.

## 정리

- ndarray는 shape·dtype·strides로 메모리 배치를 설명합니다.
- 브로드캐스팅은 뒤쪽 축부터 모양을 맞추며, 1인 축을 확장합니다.
- 기본 슬라이싱은 뷰, 팬시·불리언 인덱싱은 복사입니다. 제자리 연산은 원본에 영향을 줍니다.
- dtype은 범위·정밀도·메모리를 결정합니다. 정수 오버플로와 float32 오차를 주의합니다.
- axis는 결과에서 사라지는 축이며, keepdims로 브로드캐스팅에 맞는 모양을 유지합니다.

▶ 오른쪽 IDE의 `examples/01_ndarray.py`를 실행해 보세요. `examples/02_broadcasting.py`는 일자×지역 매출 계산을, `examples/03_views_copies.py`는 뷰·복사와 dtype 오버플로를 보여 줍니다.

## 다음 강의 예고

다음 강의 [pandas](/courses/python/09-data-libraries/02-pandas)에서는 DataFrame과 인덱스, groupby·merge, 시계열 리샘플링, 그리고 pandas에서 자주 발생하는 성능 함정을 다룹니다.

## 더 읽을거리

- [NumPy — Absolute Beginners Guide](https://numpy.org/doc/stable/user/absolute_beginners.html)
- [NumPy — Broadcasting](https://numpy.org/doc/stable/user/basics.broadcasting.html)
- [NumPy — Copies and views](https://numpy.org/doc/stable/user/basics.copies.html)
- [NumPy — Data types](https://numpy.org/doc/stable/user/basics.types.html)
- [NumPy — Linear algebra](https://numpy.org/doc/stable/reference/routines.linalg.html)
