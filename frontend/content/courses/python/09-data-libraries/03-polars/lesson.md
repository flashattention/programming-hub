---
title: "Polars: 표현식 API와 lazy 실행"
summary: "Polars의 Series·DataFrame·표현식, select·filter·with_columns로 이어지는 파이프라인, when/then과 group_by 집계, lazy 실행의 predicate/projection pushdown, pandas와의 설계 차이와 상호 운용을 배웁니다. 주문 데이터를 같은 방식으로 pandas와 Polars에서 각각 집계해 비교합니다."
duration: 60
level: 중급
tags: [python, polars, dataframe, expression, lazy, arrow, pandas]
requiresKey: false
objectives:
  - Polars의 DataFrame과 표현식 API로 열 단위 변환을 작성할 수 있다
  - when/then과 group_by·agg로 조건부 파생 열과 그룹 지표를 만들 수 있다
  - lazy 실행의 최적화(predicate/projection pushdown)를 설명하고 활용할 수 있다
  - pandas와 Polars의 인덱스·dtype·평가 방식 차이를 비교할 수 있다
  - 두 라이브러리 사이에서 데이터를 안전하게 주고받을 수 있다
---

## 왜 필요한가요?

pandas는 오랫동안 표 데이터 분석의 기본 도구였지만, 대용량 데이터와 복잡한 파이프라인에서는 한계가 드러납니다. 연산마다 중간 DataFrame을 만들고, 인덱스가 암묵적으로 정렬에 관여하며, `apply`에 파이썬 함수를 넣는 순간 속도가 급격히 떨어집니다.

Polars는 **표현식(expression)**과 **lazy 실행**을 중심으로 설계된 DataFrame 라이브러리입니다. 열 연산을 선언하면 엔진이 필요한 열만 읽고, 조건을 가능한 한 앞으로 당기며, 여러 연산을 한 번에 최적화합니다. 내부적으로 Apache Arrow 배열을 사용해 메모리 레이아웃과 상호 운용성도 좋습니다.

pandas를 버릴 필요는 없습니다. 둘은 목적이 다릅니다. 작은 데이터를 대화형으로 탐색할 때는 pandas가 편하고, 반복 실행되는 파이프라인·큰 Parquet·명시적인 스키마가 중요할 때는 Polars가 유리합니다. 이 강의는 **같은 문제를 두 도구로 풀어 보며 선택 기준**을 만듭니다.

## 핵심 개념 1: DataFrame과 엄격한 dtype

Polars의 DataFrame은 이름 붙은 열의 모음이고, 인덱스가 없습니다. 행 순서는 명시적으로 정렬해야 의미가 있습니다.

```python
import polars as pl

orders = pl.DataFrame(
    {
        "order_id": ["HB-1", "HB-2", "HB-3"],
        "region": ["서울", "부산", "서울"],
        "qty": [2, 1, 3],
        "unit_price": [1000, 2500, 800],
        "discount": [0.1, 0.0, 0.5],
    }
)
print(orders.schema)
print(orders.shape)
print(orders.describe())
```

| 속성 | 의미 |
|---|---|
| `schema` | 열 이름과 dtype |
| `shape` | 행·열 수 |
| `dtypes` | 열별 dtype 목록 |
| `columns` | 열 이름 |
| `height`/`width` | 행/열 수 |
| `head()`/`tail()` | 앞뒤 행 |

Polars는 dtype에 엄격합니다. 정수와 부동소수점을 섞으면 명시적으로 캐스팅하거나 결과 타입을 확인해야 합니다. 결측치는 `null`로 표현되고, `NaN`은 부동소수점 값으로 별도 취급됩니다.

```python
print(orders.with_columns(pl.col("qty").cast(pl.Int32)).schema)
```

인덱스가 없다는 점은 처음에는 불편하지만, 정렬·그룹화가 암묵적 인덱스에 의존하지 않게 만듭니다. "인덱스를 리셋했는지" 고민할 일이 줄어듭니다.

> [!NOTE]
> Polars는 열 이름을 문자열로 참조할 수도 있지만, 표현식(`pl.col("qty")`)을 쓰는 것이 기본입니다. 표현식은 재사용·합성·최적화에 유리합니다.

## 핵심 개념 2: 표현식 API

Polars의 핵심은 `pl.col`로 시작하는 표현식입니다. 표현식은 "이 열에 이런 변환을 적용하라"는 선언이며, 바로 계산되지 않고 쿼리 계획에 포함됩니다.

