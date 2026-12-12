---
title: "조인·집계·윈도: 여러 테이블을 하나의 리포트로"
summary: "여러 테이블을 연결해 리포트를 만들 때 필요한 조인의 의미, 행이 불어나는 팬아웃, GROUP BY·HAVING 집계, 서브쿼리·CTE·조인 선택, 윈도 함수로 순위·이전 값·누적합을 구하는 법을 다룹니다. 잘못된 조인으로 합계가 두 배가 되는 사고를 피하는 검증 습관도 함께 익힙니다."
duration: 55
level: 중급
tags: [sql, join, aggregation, group-by, window-function, cte, fanout]
requiresKey: false
objectives:
  - INNER·LEFT·FULL·CROSS·SEMI·ANTI 조인의 행 보존 의미를 설명할 수 있다
  - 조인 카디널리티와 팬아웃을 이해하고 합계가 중복되는 문제를 피할 수 있다
  - GROUP BY·HAVING·FILTER·ROLLUP으로 필요한 집계를 만들 수 있다
  - 서브쿼리·CTE·조인·EXISTS를 상황에 맞게 고를 수 있다
  - 윈도 함수로 그룹별 순위·이전 값·누적합을 계산할 수 있다
---

## 왜 필요한가요?

월말 리포트를 만들었습니다. 화주별 매출과 지역별 주문 건수, 화주별 상위 2개 주문, 일별 누적 매출이 필요합니다. 주문 테이블만으로는 화주 이름을 알 수 없고, 주문 금액과 품목을 함께 보려면 `order_items`를 조인해야 합니다. 그런데 조인한 뒤 `SUM(orders.amount)`를 하면 주문 금액이 **품목 수만큼** 중복됩니다. 10만원 주문에 품목이 3개면 30만원으로 집계됩니다.

조인은 행을 보존하거나 늘리는 연산이고, 집계는 행을 줄이는 연산입니다. 둘을 섞으면 합계가 조용히 틀어집니다. 윈도 함수는 행을 유지한 채 순위·이전 값·누적합을 붙입니다. 이 강의는 **조인 → 카디널리티 확인 → 집계 → 윈도** 순서로 리포트 쿼리를 만드는 법을 다룹니다.

## 핵심 개념 1: 조인의 종류와 행 보존

| 조인 | 결과 | 쓰는 곳 |
|---|---|---|
| INNER JOIN | 양쪽에 일치하는 행만 | 관계가 반드시 있을 때 |
| LEFT JOIN | 왼쪽 행은 모두, 오른쪽은 일치하면 채움 | 없는 값도 보고 싶을 때 |
| RIGHT JOIN | 오른쪽 행은 모두 | LEFT의 반대(가독성 위해 LEFT로 바꾸는 경우 많음) |
| FULL OUTER JOIN | 양쪽 모두 보존 | 양쪽 누락을 모두 볼 때 |
| CROSS JOIN | 모든 조합 | 달력·조합 생성 |
| SEMI JOIN | 왼쪽 행 중 오른쪽에 존재하는 것 | `EXISTS` |
| ANTI JOIN | 왼쪽 행 중 오른쪽에 없는 것 | `NOT EXISTS` |

```sql
-- 주문과 화주 이름
SELECT o.order_id, c.name, o.total_cents
FROM orders AS o
JOIN customers AS c ON c.id = o.customer_id;

-- 주문이 한 번도 없는 고객 (ANTI)
SELECT c.*
FROM customers AS c
WHERE NOT EXISTS (
  SELECT 1 FROM orders AS o WHERE o.customer_id = c.id
);
```

- `LEFT JOIN`에서 오른쪽 조건을 `WHERE`에 쓰면 일치하지 않는 행이 걸러져 **INNER JOIN처럼** 됩니다. 조건은 `ON`에 두거나 `IS NULL`을 함께 씁니다.
- 조인 키에 `NULL`이 있으면 `NULL = NULL`이 unknown이라 매칭되지 않습니다. `NULL`을 포함하려면 `IS NOT DISTINCT FROM` 같은 연산을 씁니다.
- `CROSS JOIN`은 행 수가 곱으로 늘어납니다. 달력 만들 때는 의도적으로 쓰지만, 실수로 쓰면 폭발합니다.

```mermaid
flowchart LR
    A["orders"] -->|"INNER: 일치하는 행"| B["customers"]
    A -->|"LEFT: 모든 주문 + 일치 고객"| C["customers"]
    D["customers"] -->|"ANTI: 주문 없는 고객"| E["orders"]
```

## 핵심 개념 2: 카디널리티와 팬아웃

