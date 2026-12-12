---
title: "DuckDB와 Arrow: 파일 위의 SQL, 컬럼형 메모리"
summary: "프로세스 내 분석 SQL 엔진 DuckDB의 사용 장면, Parquet의 컬럼형 저장과 predicate pushdown, Apache Arrow의 컬럼형 메모리와 제로 카피 교환, pandas·Polars·DuckDB 사이의 데이터 전달, 파일 레이아웃과 성능 함정을 배웁니다. 실행 예제는 Arrow로 구성합니다."
duration: 60
level: 중급
tags: [python, duckdb, arrow, pyarrow, parquet, sql, olap, zero-copy]
requiresKey: false
objectives:
  - DuckDB가 서버 없이 파일에 SQL을 실행하는 구조와 적합한 작업을 설명할 수 있다
  - Parquet의 컬럼형 저장·압축·predicate pushdown의 이점을 설명할 수 있다
  - Arrow Table과 RecordBatch로 컬럼형 데이터를 다루고 연산할 수 있다
  - pandas·Polars·DuckDB 사이에서 Arrow를 매개로 데이터를 교환할 수 있다
  - 파일 크기·파티션·row group을 고려해 분석용 데이터 레이아웃을 설계할 수 있다
---

## 왜 필요한가요?

분석 질문은 SQL로 표현하면 짧아지는 경우가 많습니다. "지역별 매출 상위 5개", "지난 7일 재구매율", "고객 세그먼트별 평균 주문 금액" 같은 질문은 DataFrame 연산으로도 가능하지만, SQL에 익숙한 팀에게는 쿼리가 더 읽기 쉽습니다.

DuckDB는 **서버 없이 프로세스 안에서** SQL을 실행하는 분석 엔진입니다. CSV·Parquet·Arrow 데이터를 직접 읽고, pandas·Polars와 데이터를 주고받습니다. 별도 데이터베이스 서버를 띄우지 않아도 되므로 노트북·CI·배치 작업에 잘 맞습니다.

Arrow와 Parquet는 그 아래의 저장·메모리 형식입니다. Parquet은 디스크에 컬럼 단위로 저장하고, Arrow는 메모리에서 컬럼 단위로 표현합니다. 두 형식을 이해하면 "왜 필요한 열만 읽는 것이 빠른가", "왜 변환 비용이 발생하는가"를 설명할 수 있습니다.

> [!NOTE]
> 이 강의의 실행 예제는 PyArrow로 구성합니다. DuckDB는 샌드박스의 주소 공간 제한에서 초기화가 실패할 수 있어 실행 예제에 넣지 않았습니다. DuckDB 코드는 본문에서 개념과 함께 읽어 봅니다.

## 핵심 개념 1: DuckDB는 프로세스 내 SQL 엔진입니다

DuckDB는 임베디드 OLAP 데이터베이스입니다. 서버 프로세스가 없고, 파이썬 프로세스 안에서 라이브러리로 동작합니다.

```python
import duckdb

# 예시: 실행 환경에 따라 메모리 제한이 있을 수 있습니다.
con = duckdb.connect()
result = con.sql("""
    SELECT region, SUM(amount * qty) AS revenue
    FROM read_parquet('orders/*.parquet')
    WHERE ordered_at >= DATE '2026-12-01'
    GROUP BY region
    ORDER BY revenue DESC
""").fetchdf()
```

DuckDB의 장점은 다음과 같습니다.

- 파일을 직접 읽습니다. `read_csv`, `read_parquet`, `read_json`이 테이블처럼 동작합니다.
- SQL의 윈도우 함수·CTE·조인을 지원합니다.
- pandas·Polars·Arrow와 변환 없이 가깝게 연결됩니다.
- 트랜잭션과 영구 데이터베이스 파일도 지원합니다.

단점과 주의점도 있습니다.

- OLTP(다중 사용자 트랜잭션)용이 아닙니다. 웹 요청마다 연결을 만들기보다 배치·분석에 씁니다.
- 메모리와 스레드를 사용합니다. 컨테이너에서는 메모리 제한을 설정합니다.
- 동시 쓰기보다 읽기 중심 분석에 적합합니다.

DuckDB와 pandas/Polars의 역할은 겹치지만, **SQL이 자연스러운 곳**과 **표현식 파이프라인이 자연스러운 곳**이 다릅니다. 파일 스캔·조인·집계를 SQL로 빠르게 표현하고, 결과를 pandas/Polars로 받아 시각화·ML로 넘기는 조합이 흔합니다.