```python
result = (
    orders.with_columns(
        net=pl.col("qty") * pl.col("unit_price") * (1 - pl.col("discount"))
    )
    .filter(pl.col("net") >= 1500)
    .select("order_id", "region", "net")
    .sort("net", descending=True)
)
print(result)
```

- `with_columns`는 기존 열을 유지하며 새 열을 추가·교체합니다.
- `select`는 지정한 열만 남깁니다.
- `filter`는 행을 고릅니다.
- `sort`는 명시적으로 정렬합니다. `maintain_order` 옵션으로 그룹 결과 순서를 제어할 수 있습니다.

조건부 값은 `when/then/otherwise`로 만듭니다.

```python
tiered = orders.with_columns(
    tier=pl.when(pl.col("qty") >= 3)
    .then(pl.lit("bulk"))
    .when(pl.col("qty") >= 2)
    .then(pl.lit("normal"))
    .otherwise(pl.lit("small"))
)
print(tiered)
```

문자열·날짜 연산도 표현식입니다.

```python
print(orders.with_columns(region_upper=pl.col("region").str.to_uppercase()))
print(orders.with_columns(month=pl.col("order_id").str.slice(0, 2)))
```

`pl.col("...").over(...)`는 윈도우 함수입니다. 그룹별 합계를 원래 행 수에 맞춰 붙일 때 pandas의 `transform`과 비슷합니다.

```python
with_share = orders.with_columns(
    region_total=pl.col("qty").sum().over("region"),
).with_columns(share=pl.col("qty") / pl.col("region_total"))
print(with_share)
```

표현식은 변수에 담아 재사용할 수 있습니다.

```python
net = pl.col("qty") * pl.col("unit_price") * (1 - pl.col("discount"))
print(orders.select(net.alias("net")).head())
```

> [!TIP]
> 문자열 열 이름을 반복하는 대신 표현식을 변수로 만들면 오타와 중복을 줄일 수 있습니다. 표현식은 불변이므로 여러 쿼리에서 안전하게 재사용됩니다.

## 핵심 개념 3: lazy 실행

Polars의 `LazyFrame`은 즉시 계산하지 않고 쿼리 계획을 쌓습니다. `collect()`할 때 최적화기가 계획을 변환하고 실행합니다.

```python
lf = pl.LazyFrame(
    {
        "region": ["서울", "부산", "서울", "대구"],
        "qty": [2, 1, 3, 0],
        "unit_price": [1000, 2500, 800, 1500],
    }
)
query = (
    lf.filter(pl.col("qty") > 0)
    .with_columns(net=pl.col("qty") * pl.col("unit_price"))
    .group_by("region")
    .agg(pl.col("net").sum().alias("revenue"), pl.len().alias("orders"))
    .sort("revenue", descending=True)
)
print(query.explain())
print(query.collect())
```

`explain()`은 최적화된 계획을 보여 줍니다. 계획에는 다음 최적화가 반영됩니다.

- **predicate pushdown**: `filter`를 스캔 단계로 내려 읽는 데이터를 줄입니다.
- **projection pushdown**: 필요한 열만 읽습니다.
- **common subplan elimination**: 중복 계산을 줄입니다.
- **slice pushdown**: `head`/`limit`을 가능한 한 앞으로 당깁니다.

```mermaid
flowchart LR
    A["scan_parquet"] --> B["filter"]
    B --> C["with_columns"]
    C --> D["group_by·agg"]
    D --> E["sort"]
    E --> F["collect"]
    A -.->|"projection pushdown"| A2["필요한 열만 읽기"]
    B -.->|"predicate pushdown"| A3["조건을 스캔으로"]
```

파일을 읽을 때 lazy API를 쓰면 최적화 효과가 큽니다.

```python
# 예시: 실제 파일이 있을 때
# lf = pl.scan_parquet("orders/*.parquet")
# result = lf.filter(pl.col("region") == "서울").select("order_id", "net").collect()
```

`scan_parquet`은 파일을 전부 메모리에 올리지 않고 필요한 부분만 읽습니다. `read_parquet`은 즉시 DataFrame을 만듭니다. 큰 데이터에서는 `scan_*`을 우선 검토합니다.

`collect(streaming=True)`는 메모리 사용을 줄이는 실행 모드를 요청합니다. 모든 쿼리가 스트리밍에 적합한 것은 아니므로 계획과 메모리를 확인합니다.