조인은 관계의 카디널리티에 따라 행을 늘립니다.

- **1:1**: 한 행이 한 행과 매칭. 행 수가 유지됩니다.
- **1:N**: 한 부모가 여러 자식과 매칭. 부모 행이 자식 수만큼 반복됩니다.
- **M:N**: 중간 테이블을 통해 양쪽이 여러 번 반복됩니다.

주문(`orders`) 1건에 품목(`order_items`) 3건이 있으면, 조인 결과에서 주문 행은 3번 나옵니다. 여기서 `SUM(orders.total_cents)`를 하면 주문 금액이 3배가 됩니다.

```sql
-- 잘못된 예: 주문 금액이 품목 수만큼 중복
SELECT o.order_id, SUM(o.total_cents) AS wrong_total
FROM orders AS o
JOIN order_items AS i ON i.order_id = o.order_id
GROUP BY o.order_id;

-- 올바른 예 1: 주문 금액은 orders에서만 집계
SELECT order_id, SUM(total_cents) AS total
FROM orders
GROUP BY order_id;

-- 올바른 예 2: 품목 합계를 먼저 구한 뒤 조인
WITH item_totals AS (
  SELECT order_id, SUM(qty * price_cents) AS item_total
  FROM order_items
  GROUP BY order_id
)
SELECT o.order_id, o.total_cents, i.item_total
FROM orders AS o
LEFT JOIN item_totals AS i ON i.order_id = o.order_id;
```

> [!WARNING]
> 조인 후 집계하기 전에 **"이 조인이 행을 늘리는가?"** 를 먼저 확인합니다. `COUNT(*)`가 예상보다 크면 팬아웃을 의심합니다. `COUNT(DISTINCT o.order_id)`로 주문 수를 따로 세어 보는 것도 방법입니다.

## 핵심 개념 3: GROUP BY와 집계 함수

집계는 행을 그룹으로 줄입니다.

```sql
SELECT c.region,
       COUNT(*) AS orders,
       COUNT(DISTINCT o.customer_id) AS customers,
       SUM(o.total_cents) AS revenue,
       AVG(o.total_cents) AS avg_order
FROM orders AS o
JOIN customers AS c ON c.id = o.customer_id
WHERE o.status = 'PAID'
GROUP BY c.region
HAVING SUM(o.total_cents) >= 1000000
ORDER BY revenue DESC;
```

- `WHERE`는 그룹 전 행 조건, `HAVING`은 그룹 후 조건입니다.
- `COUNT(*)`는 행 수, `COUNT(col)`은 `col`이 NULL이 아닌 행 수입니다.
- `SUM`·`AVG`는 NULL을 무시합니다. `AVG`의 분모가 달라질 수 있으니 `COALESCE`와 의미를 확인합니다.
- `GROUP BY`에 없는 열을 SELECT하면 DB에 따라 오류가 나거나 임의 값을 고릅니다. 표준 SQL은 오류입니다.
- `FILTER (WHERE ...)`로 조건부 집계를 할 수 있습니다(PostgreSQL 등).

```sql
SELECT c.region,
       COUNT(*) FILTER (WHERE o.status = 'PAID') AS paid_orders,
       COUNT(*) FILTER (WHERE o.status = 'CANCELLED') AS cancelled_orders
FROM orders AS o
JOIN customers AS c ON c.id = o.customer_id
GROUP BY c.region;
```

`ROLLUP`·`CUBE`·`GROUPING SETS`는 소계·총계를 한 번에 만들 때 씁니다.

```sql
SELECT c.region, o.status, SUM(o.total_cents) AS revenue
FROM orders AS o
JOIN customers AS c ON c.id = o.customer_id
GROUP BY ROLLUP (c.region, o.status)
ORDER BY c.region NULLS LAST, o.status NULLS LAST;
```

## 핵심 개념 4: 서브쿼리·CTE·조인 선택

같은 결과를 여러 방식으로 쓸 수 있습니다. 기준은 **의미와 가독성, 성능**입니다.

- **스칼라 서브쿼리**: SELECT 절에서 단일 값을 계산합니다. 행마다 실행될 수 있어 큰 테이블에서 느릴 수 있습니다.
- **IN 서브쿼리**: 값 목록과 비교합니다. 서브쿼리에 NULL이 있으면 `NOT IN`이 위험합니다.
- **EXISTS/NOT EXISTS**: 존재 여부만 확인합니다. NULL에 안전하고, 세미/안티 조인에 적합합니다.
- **조인**: 여러 열을 함께 가져오거나 집계에 참여시킬 때.
- **CTE(`WITH`)**: 긴 쿼리를 단계로 나눠 읽기 쉽게 합니다. PostgreSQL 12+는 한 번만 참조하는 CTE를 인라인 최적화합니다.

