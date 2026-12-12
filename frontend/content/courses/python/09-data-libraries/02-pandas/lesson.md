---
title: "pandas: DataFrame·groupby·merge·시계열"
summary: "Series와 DataFrame의 라벨 인덱스, loc·iloc와 불리언 선택, Copy-on-Write 시대의 할당 규칙, groupby의 split-apply-combine, merge의 조인 방식과 행 폭발 검증, 시계열 리샘플링과 롤링, pandas에서 성능을 망치는 흔한 패턴을 배웁니다."
duration: 65
level: 중급
tags: [python, pandas, dataframe, groupby, merge, timeseries, copy-on-write, performance]
requiresKey: false
objectives:
  - DataFrame과 Series의 인덱스·dtype을 확인하고 원하는 모양으로 만들 수 있다
  - loc·iloc·불리언 마스킹으로 안전하게 선택하고 할당할 수 있다
  - groupby와 named aggregation으로 그룹별 지표를 계산할 수 있다
  - merge의 조인 방식과 행 수 변화를 검증하며 표를 결합할 수 있다
  - 시계열 리샘플링·롤링을 수행하고 흔한 성능 함정을 피할 수 있다
---

## 왜 필요한가요?

엑셀과 SQL 사이 어딘가에는 **표 형태의 데이터**가 있습니다. 주문, 고객, 재고, 로그처럼 행과 열로 표현되는 데이터를 다루는 일은 백엔드 개발에서도 끊이지 않습니다. pandas는 이런 데이터를 메모리에서 빠르게 탐색·집계·결합하도록 돕는 표준 도구입니다.

pandas의 힘은 라벨 인덱스와 벡터화 연산에 있습니다. 하지만 잘못 쓰면 조용히 느려지고, 원본을 의도치 않게 바꾸고, merge 한 번에 행이 수십 배로 늘어납니다. "결과가 맞아 보인다"와 "결과가 검증되었다"는 다릅니다.

이 강의는 pandas를 **데이터 계약** 관점에서 다룹니다. 어떤 dtype인지, 인덱스가 무엇을 의미하는지, 조인 후 행 수가 어떻게 변했는지 확인하는 습관을 만듭니다. 마지막에는 성능 함정을 피하는 판단 기준을 정리합니다.

## 핵심 개념 1: Series·DataFrame·인덱스

`Series`는 라벨이 붙은 1차원 배열이고, `DataFrame`은 같은 인덱스를 공유하는 Series의 모음입니다.

```python
import pandas as pd

orders = pd.DataFrame(
    {
        "order_id": ["HB-1", "HB-2", "HB-3"],
        "region": ["서울", "부산", "서울"],
        "qty": [2, 1, 3],
        "unit_price": [1000, 2500, 800],
        "ordered_at": pd.to_datetime(["2026-12-01", "2026-12-01", "2026-12-02"]),
    }
)
print(orders.dtypes)
print(orders.shape)
print(orders.index)
```

pandas 3.x에서는 문자열 열의 기본 dtype이 `str`입니다. 이전 버전의 `object` 문자열과 달리 결측치 처리와 메모리 동작이 개선되었습니다. `dtypes`를 확인하면 숫자·날짜·문자열·범주형이 어떤 타입으로 해석되었는지 알 수 있습니다.

| 속성/메서드 | 용도 |
|---|---|
| `dtypes` | 열별 타입 |
| `info()` | 타입·결측치·메모리 요약 |
| `describe()` | 수치 통계 |
| `head()`/`tail()` | 앞뒤 행 |
| `shape` | 행·열 수 |
| `columns` | 열 이름 |
| `set_index()` | 인덱스 변경 |

인덱스는 행을 식별하는 라벨입니다. 기본 `RangeIndex`도 인덱스이며, `set_index("order_id")`로 업무 키를 인덱스로 쓸 수 있습니다. 다만 인덱스는 merge·groupby 결과에서 예상과 다른 모양을 만들 수 있으므로, 분석 중간에는 `reset_index()`로 명시적으로 되돌리는 편이 안전할 때가 많습니다.

```python
print(orders.info())
print(orders[["region", "qty"]].describe())
```

> [!TIP]
> `df.info()`는 메모리 사용량과 결측치 수를 한 번에 보여 줍니다. 새 데이터를 받으면 가장 먼저 실행하는 습관이 좋습니다.

## 핵심 개념 2: 선택과 할당

pandas 선택은 두 축으로 나뉩니다.