```mermaid
flowchart LR
    A["Parquet 파일"] --> B["DuckDB SQL"]
    C["CSV/JSON"] --> B
    B --> D["Arrow Table"]
    D --> E["pandas"]
    D --> F["Polars"]
    E --> G["시각화"]
    F --> H["ML·리포트"]
```

## 핵심 개념 2: Parquet은 컬럼형 저장입니다

Parquet은 행이 아니라 **열 단위**로 데이터를 저장합니다. 같은 타입의 값이 연속되므로 압축률이 높고, 필요한 열만 읽을 수 있습니다.

| 특징 | 의미 |
|---|---|
| 컬럼형 | 열별 압축·인코딩 |
| 스키마 내장 | 이름·타입·중첩 구조 보존 |
| row group | 읽기 단위, 통계 저장 |
| predicate pushdown | 조건에 맞는 row group만 읽기 |
| projection pushdown | 필요한 열만 읽기 |
| 파티션 | 디렉터리로 값 분할 |

```python
import pyarrow as pa
import pyarrow.parquet as pq

table = pa.table(
    {
        "region": ["서울", "부산", "서울"],
        "amount": [1000, 2500, 800],
        "qty": [2, 1, 3],
    }
)
pq.write_table(table, "orders.parquet", compression="zstd", row_group_size=100_000)
restored = pq.read_table("orders.parquet", columns=["region", "amount"])
```

`columns`를 지정하면 필요한 열만 읽습니다. `filters`를 지정하면 row group 통계를 이용해 읽기량을 줄입니다.

```python
filtered = pq.read_table(
    "orders.parquet",
    columns=["region", "amount"],
    filters=[("amount", ">=", 2000)],
)
```

파티션은 디렉터리 구조로 값을 나눕니다.

```text
orders/
├── region=서울/
│   └── part-000.parquet
├── region=부산/
│   └── part-000.parquet
└── region=대구/
    └── part-000.parquet
```

파티션 열은 파일에 중복 저장하지 않아 크기를 줄이고, 특정 파티션만 스캔할 수 있게 합니다. 다만 파티션이 너무 잘게 나뉘면 작은 파일이 많아져 오히려 느려집니다. 파일 크기와 파티션 키의 카디널리티를 함께 봅니다.

### 파일 레이아웃 판단표

| 증상 | 가능한 원인 | 대응 |
|---|---|---|
| 스캔이 느리다 | 작은 파일이 많다 | 주기적 compaction |
| 특정 지역 쿼리만 느리다 | 파티션 키 불일치 | 날짜·지역 파티션 재설계 |
| 메모리가 부족하다 | row group·조인 크기 | memory_limit·청크 처리 |
| 압축률이 낮다 | 무작위 정렬·타입 | 정렬 후 재작성·zstd |
| 스키마 오류 | 열 이름·타입 변경 | 스키마 검증·버전 관리 |

레이아웃은 한 번 정하면 바꾸기 비용이 큽니다. 초기에 쿼리 패턴을 수집하고, 파일 수·평균 크기·파티션 수를 모니터링합니다. 작은 파일이 쌓이는 파이프라인이라면 쓰기 단계에서 버퍼링하거나 주기적으로 다시 쓰는 작업을 넣습니다.

> [!CAUTION]
> CSV를 Parquet으로 바꾸면 항상 빨라지는 것은 아닙니다. 작은 파일 수천 개, 과도한 파티션, 낮은 압축률은 성능을 해칠 수 있습니다. 파일 수와 크기를 측정합니다.

## 핵심 개념 3: Arrow는 컬럼형 메모리입니다

Apache Arrow는 언어 간 컬럼형 메모리 형식입니다. 각 열은 연속된 버퍼로 저장되고, null은 별도의 비트맵으로 표현됩니다. 이 구조는 벡터화 연산과 제로 카피 전송에 유리합니다.

```python
import pyarrow as pa

table = pa.table(
    {
        "order_id": ["HB-1", "HB-2", "HB-3"],
        "region": ["서울", "부산", "서울"],
        "amount": [1000, 2500, 800],
    }
)
print(table.schema)
print(table.num_rows, table.num_columns)
print(table.column("amount").to_pylist())
```

Arrow의 주요 개념은 다음과 같습니다.

| 개념 | 의미 |
|---|---|
| `Schema` | 열 이름·타입·null 허용 |
| `Field` | 스키마의 한 열 |
| `Array` | 한 열의 값 |
| `ChunkedArray` | 여러 배열 조각 |
| `RecordBatch` | 같은 스키마의 행 묶음 |
| `Table` | 여러 RecordBatch의 모음 |

```python
batch = pa.record_batch(
    {"region": ["서울", "부산"], "amount": [1000, 2500]},
    names=["region", "amount"],
)
print(batch.num_rows, batch.schema)
```