```sql
-- 주문이 한 번도 없는 고객: NOT IN 은 NULL 에 취약
SELECT c.*
FROM customers AS c
WHERE NOT EXISTS (
  SELECT 1 FROM orders AS o WHERE o.customer_id = c.id
);
```

리포트 쿼리는 CTE로 단계를 나누면 디버깅이 쉽습니다.

```sql
WITH paid AS (
  SELECT * FROM orders WHERE status = 'PAID'
),
by_region AS (
  SELECT c.region, SUM(p.total_cents) AS revenue
  FROM paid AS p
  JOIN customers AS c ON c.id = p.customer_id
  GROUP BY c.region
)
SELECT * FROM by_region ORDER BY revenue DESC;
```

## 핵심 개념 5: 윈도 함수

윈도 함수는 행을 유지한 채 그룹·순서에 따른 계산을 붙입니다.

```sql
SELECT order_id,
       customer_id,
       total_cents,
       ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY total_cents DESC) AS rn,
       RANK()       OVER (PARTITION BY customer_id ORDER BY total_cents DESC) AS rnk,
       DENSE_RANK() OVER (PARTITION BY customer_id ORDER BY total_cents DESC) AS dense_rnk,
       LAG(total_cents) OVER (PARTITION BY customer_id ORDER BY ordered_at) AS prev_amount,
       SUM(total_cents) OVER (PARTITION BY customer_id ORDER BY ordered_at) AS running_total
FROM orders
WHERE status = 'PAID';
```

- `PARTITION BY`는 그룹, `ORDER BY`는 창 안의 순서입니다.
- `ROW_NUMBER`는 동점에도 1,2,3, `RANK`는 동점이면 1,1,3, `DENSE_RANK`는 1,1,2입니다.
- `LAG`/`LEAD`는 이전/다음 행 값을 가져옵니다.
- `SUM() OVER (ORDER BY ...)`는 누적합입니다. 기본 프레임은 `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`입니다.
- `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW`로 이동 평균을 만들 수 있습니다.

그룹별 상위 N건은 윈도 함수를 CTE에 넣고 바깥에서 거릅니다.

```sql
WITH ranked AS (
  SELECT o.*,
         ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY total_cents DESC) AS rn
  FROM orders AS o
  WHERE status = 'PAID'
)
SELECT * FROM ranked WHERE rn <= 2;
```

> [!TIP]
> 윈도 함수는 `WHERE`보다 나중에 평가됩니다. "상위 2건"을 구하려면 윈도 함수를 서브쿼리/CTE에서 계산한 뒤 바깥에서 `rn <= 2`로 거릅니다. 같은 SELECT의 WHERE에 `rn`을 쓰면 오류입니다.

이동 평균은 프레임을 명시합니다.

```sql
SELECT day,
       amount,
       AVG(amount) OVER (
         ORDER BY day
         ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
       ) AS moving_avg_7d
FROM daily_sales;
```

`ROWS`는 행 기준, `RANGE`는 값 기준입니다. `ORDER BY`가 같은 값일 때 `RANGE`는 동점을 함께 포함하므로 결과가 달라질 수 있습니다. 빈 날을 포함한 달력은 `CROSS JOIN`/재귀 CTE로 날짜를 만든 뒤 `LEFT JOIN`합니다.

## 핵심 개념 6: 조인 알고리즘과 실행 계획

같은 조인도 DB는 여러 알고리즘으로 실행합니다.

- **중첩 루프 조인(Nested Loop)**: 바깥 행마다 안쪽에서 인덱스로 찾습니다. 바깥 행이 적고 안쪽에 인덱스가 있을 때 유리합니다.
- **해시 조인(Hash Join)**: 작은 쪽으로 해시 테이블을 만들고 큰 쪽을 훑습니다. 등가 조인과 큰 테이블에 유리하지만 메모리를 씁니다.
- **머지 조인(Merge Join)**: 양쪽을 조인 키로 정렬한 뒤 병합합니다. 정렬된 인덱스가 있거나 대량 정렬이 필요할 때 유리합니다.

옵티마이저는 통계·인덱스·비용으로 알고리즘과 순서를 고릅니다. `EXPLAIN`에서 다음을 봅니다.

- 어떤 테이블을 먼저 읽는가(바깥/안쪽).
- 조인 알고리즘이 무엇인가.
- 인덱스를 타는가, 정렬·해시에 임시 공간을 쓰는가.
- 예상 행 수와 실제 행 수가 크게 다른가(통계 문제).