> [!WARNING]
> lazy 파이프라인 중간에 `collect()`를 넣으면 최적화가 끊깁니다. 디버깅이 필요할 때만 중간 결과를 수집하고, 최종 결과는 마지막에 한 번 `collect()`합니다.

## 핵심 개념 4: group_by와 join

그룹 집계는 `group_by`와 `agg`로 합니다.

```python
summary = (
    orders.with_columns(net=pl.col("qty") * pl.col("unit_price") * (1 - pl.col("discount")))
    .group_by("region")
    .agg(
        revenue=pl.col("net").sum(),
        order_count=pl.len(),
        avg_qty=pl.col("qty").mean(),
    )
    .sort("revenue", descending=True)
)
print(summary)
```

Polars의 `agg`는 여러 표현식을 받고, 결과 열 이름을 `.alias`로 지정합니다. `pl.len()`은 행 수, `pl.col("x").n_unique()`는 고유값 수입니다.

조인은 명시적입니다.

```python
customers = pl.DataFrame(
    {
        "customer_id": ["C-1", "C-2"],
        "segment": ["VIP", "일반"],
    }
)
orders2 = pl.DataFrame(
    {
        "order_id": ["HB-1", "HB-2", "HB-3"],
        "customer_id": ["C-1", "C-1", "C-9"],
        "amount": [1000, 2000, 1500],
    }
)
joined = orders2.join(customers, on="customer_id", how="left").with_columns(
    pl.col("segment").fill_null("unknown")
)
print(joined)
```

| `how` | 결과 |
|---|---|
| `inner` | 양쪽 키가 모두 있는 행 |
| `left` | 왼쪽 키 유지 |
| `right` | 오른쪽 키 유지 |
| `full` | 양쪽 합집합 |
| `semi`/`anti` | 왼쪽에서 매칭되는/안 되는 행만 |

Polars 2.x에서는 `LazyFrame.join`에 `LazyFrame`을 넘겨야 합니다. DataFrame을 조인하려면 `customers.lazy()`로 변환하거나 즉시 실행 DataFrame끼리 조인합니다. 이 엄격함은 lazy 계획의 일관성을 지키기 위한 것입니다.

조인 후 행 수를 확인합니다.

```python
print("orders:", orders2.height, "joined:", joined.height)
```

중복 키로 인한 행 폭발은 pandas와 마찬가지로 위험합니다. 조인 전에 키의 고유성을 확인하거나, 결과 행 수와 집계 값을 비교합니다.

## 핵심 개념 5: pandas와 무엇이 다른가

| 항목 | pandas | Polars |
|---|---|---|
| 인덱스 | 있음(라벨) | 없음 |
| 평가 | 대부분 즉시 | lazy 계획 가능 |
| 열 참조 | 문자열/속성 | 표현식 |
| 결측치 | `NaN`/`None`/`pd.NA` | `null`/`NaN` 구분 |
| 문자열 dtype | `str`(3.x) | `String`/`Categorical` |
| 조인 | DataFrame/Series | LazyFrame은 LazyFrame |
| 생태계 | 매우 넓음 | 빠르게 성장 |

pandas는 인덱스 정렬과 풍부한 편의 기능이 강점입니다. Polars는 명시적인 스키마와 lazy 최적화, 병렬 실행이 강점입니다. "무조건 더 빠르다"보다 **워크로드에 맞는가**를 봅니다.

상호 운용은 간단합니다.

```python
pdf = summary.to_pandas()
plf = pl.from_pandas(pdf)
arrow_table = summary.to_arrow()
```

`to_pandas()`는 복사가 일어날 수 있습니다. 큰 데이터에서는 Arrow 인터페이스를 통해 제로 카피에 가깝게 주고받는 방법을 검토합니다. pandas 쪽에서 인덱스를 쓰지 않는다면 `to_pandas(use_pyarrow_extension_array=True)` 같은 옵션도 확인합니다.

```mermaid
flowchart LR
    A["Parquet/CSV"] --> B["Polars LazyFrame"]
    B --> C["collect"]
    C --> D["pandas"]
    C --> E["Arrow Table"]
    E --> F["DuckDB·ML"]
    D --> G["시각화·노트북"]
```

> [!NOTE]
> pandas와 Polars를 한 파이프라인에서 섞을 때는 경계를 명확히 합니다. 경계마다 복사·dtype 변환이 일어나므로, 가능하면 한쪽에서 끝까지 처리하고 마지막에만 변환합니다.