Arrow 연산은 `pyarrow.compute`로 수행합니다.

```python
import pyarrow.compute as pc

mask = pc.greater_equal(table["amount"], 2000)
print(table.filter(mask))
print(pc.sum(table["amount"]))
```

`group_by`도 지원합니다.

```python
summary = table.group_by("region").aggregate([("amount", "sum"), ("amount", "count")])
print(summary)
```

Arrow는 문자열·날짜·중첩 구조를 명시적으로 표현합니다. pandas의 `object` dtype처럼 모호한 상태를 줄이고, 언어 간 스키마를 맞추는 데 유리합니다.

## 핵심 개념 4: 제로 카피와 상호 운용

Arrow의 큰 장점은 **복사 없이** 다른 도구에 데이터를 넘길 수 있다는 것입니다. pandas·Polars·DuckDB는 Arrow 호환 경로를 제공합니다.

```python
import pandas as pd
import polars as pl

pdf = table.to_pandas()
pldf = pl.from_arrow(table)
back = pa.Table.from_pandas(pdf)
```

- `to_pandas()`는 Arrow 배열을 pandas 확장 배열로 감쌀 수 있습니다. 항상 제로 카피는 아니며, dtype에 따라 복사가 일어납니다.
- `pl.from_arrow(table)`은 Arrow 메모리를 활용합니다.
- `pa.Table.from_pandas(pdf)`는 pandas 인덱스·dtype을 Arrow로 변환합니다.

DuckDB는 Arrow를 직접 읽습니다.

```python
# 개념 예시
arrow_table = con.sql("SELECT * FROM read_parquet('orders.parquet')").arrow()
con.register("orders_arrow", arrow_table)
```

`register`는 Arrow Table을 SQL 테이블처럼 조회하게 합니다. 파일을 다시 읽지 않고 메모리의 Arrow 데이터를 쿼리할 수 있습니다.

```mermaid
flowchart TB
    A["Parquet"] -->|"scan"| B["DuckDB"]
    B -->|"arrow()"| C["Arrow Table"]
    C -->|"from_arrow"| D["Polars"]
    C -->|"to_pandas"| E["pandas"]
    E -->|"from_pandas"| C
```

상호 운용에서 주의할 점은 다음과 같습니다.

- 변환 경계마다 복사가 일어날 수 있습니다. 큰 데이터에서는 변환 횟수를 줄입니다.
- pandas 인덱스는 Arrow에 인덱스 열로 남을 수 있습니다. `preserve_index=False`를 검토합니다.
- 날짜·시간대·null 표현이 도구마다 다를 수 있습니다. 경계에서 스키마를 확인합니다.
- 문자열은 Arrow `string`, pandas `str`, Polars `String`으로 이름이 다릅니다.

## 핵심 개념 5: SQL과 DataFrame, 언제 무엇을 쓰나

| 상황 | 추천 |
|---|---|
| 여러 Parquet 파일을 조인·집계 | DuckDB SQL |
| 노트북에서 대화형 탐색 | pandas |
| 반복 배치 파이프라인 | Polars lazy 또는 DuckDB |
| 머신러닝 전처리 | pandas/Polars → NumPy |
| SQL 팀과 협업 | DuckDB 뷰·쿼리 |
| 복잡한 윈도우·CTE | DuckDB SQL |

DuckDB SQL의 대표 패턴은 다음과 같습니다.

```sql
WITH daily AS (
    SELECT ordered_at::DATE AS day, SUM(amount * qty) AS revenue
    FROM read_parquet('orders/*.parquet')
    GROUP BY 1
)
SELECT day, revenue,
       AVG(revenue) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS ma7
FROM daily
ORDER BY day;
```

- `read_parquet('glob')`로 여러 파일을 한 번에 읽습니다.
- CTE로 단계를 나눕니다.
- 윈도우 함수로 이동 평균·순위를 계산합니다.
- `::DATE` 같은 캐스트로 타입을 명시합니다.

DataFrame API가 더 자연스러운 경우도 많습니다. 예를 들어 이미 pandas로 정제한 데이터를 시각화하는 단계에서 SQL로 다시 변환하는 것은 과합니다. **한 파이프라인 안에서 경계를 정하고, 각 단계에 맞는 도구를 쓰는 것**이 중요합니다.

## 핵심 개념 6: 파일 레이아웃과 성능

분석 성능은 쿼리뿐 아니라 파일 레이아웃에 달려 있습니다.

