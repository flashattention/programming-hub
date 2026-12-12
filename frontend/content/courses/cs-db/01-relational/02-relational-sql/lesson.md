---
title: "관계 모델과 SQL 핵심: 테이블·키·제약, 실행 순서, NULL의 함정"
summary: "관계(테이블)·튜플(행)·속성(열)과 키·제약이라는 관계 모델의 언어를 익히고, SELECT가 논리적으로 실행되는 순서를 따라갑니다. NULL의 3값 논리와 NOT IN·COUNT·AVG에서 생기는 조용한 버그, 그리고 실무에서 바로 쓰는 제약·페이지네이션·업서트 패턴까지 다룹니다."
duration: 50
level: 초급
tags: [sql, relational-model, keys, constraints, null, postgresql]
requiresKey: false
objectives:
  - 관계·튜플·속성·도메인과 기본 키·후보 키·외래 키의 차이를 설명할 수 있다
  - SELECT 문이 논리적으로 실행되는 순서를 말하고, WHERE와 HAVING·별칭의 동작을 설명할 수 있다
  - NULL의 3값 논리를 이해하고 NOT IN·COUNT·AVG에서 생기는 함정을 피할 수 있다
  - NOT NULL·UNIQUE·CHECK·FOREIGN KEY 제약으로 데이터 무결성을 설계할 수 있다
  - 키셋 페이지네이션·업서트·부분 유니크 인덱스 같은 실무 SQL 패턴을 작성할 수 있다
---

## 왜 필요한가요?

월말 매출 보고서가 지난달보다 30% 낮게 나왔습니다. 쿼리는 간단해 보였습니다.

```sql
SELECT SUM(total_cents)
FROM orders
WHERE status != 'cancelled';
```

문제는 `status`가 `NULL`인 주문이었다는 것입니다. `NULL != 'cancelled'`는 참이 아니라 **알 수 없음(unknown)** 이고, `WHERE`는 참인 행만 통과시킵니다. 상태가 아직 채워지지 않은 주문이 통째로 빠졌습니다. 코드는 오류를 내지 않았고, 숫자는 그럴듯했고, 아무도 의심하지 않았습니다.

SQL은 선언형 언어라 "무엇을 원하는지"만 쓰면 됩니다. 하지만 **논리적 실행 순서**와 **NULL의 의미**를 모르면 조용히 틀린 결과를 받습니다. 이 강의는 관계 모델의 기본 용어를 정리하고, `SELECT`가 실제로 어떤 순서로 평가되는지, `NULL`이 어디서 함정이 되는지, 그리고 제약 조건으로 이런 문제를 구조적으로 막는 법을 다룹니다.

## 핵심 개념 1: 관계 모델의 언어

관계형 DB의 용어는 수학에서 왔지만, 실무에서는 다음처럼 대응됩니다.

| 관계 모델 | 실무 용어 | 의미 |
|---|---|---|
| 릴레이션(relation) | 테이블 | 같은 구조를 가진 튜플의 집합 |
| 튜플(tuple) | 행(row) | 하나의 레코드 |
| 속성(attribute) | 열(column) | 이름과 도메인을 가진 항목 |
| 도메인(domain) | 타입·제약 | 값이 가질 수 있는 범위 |
| 스키마(schema) | 테이블 정의 | 열 이름·타입·제약의 집합 |
| 인스턴스(instance) | 현재 데이터 | 어느 시점의 실제 행 집합 |

관계 모델에서 행은 **순서가 없고 중복이 없는 집합**입니다. 실제 SQL 테이블은 구현상 순서가 있을 수 있지만, `ORDER BY` 없이 기대하는 순서는 보장되지 않습니다. "첫 번째 행"이 필요하면 명시적으로 정렬해야 합니다.

### 키

- **슈퍼 키(super key)**: 행을 유일하게 식별할 수 있는 열의 집합입니다.
- **후보 키(candidate key)**: 불필요한 열을 뺀 최소 슈퍼 키입니다. `email`이 유일하다면 `{email}`이 후보 키입니다.
- **기본 키(primary key)**: 후보 키 중 대표로 선택한 키입니다. `NULL`과 중복을 허용하지 않습니다.
- **대체 키(alternate key)**: 기본 키로 선택되지 않은 나머지 후보 키입니다. `UNIQUE` 제약으로 보존합니다.
- **외래 키(foreign key)**: 다른 테이블의 키를 참조해 관계를 표현합니다. 참조 무결성을 지킵니다.

