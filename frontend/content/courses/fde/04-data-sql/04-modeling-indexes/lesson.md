---
title: "데이터 모델링과 인덱스: 정규화, 스타 스키마, EXPLAIN"
summary: "레거시 WMS 덤프 한 장에 반복된 화주·주문 정보를 정규화해 갱신 이상을 없애고, 분석용 스타 스키마로 다시 펼치는 이유를 배웁니다. 복합 인덱스의 왼쪽 접두사 규칙, 함수로 감싼 열이 인덱스를 못 타는 이유, EXPLAIN QUERY PLAN 읽는 법, 그리고 처음 보는 고객 스키마를 정찰하는 절차까지 익힙니다."
duration: 65
level: 중급
tags: [sql, modeling, normalization, star-schema, index, explain, sqlite]
requiresKey: false
objectives:
  - 함수 종속성과 1NF·2NF·3NF·BCNF의 차이를 예로 설명할 수 있다
  - 갱신·삽입·삭제 이상을 찾아 정규화된 테이블로 분해할 수 있다
  - 분석용 스타 스키마의 사실·차원·그레인을 구분해 설계할 수 있다
  - 복합 인덱스의 왼쪽 접두사와 선택도를 고려해 인덱스를 설계할 수 있다
  - EXPLAIN QUERY PLAN을 읽고 인덱스 사용 여부와 정렬 비용을 판단할 수 있다
---

## 왜 필요한가요?

한빛물류의 WMS(창고관리시스템)는 화면에서 내려받은 **한 장짜리 리포트**만 제공합니다. `wms_dump`에는 주문 품목 한 줄마다 주문일·화주 이름·화주 등급·배송 지역·주문 상태가 모두 반복됩니다. 행은 69개인데 화주는 5곳뿐입니다.

이 표는 읽기에는 편하지만, **고치기 시작하면 문제가 터집니다.**

- 대성상사의 등급을 `BASIC`으로 바꾸려면 대성상사가 나온 모든 행을 고쳐야 합니다. 한 행을 놓치면 같은 화주가 두 등급을 갖게 됩니다. 이것이 **갱신 이상(update anomaly)** 입니다.
- 새 화주를 등록하려면 주문이 하나도 없는데도 가짜 주문 행을 만들어야 합니다. 이것이 **삽입 이상(insert anomaly)** 입니다.
- 마지막 주문을 지우면 그 화주의 유일한 정보까지 사라집니다. 이것이 **삭제 이상(delete anomaly)** 입니다.

정규화는 "한 가지 사실은 한 곳에" 저장하도록 표를 나누는 작업입니다. 반대로 분석 리포트는 조인이 많아지므로, 사실과 차원을 의도적으로 펼친 **스타 스키마**를 쓰기도 합니다. 그리고 어떤 모델이든 질의가 빨라야 하므로 **인덱스**가 필요합니다. 이 강의는 모델링과 인덱스를 한 흐름으로 연결합니다.

## 핵심 개념 1: 함수 종속성과 정규형

정규화의 출발은 **함수 종속성(functional dependency)** 입니다. "X가 정해지면 Y가 유일하게 정해진다"를 `X → Y`로 씁니다.

`wms_dump`에서 다음이 성립합니다.

- `order_id → order_date, shipper_name, region, order_status` — 주문 하나에 주문일·화주·지역·상태는 하나입니다.
- `shipper_name → shipper_tier` — 화주 이름이 정해지면 등급이 하나입니다.
- `order_id, sku → qty, unit_price` — 주문과 상품 조합이 정해지면 수량·단가가 하나입니다.

이 종속성을 기준으로 정규형을 봅니다.

| 정규형 | 조건 | 이 표에서 위반 |
|---|---|---|
| 1NF | 모든 값이 원자적이다(반복 그룹 없음) | 대체로 만족. 한 칸에 여러 값이 들어가면 위반 |
| 2NF | 기본 키의 일부에만 의존하는 열이 없다 | 기본 키가 `(order_id, sku)`라면 `shipper_name`은 `order_id`에만 의존 → 위반 |
| 3NF | 기본 키가 아닌 열이 다른 비키 열에 의존하지 않는다 | `shipper_name → shipper_tier`이고 `shipper_name`은 비키 → 위반 |
| BCNF | 모든 결정자가 후보 키다 | `shipper_name`이 후보 키가 아니면 위반 |