## 핵심 개념 6: 성능과 메모리

Polars의 성능은 **표현식으로 얼마나 잘 표현하는가**에 달려 있습니다. 파이썬 함수를 행마다 호출하면 이점이 사라집니다.

- `map_elements`/`map_batches`는 최후의 수단입니다. 가능한 한 내장 표현식을 씁니다.
- `pl.col("x").is_in([...])`처럼 집합 기반 필터를 씁니다.
- 문자열 반복에는 `Categorical` dtype을 검토합니다.
- 큰 Parquet은 `scan_parquet`과 `collect(streaming=True)`를 씁니다.
- 필요한 열만 `select`해 projection pushdown을 유도합니다.
- 정렬은 마지막에 한 번만 합니다.

```python
# 나쁨: 행마다 파이썬 함수
# df.with_columns(pl.col("qty").map_elements(lambda x: x * 2, return_dtype=pl.Int64))

# 좋음: 표현식
df = orders.with_columns(qty2=pl.col("qty") * 2)
```

Polars는 멀티스레드로 실행됩니다. 작은 데이터에서는 스레드 오버헤드가 이득보다 클 수 있습니다. 벤치마크는 실제 데이터 크기로 합니다.

```python
print(orders.estimated_size("mb"))
print(orders.memory_usage())
```

## 실무에서는

**Parquet을 기본 교환 형식으로 씁니다.** CSV는 dtype·결측치·압축을 잃습니다. Parquet은 스키마를 보존하고 필요한 열만 읽을 수 있습니다.

**스키마를 고정합니다.** `schema_overrides`나 명시적 `cast`로 문자열·날짜·정수를 통일합니다. 입력마다 타입이 달라지면 결과도 달라집니다.

**lazy 경계를 지킵니다.** 파일 스캔부터 최종 집계까지 lazy로 연결하고, 중간 `collect()`를 피합니다.

**표현식을 재사용합니다.** `net = ...` 같은 표현식을 변수로 만들어 여러 쿼리에서 씁니다. 테스트도 쉬워집니다.

**pandas와의 경계를 문서화합니다.** 어느 단계에서 변환하는지, 인덱스를 어떻게 처리하는지, 복사가 일어나는지 적습니다.

**결과를 검증합니다.** 행 수, 그룹 수, 합계, null 개수를 assert합니다. Polars는 `assert_frame_equal`로 테스트할 수 있습니다.

흔한 실수는 다음과 같습니다.

- LazyFrame과 DataFrame을 같은 조인에 섞습니다.
- 인덱스가 있다고 가정하고 `reset_index`를 찾습니다.
- `group_by` 결과 순서를 기대합니다.
- `map_elements`로 행 단위 계산을 합니다.
- 문자열을 `String`으로 두고 반복 집계합니다.
- pandas 변환에서 dtype이 바뀌는 것을 놓칩니다.

## 정리

- Polars는 인덱스 없는 DataFrame과 표현식 API를 사용합니다.
- `with_columns`·`filter`·`select`·`when/then`으로 열 단위 변환을 선언합니다.
- LazyFrame은 계획을 쌓고 `collect()`에서 predicate/projection pushdown으로 최적화합니다.
- group_by·agg와 명시적 join으로 집계·결합하며, 조인 후 행 수를 검증합니다.
- pandas는 편의성과 생태계, Polars는 명시성과 lazy 성능이 강점입니다. 경계에서는 복사와 dtype을 의식합니다.

▶ 오른쪽 IDE의 `examples/01_expressions.py`를 실행해 보세요. `examples/02_lazy.py`는 쿼리 계획을, `examples/03_pandas_compare.py`는 같은 집계를 두 라이브러리로 비교합니다.

## 다음 강의 예고

다음 강의 [DuckDB와 Arrow](/courses/python/09-data-libraries/04-duckdb-arrow)에서는 프로세스 내 분석 SQL, Parquet 스캔, Arrow의 제로 카피 교환을 다룹니다. Polars·pandas와 DuckDB를 언제 나눠 쓰는지도 정리합니다.

## 더 읽을거리

- [Polars — User guide](https://docs.pola.rs/user-guide/)
- [Polars — Expressions](https://docs.pola.rs/user-guide/expressions/)
- [Polars — Lazy API](https://docs.pola.rs/user-guide/lazy/)
- [Polars — Coming from pandas](https://docs.pola.rs/user-guide/migration/pandas/)
- [Apache Arrow](https://arrow.apache.org/docs/)