기본 키는 **자연 키(natural key)**와 **대리 키(surrogate key)**로 나뉩니다. 주민등록번호·이메일·주문번호처럼 업무 의미가 있는 값이 자연 키이고, 자동 증가 정수나 UUID처럼 의미 없는 값이 대리 키입니다. 자연 키는 의미가 바뀌면 참조하는 모든 테이블을 고쳐야 하므로, 실무에서는 대리 키를 두고 자연 키에는 `UNIQUE`를 거는 경우가 많습니다.

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : "주문"
    ORDERS ||--|{ ORDER_ITEMS : "포함"
    PRODUCTS ||--o{ ORDER_ITEMS : "주문됨"
    CUSTOMERS {
        bigint id PK
        text email UK
        text name
        timestamptz created_at
    }
    ORDERS {
        bigint id PK
        bigint customer_id FK
        text status
        bigint total_cents
        timestamptz ordered_at
    }
    ORDER_ITEMS {
        bigint order_id PK
        bigint product_id PK
        int qty
        bigint price_cents
    }
    PRODUCTS {
        bigint id PK
        text name
        bigint price_cents
    }
```

`ORDER_ITEMS`의 기본 키는 `(order_id, product_id)` 같은 **복합 키**입니다. 같은 주문에 같은 상품이 두 번 들어갈 수 없다면 이 조합이 유일합니다. 수량을 여러 행으로 나누는 대신 `qty`를 두는 설계도 가능합니다.

## 핵심 개념 2: SQL의 종류와 논리적 실행 순서

SQL은 용도에 따라 나뉩니다.

- **DDL(Data Definition Language)**: `CREATE`, `ALTER`, `DROP` — 스키마를 정의합니다.
- **DML(Data Manipulation Language)**: `SELECT`, `INSERT`, `UPDATE`, `DELETE` — 데이터를 다룹니다.
- **DCL(Data Control Language)**: `GRANT`, `REVOKE` — 권한을 관리합니다.
- **TCL(Transaction Control Language)**: `BEGIN`, `COMMIT`, `ROLLBACK` — 트랜잭션 경계를 정합니다.

`SELECT`는 우리가 쓰는 순서와 **논리적으로 평가되는 순서**가 다릅니다.

| 단계 | 절 | 하는 일 |
|---:|---|---|
| 1 | `FROM` / `JOIN` | 원본 테이블을 읽고 조인해 행 집합을 만든다 |
| 2 | `WHERE` | 행 단위 조건으로 거른다 |
| 3 | `GROUP BY` | 그룹을 만든다 |
| 4 | `HAVING` | 그룹 단위 조건으로 거른다 |
| 5 | `SELECT` | 출력 열과 별칭을 계산한다 |
| 6 | `DISTINCT` | 중복 행을 제거한다 |
| 7 | `ORDER BY` | 결과를 정렬한다 |
| 8 | `LIMIT` / `OFFSET` | 개수를 제한한다 |

이 순서를 알면 다음이 자연스럽게 이해됩니다.

- `WHERE`는 `SELECT`보다 먼저 평가되므로 **SELECT에서 만든 별칭을 WHERE에서 쓸 수 없습니다.** `SELECT price_cents * qty AS amount ... WHERE amount > 1000`은 대부분의 DB에서 오류입니다. `WHERE price_cents * qty > 1000`으로 쓰거나 서브쿼리·CTE로 감쌉니다.
- `HAVING`은 그룹 뒤에 평가되므로 `SUM(...)` 같은 집계 결과에 조건을 걸 수 있습니다. 행 단위 조건은 `WHERE`에, 그룹 조건은 `HAVING`에 둡니다.
- `ORDER BY`는 `SELECT` 뒤에 평가되므로 별칭을 쓸 수 있습니다. `ORDER BY amount DESC`가 동작합니다.
- `LIMIT`은 정렬 뒤에 적용됩니다. `ORDER BY` 없이 `LIMIT 10`을 쓰면 "아무 10개"입니다.

```sql
SELECT c.name,
       o.id,
       o.ordered_at,
       o.total_cents
FROM orders AS o
JOIN customers AS c ON c.id = o.customer_id
WHERE o.status = 'paid'
  AND o.ordered_at >= DATE '2026-12-01'
ORDER BY o.ordered_at DESC, o.id DESC
LIMIT 20;
```

## 핵심 개념 3: NULL의 3값 논리

`NULL`은 0도 빈 문자열도 아닙니다. **값이 없거나 알 수 없음**을 나타내는 표시입니다. 그래서 `NULL = NULL`은 참이 아니라 `unknown`입니다. SQL의 조건은 `true`, `false`, `unknown` 세 가지 값을 갖는 **3값 논리**로 평가됩니다.

| 식 | 결과 |
|---|---|
| `NULL = NULL` | unknown |
| `NULL <> 1` | unknown |
| `NULL AND false` | false |
| `NULL AND true` | unknown |
| `NULL OR true` | true |
| `NULL OR false` | unknown |
| `NOT NULL` | unknown |

`WHERE`와 `HAVING`은 결과가 **true인 행만** 통과시킵니다. `unknown`은 통과하지 못합니다. 그래서 `WHERE status != 'cancelled'`는 `status`가 `NULL`인 행을 조용히 제외합니다. `NULL`을 포함하려면 `WHERE status IS DISTINCT FROM 'cancelled'`처럼 명시적으로 다뤄야 합니다.

### 자주 틀리는 NULL 함정

**1) `NOT IN`과 NULL**

```sql
-- 주문이 한 번도 없는 고객을 찾으려는 쿼리
SELECT *
FROM customers
WHERE id NOT IN (SELECT customer_id FROM orders);
```

서브쿼리 결과에 `NULL`이 하나라도 있으면 `id NOT IN (..., NULL)`은 모든 행에 대해 `unknown`이 되어 **결과가 비어 버립니다.** `customer_id`가 `NOT NULL`이 아니라면 실제로 발생할 수 있습니다. `NOT EXISTS`가 안전합니다.

```sql
SELECT c.*
FROM customers AS c
WHERE NOT EXISTS (
  SELECT 1 FROM orders AS o WHERE o.customer_id = c.id
);
```

**2) `COUNT(*)`와 `COUNT(column)`**

`COUNT(*)`는 행 수를 셉니다. `COUNT(column)`은 그 열이 `NULL`이 아닌 행만 셉니다. "주문 수"와 "배송지가 입력된 주문 수"는 다를 수 있습니다.

**3) `SUM`·`AVG`와 NULL**

집계 함수는 대부분 `NULL`을 무시합니다. `AVG(amount)`는 `amount`가 `NULL`인 행을 분모에서 제외합니다. "전체 주문의 평균"을 원한다면 `AVG(COALESCE(amount, 0))`처럼 의미를 명시해야 합니다. 행이 하나도 없을 때 `SUM`은 `NULL`을 돌려주므로 `COALESCE(SUM(amount), 0)`이 필요할 수 있습니다.

**4) `NULL`과 `UNIQUE`**

SQL 표준에서 `UNIQUE` 제약은 `NULL`끼리 충돌하지 않는 것으로 취급하는 경우가 많습니다. `email`이 `NULL`인 행이 여러 개 있어도 유니크 제약을 통과할 수 있습니다. "값이 있으면 유일하고, 없으면 여러 개 허용"은 `NULL`의 이런 성질을 이용한 것입니다. 반대로 "반드시 값이 있어야 한다"면 `NOT NULL`을 함께 걸어야 합니다.

> [!WARNING]
> `NULL`은 "모른다"는 뜻이므로 비교·집계·정렬에서 직관과 다르게 동작합니다. 스키마를 설계할 때 **이 열이 NULL을 허용해야 하는가**를 먼저 결정하고, 쿼리에서는 `IS NULL`, `COALESCE`, `IS DISTINCT FROM`, `NOT EXISTS`를 습관적으로 검토합니다.

## 핵심 개념 4: 제약 조건으로 무결성을 지킨다

애플리케이션 검증만으로는 데이터가 안전하지 않습니다. 배치 작업, 관리자 도구, 다른 서비스가 같은 DB를 건드릴 수 있기 때문입니다. DB 제약은 **마지막 방어선**입니다.

```sql
CREATE TABLE customers (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  email       text NOT NULL UNIQUE,
  name        text NOT NULL,
  created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE orders (
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  customer_id  bigint NOT NULL REFERENCES customers(id),
  status       text NOT NULL CHECK (status IN ('pending', 'paid', 'shipped', 'cancelled')),
  total_cents  bigint NOT NULL CHECK (total_cents >= 0),
  ordered_at   timestamptz NOT NULL DEFAULT now()
);
```

- `NOT NULL`: 값이 반드시 있어야 합니다.
- `UNIQUE`: 중복을 막습니다. 복합 `UNIQUE (a, b)`도 가능합니다.
- `CHECK`: 값의 범위·형식을 제한합니다. `status`의 허용 값을 DB에 고정하면 오타나 예상 밖 상태가 들어오지 않습니다.
- `PRIMARY KEY`: `NOT NULL`과 `UNIQUE`를 결합한 식별자입니다.
- `FOREIGN KEY`: 참조 대상이 존재하도록 보장합니다. `ON DELETE CASCADE`는 부모 삭제 시 자식을 함께 지우고, `ON DELETE RESTRICT`는 참조가 있으면 삭제를 막습니다. 업무 규칙에 따라 신중히 고릅니다.

> [!TIP]
> `status` 같은 열거형 값은 `CHECK` 대신 별도 `order_status` 테이블이나 DB의 ENUM 타입으로 관리할 수 있습니다. 값이 자주 바뀌면 마이그레이션이 쉬운 `CHECK`/참조 테이블이, 강한 타입이 필요하면 ENUM이 유리합니다. 어느 쪽이든 **애플리케이션 상수와 DB 제약을 함께** 관리해야 합니다.

## 핵심 개념 5: 실무 SQL 패턴

**키셋 페이지네이션**

`OFFSET`은 앞의 행을 읽고 버리므로 페이지가 뒤로 갈수록 느려지고, 그 사이 데이터가 바뀌면 중복·누락이 생깁니다. 정렬 키를 기준으로 다음 페이지를 이어 읽는 **키셋 페이지네이션**이 안정적입니다.

```sql
-- 첫 페이지
SELECT id, ordered_at, total_cents
FROM orders
ORDER BY ordered_at DESC, id DESC
LIMIT 20;

-- 다음 페이지: 마지막 행의 (ordered_at, id)를 넘긴다
SELECT id, ordered_at, total_cents
FROM orders
WHERE (ordered_at, id) < ($1, $2)
ORDER BY ordered_at DESC, id DESC
LIMIT 20;
```

**업서트(upsert)**

재고 행이 있으면 더하고, 없으면 새로 넣습니다. `SELECT` 후 `INSERT`/`UPDATE`를 나누면 동시 요청에서 경쟁 조건이 생깁니다. DB의 원자적 업서트를 씁니다.

```sql
INSERT INTO inventory (product_id, qty)
VALUES ($1, $2)
ON CONFLICT (product_id)
DO UPDATE SET qty = inventory.qty + EXCLUDED.qty;
```

**부분 유니크 인덱스와 소프트 삭제**

행을 지우지 않고 `deleted_at`을 채우는 소프트 삭제에서는 "삭제되지 않은 행 중에서만 유니크"가 필요할 수 있습니다.

```sql
CREATE UNIQUE INDEX customers_email_active_uk
  ON customers (lower(email))
  WHERE deleted_at IS NULL;
```

**준비된 문장(prepared statement)**

사용자 입력을 문자열로 이어 붙여 SQL을 만들면 SQL 인젝션이 생깁니다. 값은 항상 파라미터로 바인딩합니다.

```python
cur.execute(
    "SELECT id, total_cents FROM orders WHERE customer_id = %s AND status = %s",
    (customer_id, "paid"),
)
```

**실행 계획 확인**

느린 쿼리는 추측하지 말고 계획을 봅니다. PostgreSQL에서는 `EXPLAIN (ANALYZE, BUFFERS)`로 실제 실행 시간과 페이지 읽기를 확인합니다.

```sql
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, total_cents
FROM orders
WHERE customer_id = 42
ORDER BY ordered_at DESC
LIMIT 20;
```

## 실무에서는

**이름과 타입을 일관되게 정합니다.** 테이블은 복수형, 키는 `id`, 외래 키는 `<table>_id`, 시각은 UTC `timestamptz`, 금액은 정수 최소 단위나 `NUMERIC`을 씁니다. 팀 규칙을 문서화하면 조인과 마이그레이션이 쉬워집니다.

**"지금 필요한 제약"과 "나중에 풀 제약"을 구분합니다.** `NOT NULL`과 외래 키는 데이터 품질을 지키지만, 대량 이관이나 레거시 데이터에서는 일시적으로 완화해야 할 수 있습니다. 제약을 끄는 대신 검증 쿼리와 단계적 마이그레이션을 준비합니다.

**운영 스키마 변경은 확장-이관-축소로 나눕니다.** 새 열을 추가하고, 양쪽에 쓰고, 백필하고, 읽기를 전환하고, 마지막에 옛 열을 지웁니다. 한 번에 `ALTER TABLE`로 큰 테이블을 잠그는 변경은 피합니다.

**SQL을 리뷰합니다.** `SELECT *`, `ORDER BY` 없는 `LIMIT`, `NOT IN`과 NULL, 암묵적 형 변환, 함수로 인덱스 열을 감싸는 조건은 리뷰에서 자주 나오는 냄새입니다.

**흔한 실수**를 정리합니다.

- `NULL`을 빈 문자열이나 0으로 착각합니다.
- `WHERE`에 집계 함수를 쓰려 합니다. 집계 조건은 `HAVING`입니다.
- `COUNT(column)`과 `COUNT(*)`를 구분하지 않습니다.
- 애플리케이션에서만 유효성을 검사하고 DB 제약을 두지 않습니다.
- 문자열 연결로 SQL을 만듭니다.
- `OFFSET` 페이지네이션을 ��� 테이블에 씁니다.

## 정리

- 관계 모델은 테이블(릴레이션)·행(튜플)·열(속성)·도메인으로 구성되고, 키와 제약이 무결성을 지킵니다.
- `SELECT`는 `FROM` → `WHERE` → `GROUP BY` → `HAVING` → `SELECT` → `DISTINCT` → `ORDER BY` → `LIMIT` 순으로 논리적으로 평가됩니다.
- `NULL`은 값이 아니라 "모름"이며, 3값 논리 때문에 `NOT IN`·`COUNT`·`AVG`·`UNIQUE`에서 조용한 함정을 만듭니다.
- `NOT NULL`·`UNIQUE`·`CHECK`·`FOREIGN KEY`는 애플리케이션 밖에서도 데이터를 지키는 마지막 방어선입니다.
- 키셋 페이지네이션, 원자적 업서트, 부분 유니크 인덱스, 준비된 문장, 실행 계획 확인은 실무 SQL의 기본기입니다.

## 다음 강의 예고

다음 강의 [조인·집계·윈도](/courses/cs-db/01-relational/03-joins-aggregation-windows)에서는 여러 테이블을 연결하는 조인의 종류와 의미, `GROUP BY`와 `HAVING`으로 집계하는 법, 서브쿼리·CTE·조인을 상황에 맞게 고르는 기준, 그리고 `ROW_NUMBER`·`LAG` 같은 윈도 함수로 순위와 누적 합계를 구하는 법을 다룹니다.

## 더 읽을거리

- [PostgreSQL — SQL 문법과 SELECT](https://www.postgresql.org/docs/current/sql-select.html)
- [PostgreSQL — NULL 처리와 비교 함수](https://www.postgresql.org/docs/current/functions-comparison.html)
- [Use The Index, Luke — 페이지네이션](https://use-the-index-luke.com/no-offset)