`wms_dump`의 기본 키는 사실상 `(order_id, sku)`입니다. 그런데 `shipper_name`, `shipper_tier`, `order_date`, `region`, `order_status`는 `order_id`에만 의존합니다. 즉 **복합 키의 일부에만 의존**하므로 2NF부터 위반합니다. 그리고 `shipper_tier`는 `shipper_name`을 거쳐 의존하므로 3NF도 위반합니다.

### 분해

정규화는 종속성의 왼쪽(결정자)을 기준으로 표를 나눕니다.

```mermaid
erDiagram
    SHIPPERS ||--o{ ORDERS : "주문"
    ORDERS ||--|{ ORDER_ITEMS : "품목"
    PRODUCTS ||--o{ ORDER_ITEMS : "상품"
    SHIPPERS {
        int shipper_id PK
        text name UK
        text tier
        text region
    }
    ORDERS {
        text order_id PK
        int shipper_id FK
        text order_date
        text region
        text status
    }
    ORDER_ITEMS {
        text order_id PK
        text sku PK
        int qty
        int unit_price
    }
    PRODUCTS {
        text sku PK
        text item_name
    }
```

- `SHIPPERS`: 화주 이름과 등급·지역은 화주당 한 번만.
- `ORDERS`: 주문일·화주·배송 지역·상태는 주문당 한 번만.
- `ORDER_ITEMS`: 주문과 상품 조합의 수량·단가.
- `PRODUCTS`: 상품 코드와 이름.

이렇게 나누면 화주 등급 변경은 `SHIPPERS` 한 행만 고치면 됩니다. 삽입 이상과 삭제 이상도 사라집니다. 대신 읽을 때는 조인이 필요합니다. **정규화는 쓰기 정확성과 중복 제거를 얻고, 읽기 편의성을 일부 내주는 거래**입니다.

> [!NOTE]
> 실무에서는 3NF/BCNF를 기본으로 하고, 성능·리포팅 요구가 확인되면 의도적으로 반정규화합니다. "정규화는 무조건 좋다"도 "조인은 무조건 느리다"도 아닙니다. **어떤 이상 현상을 막으려는지**를 먼저 말할 수 있어야 합니다.

## 핵심 개념 2: 분석용 스타 스키마

운영 DB를 3NF로 잘 나눠 두면 거래는 안전합니다. 그런데 "화주 등급별·창고별 배송 성공/실패 추이"를 매일 집계하려면 여러 테이블을 조인해야 합니다. 분석용으로는 **스타 스키마(star schema)** 가 읽기 쉽습니다.

- **사실 테이블(fact)**: 측정값과 외래 키를 가진 큰 테이블. 예: `fact_shipments`의 `delivered_cnt`, `failed_cnt`, `date_key`, `shipper_id`, `warehouse_id`.
- **차원 테이블(dimension)**: 사실을 설명하는 속성. 예: `shippers`(등급), `warehouses`(이름·지역), 날짜 차원.
- **그레인(grain)**: 사실 한 행이 무엇을 뜻하는지. "배송 건 하나당 한 행"인지, "배송 건·날짜당 한 행"인지 먼저 정합니다.

```sql
CREATE TABLE fact_shipments AS
SELECT sh.shipment_id,
       substr(COALESCE(sh.delivered_at, sh.shipped_at), 1, 10) AS date_key,
       o.shipper_id,
       sh.driver_id,
       sh.warehouse_id,
       o.region,
       CASE WHEN sh.status = 'DELIVERED' THEN 1 ELSE 0 END AS delivered_cnt,
       CASE WHEN sh.status IN ('FAILED', 'RETURNED') THEN 1 ELSE 0 END AS failed_cnt
FROM shipments AS sh
JOIN orders AS o ON o.order_id = sh.order_id;
```