- `.loc[행 라벨, 열 라벨]`: 라벨 기반, 끝 범위 포함.
- `.iloc[행 위치, 열 위치]`: 정수 위치 기반, 끝 범위 제외.
- 불리언 Series/배열: 조건에 맞는 행 선택.

```python
print(orders.loc[0, "region"])
print(orders.loc[orders["qty"] >= 2, ["order_id", "qty"]])
print(orders.iloc[0:2, 0:2])
print(orders.query("region == '서울' and qty > 1"))
```

할당은 `.loc`로 한 번에 합니다.

```python
orders.loc[orders["qty"] >= 3, "flag"] = "bulk"
```

`orders[orders["qty"] >= 3]["flag"] = "bulk"`처럼 연쇄 인덱싱을 쓰면 원본에 반영되지 않거나 경고가 납니다. pandas 3.x에서는 Copy-on-Write가 기본이라 중간 객체를 수정해도 원본이 바뀌지 않습니다. 이 동작은 안전하지만, "왜 값이 안 들어갔지"라는 혼동을 낳습니다. **할당은 항상 원본에 직접** 합니다.

```python
subset = orders[orders["region"] == "서울"].copy()
subset["qty"] = subset["qty"] * 10
print(orders["qty"].tolist())   # 원본 유지
```

`copy()`를 명시하면 의도가 분명해집니다. Copy-on-Write 덕분에 불필요한 복사를 줄일 수 있지만, 원본 보존이 필요한 경계에서는 복사를 명시하는 편이 좋습니다.

> [!WARNING]
> `inplace=True`는 코드를 짧게 보이게 하지만, 메서드 체이닝과 테스트를 어렵게 하고 향후 버전에서 동작이 달라질 수 있습니다. `df = df.drop(...)`처럼 반환값을 받는 편이 예측 가능합니다.

## 핵심 개념 3: groupby와 집계

groupby는 **분할(split) → 적용(apply) → 결합(combine)**입니다.

```python
summary = (
    orders.assign(net=orders["qty"] * orders["unit_price"])
    .groupby("region", as_index=False)
    .agg(
        orders=("order_id", "count"),
        revenue=("net", "sum"),
        avg_qty=("qty", "mean"),
    )
    .sort_values("revenue", ascending=False)
)
print(summary)
```

named aggregation은 `(입력 열, 집계 함수)` 튜플로 결과 열 이름을 정합니다. `as_index=False`는 그룹 키를 일반 열로 유지해 후속 merge·정렬을 쉽게 합니다.

| 집계 | 의미 |
|---|---|
| `count` | 결측치를 제외한 개수 |
| `size` | 결측치를 포함한 행 수 |
| `nunique` | 고유값 수 |
| `sum`/`mean`/`median` | 합·평균·중앙값 |
| `min`/`max` | 최소·최대 |
| `std`/`var` | 표준편차·분산 |

`transform`은 그룹별 결과를 원래 행 수에 맞춰 돌려줍니다. 그룹 합계 대비 비중을 계산할 때 유용합니다.

```python
orders["region_total"] = orders.groupby("region")["qty"].transform("sum")
orders["share"] = orders["qty"] / orders["region_total"]
```

`pivot_table`은 두 범주를 교차표로 만듭니다.

```python
pivot = orders.pivot_table(index="region", columns=orders["ordered_at"].dt.date, values="qty", aggfunc="sum", fill_value=0)
print(pivot)
```

groupby에서 범주형 열을 쓰면 관측되지 않은 범주가 결과에 포함될 수 있습니다. `observed=True`로 실제 관측된 조합만 집계할지 정합니다.

## 핵심 개념 4: merge와 조인 검증

merge는 SQL 조인과 비슷합니다.

```python
customers = pd.DataFrame(
    {
        "customer_id": ["C-1", "C-2"],
        "segment": ["VIP", "일반"],
    }
)
orders2 = pd.DataFrame(
    {
        "order_id": ["HB-1", "HB-2", "HB-3"],
        "customer_id": ["C-1", "C-1", "C-2"],
        "amount": [1000, 2000, 1500],
    }
)
merged = orders2.merge(customers, on="customer_id", how="left", validate="many_to_one")
print(merged)
```

| `how` | 결과 |
|---|---|
| `inner` | 양쪽 키가 모두 있는 행 |
| `left` | 왼쪽 키를 모두 유지 |
| `right` | 오른쪽 키를 모두 유지 |
| `outer` | 양쪽 키의 합집합 |
| `cross` | 모든 조합 |