조인 키에 인덱스가 없으면 해시·머지로 정렬하거나 중첩 루프가 전체 스캔을 반복할 수 있습니다. 반대로 인덱스가 많으면 쓰기 비용이 늘어납니다. 실행 계획과 실제 지연을 함께 보고 인덱스를 설계합니다.

## 실무에서는

**리포트 쿼리는 합계 검증부터.** 원본 주문 수·금액과 리포트의 합계를 비교합니다. 조인 후 합계가 커지면 팬아웃을 의심합니다.

**조인 전에 집계할 수 있는지 봅니다.** 1:N 조인에서 부모 금액을 합산해야 한다면, 자식 집계를 먼저 CTE로 만든 뒤 조인합니다.

**`COUNT(*)`와 `COUNT(DISTINCT key)`를 함께 봅니다.** 행 수와 실제 업무 단위 수가 다르면 조인 카디널리티를 확인합니다.

**EXPLAIN으로 조인 순서·인덱스를 확인합니다.** 작은 테이블은 해시 조인, 정렬된 대량 데이터는 머지 조인, 인덱스가 있으면 중첩 루프가 유리할 수 있습니다. 통계가 오래되면 옵티마이저가 잘못 고릅니다.

**시간대와 경계를 명시합니다.** `BETWEEN`은 날짜·시간 경계에서 inclusive라서 하루를 중복할 수 있습니다. `>= start AND < next_day`를 선호합니다.

리포트 배포 전에는 다음을 확인합니다.

| 항목 | 확인할 것 |
|---|---|
| 행 수 | 조인 후 `COUNT(*)`가 예상과 같은가? |
| 업무 단위 | `COUNT(DISTINCT 주문키)`가 원본과 같은가? |
| 합계 | 리포트 합계 = 원본 합계인가? |
| NULL | LEFT JOIN·NOT IN에서 NULL이 의도대로 처리됐는가? |
| 경계 | 날짜 `BETWEEN` 대신 `>=`/`<`를 썼는가? |
| 정렬 | 상위 N에 명시적 `ORDER BY`가 있는가? |
| 계획 | 조인 알고리즘·인덱스·임시 정렬이 예상과 맞는가? |

**흔한 실수**를 정리합니다.

- 1:N 조인 후 부모 금액을 SUM합니다.
- `LEFT JOIN` 조건을 `WHERE`에 넣어 INNER로 만듭니다.
- `NOT IN`에 NULL이 섞입니다.
- `GROUP BY` 없이 비집계 열을 SELECT합니다.
- 윈도 함수 결과를 같은 SELECT의 WHERE에서 거릅니다.
- `ORDER BY` 없는 `LIMIT`으로 "상위"를 뽑습니다.
- 날짜 `BETWEEN`으로 경계를 중복합니다.

## 정리

- 조인은 행 보존·확장을 결정합니다. INNER/LEFT/FULL/CROSS/SEMI/ANTI의 의미와 NULL 동작을 구분합니다.
- 1:N 조인은 부모 행을 반복시키므로, 부모 금액을 조인 후 SUM하면 팬아웃으로 틀어집니다. 자식 집계를 먼저 하거나 별도로 집계합니다.
- GROUP BY·HAVING·FILTER·ROLLUP으로 그룹 집계와 소계를 만들고, COUNT(*)·COUNT(col)·AVG의 NULL 의미를 확인합니다.
- 서브쿼리·CTE·조인·EXISTS는 의미와 가독성, 성능을 함께 보고 고릅니다. NOT IN은 NULL에 취약합니다.
- 윈도 함수는 행을 유지한 채 순위·이전 값·누적합을 계산합니다. 상위 N은 CTE에서 계산한 뒤 바깥에서 거릅니다. 프레임(`ROWS`/`RANGE`)과 동점 처리도 결과를 바꿉니다.

## 다음 강의 예고

다음 강의 [모델링과 정규화](/courses/cs-db/01-relational/04-modeling-normalization)에서는 ER 모델과 함수 종속성, 1NF~BCNF, 갱신·삽입·삭제 이상, 반정규화 판단과 스키마 진화를 다룹니다. 이번 강의의 조인·집계가 왜 스키마 설계에 영향을 받는지 이어집니다.

## 더 읽을거리

- [PostgreSQL — Joins](https://www.postgresql.org/docs/current/queries-table-expressions.html#QUERIES-JOIN)
- [PostgreSQL — Window Functions](https://www.postgresql.org/docs/current/tutorial-window.html)
- [Use The Index, Luke — Join](https://use-the-index-luke.com/sql/join)