분석 쿼리는 "사실 + 차원 조인 + GROUP BY"라는 같은 모양이 됩니다.

```sql
SELECT s.tier,
       w.name AS warehouse,
       SUM(f.delivered_cnt) AS delivered,
       SUM(f.failed_cnt) AS failed
FROM fact_shipments AS f
JOIN shippers AS s ON s.shipper_id = f.shipper_id
JOIN warehouses AS w ON w.warehouse_id = f.warehouse_id
GROUP BY s.tier, w.name
ORDER BY s.tier, w.name;
```

스타 스키마는 정규화를 포기하는 것이 아니라 **분석이라는 목적에 맞게 다시 설계하는 것**입니다. 원본 운영 테이블은 그대로 두고, 배치·CDC로 사실 테이블을 채웁니다. 원본과 분석본의 숫자가 맞는지 검증하는 것이 중요합니다.

## 핵심 개념 3: 인덱스는 무엇을 빠르게 하는가

인덱스는 테이블의 특정 열 값을 정렬한 **보조 자료구조**입니다. 책의 색인처럼 "이 값을 가진 행이 어디 있는지"를 빠르게 찾습니다. 대부분의 관계형 DB는 **B-트리(B-tree)** 를 씁니다.

- 값을 정렬해 두므로 **동등 비교(`=`)와 범위(`<`, `BETWEEN`)** 에 강합니다.
- `ORDER BY`를 인덱스 순서로 대신할 수 있어 정렬 비용을 줄입니다.
- 대신 삽입·수정·삭제 때 인덱스도 갱신해야 하므로 **쓰기 비용과 저장 공간**이 늘어납니다.

### 복합 인덱스와 왼쪽 접두사

```sql
CREATE INDEX idx_shipments_driver_status
  ON shipments (driver_id, status);
```

이 인덱스는 `(driver_id, status)` 순서로 정렬됩니다. 그래서 다음 쿼리는 인덱스를 탑니다.

- `WHERE driver_id = 'D11'`
- `WHERE driver_id = 'D11' AND status = 'FAILED'`
- `WHERE driver_id = 'D11' ORDER BY ...` (인덱스 순서 활용)

반대로 다음은 탈 수 없습니다.

- `WHERE status = 'FAILED'` — 첫 번째 열 `driver_id`가 조건에 없습니다.
- `WHERE status = 'FAILED' AND driver_id = 'D11'` — 조건 순서는 상관없지만, 두 열이 모두 있어야 합니다.

이것이 **왼쪽 접두사(leftmost prefix)** 규칙입니다. 복합 인덱스의 두 번째 열만으로 찾으려면 별도 인덱스가 필요합니다.

### 함수로 감싸면 인덱스를 못 탄다

```sql
-- 인덱스: idx_events_event_at (event_at)
SELECT event_id FROM shipment_events
WHERE substr(event_at, 1, 10) = '2026-04-16';   -- 인덱스 못 탄다
```

`substr(event_at, ...)`는 열을 가공한 값이므로, 인덱스에 저장된 원래 `event_at` 값과 직접 비교할 수 없습니다. 같은 뜻을 **열 그대로 + 범위**로 쓰면 인덱스를 탑니다.

```sql
SELECT event_id FROM shipment_events
WHERE event_at >= '2026-04-16' AND event_at < '2026-04-17';
```

ISO 8601 문자열은 글자 순서가 시간 순서와 같으므로 범위 조건이 정확히 동작합니다. 날짜를 문자열로 저장할 때는 이 성질을 활용할 수 있지만, 가능하면 `DATE`/`TIMESTAMP` 타입을 쓰는 편이 안전합니다.

### 선택도와 커버링