`validate`는 관계를 검증합니다.

- `"one_to_one"`: 양쪽 키가 유일해야 합니다.
- `"one_to_many"`: 왼쪽이 유일, 오른쪽은 중복 가능.
- `"many_to_one"`: 오른쪽이 유일.
- `"many_to_many"`: 검증 없음(행 폭발 위험).

merge 후 행 수가 늘어나는 것은 정상일 수 있지만, **의도한 것인지 확인**해야 합니다. `indicator=True`로 각 행이 어느 쪽에서 왔는지 표시하고, 키 중복을 먼저 확인합니다.

```python
print("orders:", len(orders2), "merged:", len(merged))
print(merged["_merge"].value_counts() if "_merge" in merged else "indicator 미사용")
```

중복 키가 있는 두 표를 그냥 merge하면 카티션 곱이 되어 행이 폭발합니다. `validate="many_to_one"`을 습관적으로 붙이면 이런 사고를 조기에 잡습니다.

> [!CAUTION]
> merge 결과의 행 수를 확인하지 않고 집계하면 매출이 중복 계산됩니다. 조인 전후 `len(df)`, 키의 `nunique()`, 결측 키 개수를 기록합니다.

## 핵심 개념 5: 시계열

날짜·시간 열은 `pd.to_datetime`으로 변환합니다.

```python
orders["ordered_at"] = pd.to_datetime(orders["ordered_at"])
daily = orders.set_index("ordered_at").resample("D")["qty"].sum()
print(daily)
```

- `resample("D")`는 일별, `"W"`는 주별, `"MS"`는 월 시작, `"ME"`는 월 끝입니다.
- `rolling(7).mean()`은 이동 평균입니다.
- `shift(1)`은 이전 행 값을 가져옵니다. 전일 대비 계산에 씁니다.
- `.dt` 접근자로 연·월·일·요일을 꺼냅니다.
- 시간대가 있으면 `tz_localize`·`tz_convert`로 명시합니다.

```python
daily = orders.set_index("ordered_at")["qty"].resample("D").sum()
print(daily.rolling(2).mean())
print(daily.diff())
print(orders["ordered_at"].dt.day_name())
```

`resample`은 없는 날짜를 만들 수 있습니다. `fill_value=0` 또는 `asfreq`로 채우는 정책을 정합니다. 이동 평균의 초기 구간은 `NaN`이므로 `min_periods`를 설정합니다.

시계열 인덱스는 정렬되어 있어야 합니다. `sort_index()`로 명시하고, 중복 시각이 있으면 리샘플링 결과가 달라질 수 있습니다.

```mermaid
flowchart LR
    A["원본 시각"] --> B["to_datetime"]
    B --> C["set_index"]
    C --> D{"정렬·중복 확인"}
    D -->|"정상"| E["resample"]
    D -->|"중복"| F["집계 규칙 결정"]
    E --> G["rolling·diff"]
    G --> H["리포트"]
```

## 핵심 개념 6: 성능 함정

pandas 성능 문제의 대부분은 반복문과 잘못된 dtype에서 나옵니다.

| 나쁜 패턴 | 대안 |
|---|---|
| `iterrows()`로 행마다 계산 | 벡터화 연산 |
| `apply(axis=1)`로 산술 | 열 연산·`np.where` |
| 문자열 `object` dtype | `str`/`category` |
| 반복 `concat` | 리스트에 모아 한 번 `concat` |
| 연쇄 인덱싱 할당 | `.loc` 단일 할당 |
| 큰 표를 복사 반복 | 필요한 열만 선택 |

```python
# 나쁨: 행 단위 반복
total = 0
for _, row in orders.iterrows():
    total += row["qty"] * row["unit_price"]

# 좋음: 벡터화
total = (orders["qty"] * orders["unit_price"]).sum()
```

`apply`는 함수가 복잡할 때 유용하지만, 단순 산술은 벡터화가 빠릅니다. `groupby.apply`는 그룹마다 파이썬 함수를 호출하므로 무거운 작업에 주의합니다.

dtype을 줄이면 메모리가 크게 감소합니다. `category`는 반복되는 문자열에, `int32`/`float32`는 범위가 허용될 때 유용합니다. 다만 정밀도와 범위를 확인해야 합니다.

```python
orders["region"] = orders["region"].astype("category")
print(orders["region"].memory_usage(deep=True))
```