- **파일 크기**: 수십 MB~수백 MB가 일반적입니다. 수 KB 파일이 많으면 메타데이터 오버헤드가 큽니다.
- **row group**: 너무 작으면 읽기 단위가 많아지고, 너무 크면 predicate pushdown 효과가 줄어듭니다.
- **파티션 키**: 자주 필터링하는 열(날짜·지역)을 기준으로 나눕니다. 카디널리티가 너무 높은 키는 피합니다.
- **정렬**: 같은 값이 인접하면 압축과 zone map이 유리합니다.
- **압축**: `zstd`는 속도와 압축률의 균형이 좋습니다. `snappy`는 빠르지만 덜 압축됩니다.
- **스키마 진화**: 열 추가·이름 변경 정책을 정합니다. Parquet은 스키마를 내장하므로 도구 간 차이를 확인합니다.

```python
import pyarrow.parquet as pq

meta = pq.ParquetFile("orders.parquet").metadata
print("rows:", meta.num_rows)
print("row groups:", meta.num_row_groups)
print("created_by:", meta.created_by)
```

쿼리 계획을 확인합니다. DuckDB는 `EXPLAIN`으로 스캔·필터·조인 순서를 보여 줍니다.

```sql
EXPLAIN ANALYZE
SELECT region, SUM(amount)
FROM read_parquet('orders/*.parquet')
WHERE ordered_at >= DATE '2026-12-01'
GROUP BY region;
```

계획에서 필터가 스캔 단계로 내려갔는지, 어떤 조인 알고리즘을 쓰는지 확인합니다.

## 실무에서는

**Parquet을 교환 형식으로 씁니다.** CSV는 타입·압축·중첩 구조를 잃습니다. 다운스트림이 pandas든 Polars든 DuckDB든 Parquet이 안전합니다.

**파일 수를 관리합니다.** 작은 파일을 계속 쌓지 말고 주기적으로 compaction합니다. 파티션은 쿼리 패턴에 맞춰 설계합니다.

**스키마를 검증합니다.** Arrow Schema를 기준으로 열 이름·타입·null 허용을 확인합니다. 입력 스키마가 바뀌면 파이프라인이 조용히 깨질 수 있습니다.

**메모리 한도를 설정합니다.** DuckDB는 `SET memory_limit='2GB'`처럼 제한할 수 있습니다. 컨테이너·CI에서는 필수입니다.

**쿼리 결과를 검증합니다.** 행 수, 그룹 수, 합계, null 개수를 assert합니다. SQL은 조인 폭발을 조용히 만들 수 있습니다.

**비밀 정보를 쿼리에 넣지 않습니다.** 자격 증명은 환경 변수·비밀 관리 도구로 주입하고, 로그에 SQL과 함께 남기지 않습니다.

흔한 실수는 다음과 같습니다.

- 작은 Parquet 파일 수천 개를 그대로 스캔합니다.
- 파티션 키를 너무 잘게 나눕니다.
- `SELECT *`로 필요한 열까지 읽습니다.
- Arrow 변환을 반복해 복사 비용을 키웁니다.
- DuckDB를 다중 사용자 OLTP로 사용합니다.
- 메모리 제한 없이 큰 조인을 실행합니다.

## 정리

- DuckDB는 서버 없이 파일에 SQL을 실행하는 임베디드 OLAP 엔진입니다.
- Parquet은 컬럼형 저장으로 압축·projection·predicate pushdown 이점을 제공합니다.
- Arrow는 컬럼형 메모리 형식으로 도구 간 제로 카피에 가까운 교환을 돕습니다.
- pandas·Polars·DuckDB는 Arrow를 매개로 연결되며, 경계마다 복사와 dtype을 확인합니다.
- 파일 크기·row group·파티션·압축을 쿼리 패턴에 맞춰 설계합니다.

▶ 오른쪽 IDE의 `examples/01_arrow_table.py`를 실행해 보세요. `examples/02_parquet.py`는 Parquet 왕복과 필터를, `examples/03_zero_copy.py`는 pandas·Polars와의 교환을 보여 줍니다.

## 다음 강의 예고

다음 강의 [Pydantic](/courses/python/09-data-libraries/05-pydantic)에서는 모델 정의·검증·직렬화, field/model validator, 설정 관리, 성능 고려 사항을 다룹니다. 데이터 파이프라인의 입력 경계를 단단하게 만드는 도구입니다.

## 더 읽을거리

- [DuckDB documentation](https://duckdb.org/docs/)
- [DuckDB — Python API](https://duckdb.org/docs/api/python/overview)
- [Apache Parquet](https://parquet.apache.org/docs/)
- [Apache Arrow — Python](https://arrow.apache.org/docs/python/)
- [PyArrow — Parquet](https://arrow.apache.org/docs/python/parquet.html)