- **선택도(selectivity)** 가 높다 = 조건에 맞는 행이 전체에서 적다 = 인덱스 효과가 크다. 성별처럼 값의 종류가 적은 열은 단독 인덱스 효과가 작습니다.
- **커버링 인덱스(covering index)** 는 쿼리가 필요한 열을 모두 인덱스가 가지고 있어 테이블을 읽지 않아도 되는 경우입니다. PostgreSQL의 `INCLUDE`, SQL Server의 `INCLUDE` 같은 기능으로 만듭니다.
- 인덱스가 많다고 좋은 것은 아닙니다. 쓰기 부하와 공간을 보고, 실제 느린 쿼리의 조건·정렬 순서에 맞춰 최소한으로 만듭니다.

## 핵심 개념 4: EXPLAIN QUERY PLAN 읽기

SQLite의 `EXPLAIN QUERY PLAN`은 쿼리가 어떤 방식으로 실행될지 보여 줍니다.

```text
SEARCH shipments USING INDEX idx_shipments_driver_status (driver_id=? AND status=?)
SCAN shipments
USE TEMP B-TREE FOR ORDER BY
```

- `SCAN`은 테이블(또는 인덱스)을 처음부터 끝까지 읽는다는 뜻입니다.
- `SEARCH ... USING INDEX ...`는 인덱스로 필요한 범위를 찾는다는 뜻입니다.
- `USE TEMP B-TREE FOR ORDER BY`는 정렬을 위해 임시 구조를 만든다는 뜻입니다. 인덱스 순서와 `ORDER BY`가 맞으면 사라질 수 있습니다.

PostgreSQL에서는 `EXPLAIN (ANALYZE, BUFFERS)`로 실제 실행 시간과 페이지 읽기까지 봅니다. 엔진마다 출력 형식은 다르지만 **"무엇을 스캔했고, 어떤 인덱스를 탔고, 어디서 정렬했는가"** 를 읽는 관점은 같습니다.

> [!TIP]
> 실행 계획은 데이터 분포에 따라 달라집니다. 행이 적으면 옵티마이저가 인덱스보다 풀 스캔을 고를 수 있습니다. "인덱스를 만들었는데 안 탄다"면 통계가 최신인지, 조건이 인덱스 열을 그대로 쓰는지, 형 변환이 없는지 확인합니다.

## 핵심 개념 5: 처음 보는 고객 스키마 정찰하기

FDE가 고객 DB에 처음 붙으면 문서보다 **실제 스키마**를 먼저 확인합니다. `examples/03_read_schema.py`는 그 축소판입니다.

1. **테이블·열·키·인덱스 목록**: SQLite는 `sqlite_master`, `PRAGMA table_info`, `PRAGMA foreign_key_list`로 확인합니다. PostgreSQL은 `information_schema`와 `pg_catalog`를 씁니다.
2. **테이블별 행 수**: 어느 테이블이 큰지 알아야 인덱스와 조인 전략을 세웁니다.
3. **문서에 없는 관계 추정**: 이름이 같은 열의 값이 얼마나 겹치는지 확인합니다. `wms_dump.order_id`와 `orders.order_id`의 일치율, `orders`와 `shipments`의 1:N 관계를 데이터로 확인합니다.
4. **제약이 실제로 무엇을 막는지**: 중복 기본 키, 없는 외래 키, `NOT NULL` 위반을 일부러 넣어 보면 제약의 실제 동작을 알 수 있습니다. 운영 DB에서는 절대 하지 말고, 복제본이나 트랜잭션 롤백으로 확인합니다.
5. **인덱스 효과 측정**: 큰 테이블에서 같은 쿼리를 인덱스 전후로 재어 봅니다. 기계마다 다르므로 절대 시간보다 **계획과 상대적 차이**를 봅니다.

> [!CAUTION]
> 운영 DB에서 `UPDATE`/`DELETE`로 제약을 시험하거나 무거운 `EXPLAIN ANALYZE`를 실행하면 실제 데이터와 운영 트래픽에 영향을 줄 수 있습니다. 반드시 읽기 복제본·스테이징·트랜잭션 롤백을 사용하고, 고객의 승인을 받습니다.

## 실무에서는