큰 CSV는 `read_csv(..., usecols=..., dtype=...)`로 필요한 열만 읽고, `chunksize`로 나누어 처리합니다.Parquet은 dtype과 압축을 보존하므로 반복 분석에 유리합니다.

```python
orders.to_parquet("orders.parquet", index=False)
restored = pd.read_parquet("orders.parquet", columns=["order_id", "qty"])
```

```mermaid
flowchart TB
    A["데이터 로드"] --> B{"전체가 메모리에?"}
    B -->|"예"| C["dtype 최적화"]
    B -->|"아니오"| D["usecols·chunksize·Parquet"]
    C --> E["벡터화 연산"]
    D --> E
    E --> F{"행 단위 함수 필요?"}
    F -->|"아니오"| G["groupby·merge"]
    F -->|"예"| H["apply 최소화·캐시"]
```

## 실무에서는

**입력 스키마를 검증합니다.** 열 이름, dtype, 필수 값, 키 유일성을 확인합니다. Pydantic이나 pandera 같은 도구로 경계에서 검증하면 분석 코드가 단순해집니다.

**원본을 보존합니다.** 함수는 입력 DataFrame을 수정하지 않고 복사본이나 새 객체를 반환합니다. 테스트에서 `pd.testing.assert_frame_equal(before, after)`로 확인합니다.

**인덱스를 명시합니다.** groupby·merge 후 `reset_index()`를 쓸지, 인덱스를 유지할지 규칙을 정합니다. 저장할 때는 `index=False`를 검토합니다.

**결측치 정책을 정합니다.** `pd.NA`, `NaN`, `None`이 섞이지 않게 변환하고, 채우기·제거·유지를 결정합니다. `isna().sum()`으로 열별 결측치를 확인합니다.

**조인을 검증합니다.** `validate`, `indicator`, 행 수 비교를 기본으로 합니다. 특히 매출·재고처럼 중복 집계가 치명적인 곳에서 중요합니다.

**체이닝을 읽기 쉽게 만듭니다.** `assign`·`query`·`pipe`로 단계를 나누고, 중간 결과에 이름을 붙입니다. 지나친 체이닝은 디버깅을 어렵게 합니다.

흔한 실수는 다음과 같습니다.

- `SettingWithCopyWarning`을 무시하고 연쇄 할당을 계속합니다.
- merge 후 행 수를 확인하지 않아 매출이 중복됩니다.
- `count`와 `size`를 혼동합니다.
- 날짜를 문자열로 두고 정렬·리샘플링합니다.
- `iterrows`로 수백만 행을 순회합니다.
- `inplace=True`를 남용해 반환값을 무시합니다.

## 정리

- DataFrame은 라벨 인덱스를 가진 열의 모음이며, dtype과 인덱스가 동작을 결정합니다.
- 선택은 `.loc`·`.iloc`·불리언 마스킹으로 하고, 할당은 원본에 직접 합니다.
- groupby는 named aggregation과 `as_index=False`로 읽기 쉬운 결과를 만듭니다.
- merge는 `how`와 `validate`로 관계를 명시하고, 행 수 변화를 검증합니다.
- 시계열은 datetime 변환·정렬·리샘플링·롤링 순서로 다룹니다.
- 성능은 벡터화·dtype· Parquet·청크 처리에서 나옵니다.

▶ 오른쪽 IDE의 `examples/01_dataframe.py`를 실행해 보세요. `examples/02_groupby_merge.py`는 그룹 집계와 조인 검증을, `examples/03_timeseries.py`는 리샘플링과 롤링을 보여 줍니다.

## 다음 강의 예고

다음 강의 [Polars](/courses/python/09-data-libraries/03-polars)에서는 표현식 API와 lazy 실행을 중심으로 pandas와 다른 설계를 비교합니다. 같은 파이프라인을 두 라이브러리로 구현하며 선택 기준을 정리합니다.

## 더 읽을거리

- [pandas — 10 minutes to pandas](https://pandas.pydata.org/docs/user_guide/10min.html)
- [pandas — Copy-on-Write](https://pandas.pydata.org/docs/user_guide/copy_on_write.html)
- [pandas — Group by](https://pandas.pydata.org/docs/user_guide/groupby.html)
- [pandas — Merge, join, concatenate](https://pandas.pydata.org/docs/user_guide/merging.html)
- [pandas — Time series](https://pandas.pydata.org/docs/user_guide/timeseries.html)