**정규화는 3NF/BCNF를 기본으로, 반정규화는 측정 후에.** 조인 때문에 느리다면 먼저 인덱스·쿼리·통계를 봅니다. 그래도 병목이면 구체적인 읽기 패턴에 맞춰 반정규화하고, 원본과의 일관성을 검증하는 작업을 함께 만듭니다.

**스타 스키마는 그레인을 먼저 정합니다.** "배송 건 하나당 한 행"인지 "배송 건·이벤트당 한 행"인지에 따라 측정값과 중복이 달라집니다. 그레인을 문서화하지 않으면 `SUM`이 두 배가 되는 팬아웃 사고가 납니다.

**인덱스는 느린 쿼리에서 역산합니다.** `WHERE`·`JOIN`·`ORDER BY`에 쓰이는 열, 선택도, 기존 인덱스와의 중복을 봅니다. 인덱스를 추가한 뒤 쓰기 지연과 공간을 확인합니다. 이름은 `idx_<테이블>_<열들>`처럼 용도를 드러내고, 누가 왜 만들었는지 마이그레이션 파일에 남깁니다. 그래야 나중에 중복 인덱스를 지울 때 "이건 무슨 인덱스였지" 하는 일이 없습니다.

**마이그레이션은 확장-이관-축소로.** 새 열·새 테이블을 추가하고, 양쪽에 쓰고, 백필하고, 읽기를 전환하고, 옛 구조를 지웁니다. 정규화된 구조로 바꾸는 작업은 한 번에 하지 않습니다.

**고객 스키마는 추측하지 않습니다.** 문서·코드·데이터 프로파일을 대조하고, 관계를 값으로 확인합니다. `NULL` 비율, 중복, 코드값의 실제 분포를 먼저 봅니다.

**흔한 실수**를 정리합니다.

- 기본 키 없이 테이블을 만듭니다.
- 화주 이름을 외래 키로 쓰면서 이름이 바뀌는 것을 고려하지 않습니다. 대리 키를 쓰고 이름에는 `UNIQUE`를 겁니다.
- 인덱스를 많이 만들고 쓰기 성능이 떨어집니다.
- `WHERE`에서 열을 함수로 감쌉니다.
- 분석 테이블의 그레인을 정하지 않고 `SUM`합니다.
- 운영 DB에서 스키마 실험을 합니다.

## 정리

- 함수 종속성을 기준으로 1NF·2NF·3NF·BCNF를 판단하고, 결정자별로 표를 분해하면 갱신·삽입·삭제 이상을 없앨 수 있습니다.
- 분석용 스타 스키마는 사실·차원·그레인을 명시해 조인과 집계를 단순하게 만듭니다. 정규화된 원본과 역할이 다릅니다.
- 인덱스는 동등·범위 검색과 정렬을 빠르게 하지만 쓰기 비용과 공간을 늘립니다. 복합 인덱스는 왼쪽 접두사가 중요합니다.
- `EXPLAIN QUERY PLAN`/`EXPLAIN ANALYZE`로 스캔·인덱스·정렬을 확인하고, 추측 대신 계획으로 인덱스를 설계합니다.
- 처음 보는 고객 스키마는 테이블·키·행 수·관계·제약·인덱스 순으로 정찰하고, 운영 DB에서는 안전한 복제본에서 시험합니다.

## 다음 강의 예고

다음 강의 [트랜잭션과 Postgres 실무](/courses/fde/04-data-sql/05-transactions-postgres)에서는 정규화된 스키마를 실제로 안전하게 바꾸는 법을 다룹니다. ACID와 격리 수준, `INSERT ... ON CONFLICT` 업서트, 마이그레이션 순서, 권한과 `EXPLAIN`을 한빛물류의 주문·재고 시나리오로 익힙니다.

## 더 읽을거리

- [PostgreSQL — 데이터 정의와 제약](https://www.postgresql.org/docs/current/ddl-constraints.html)
- [SQLite — EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html)
- [Use The Index, Luke — 복합 인덱스와 왼쪽 접두사](https://use-the-index-luke.com/sql/where-clause/the-equals-operator/concatenated-keys)
