---
title: "JOIN과 집계"
summary: "흩어진 테이블을 INNER JOIN·LEFT JOIN 으로 잇고, GROUP BY·HAVING 으로 묶어 세고 더해 화주별·기사별·지역별 리포트를 만듭니다. 조인 때문에 행이 복제되어 금액이 부풀어 오르는 팬아웃 문제를 직접 재현하고, 먼저 묶은 뒤 잇는 방법으로 바로잡습니다."
duration: 60
level: 초급
tags: [sql, join, group-by, having, 집계, 팬아웃]
requiresKey: false
objectives:
  - INNER JOIN 과 LEFT JOIN 의 차이를 설명하고, 짝이 없는 행을 남기거나 찾아내는(안티 조인) 쿼리를 쓸 수 있다
  - LEFT JOIN 에서 오른쪽 테이블 조건을 ON 과 WHERE 중 어디에 둘지 판단할 수 있다
  - GROUP BY 와 COUNT·SUM·AVG·COUNT(DISTINCT) 로 그룹별 지표를 만들고, WHERE 와 HAVING 을 구분해 쓸 수 있다
  - 1:N 조인에서 생기는 팬아웃을 행 수 비교로 발견하고, 먼저 집계한 뒤 조인하는 방식으로 고칠 수 있다
---

## 왜 필요한가요?

지난 강의에서는 `orders` 테이블 하나에 질문했습니다. 그런데 한빛물류 운영팀장의 다음 요청은 이렇습니다.

> "다음 주 화주 미팅 자료가 필요해요. 화주 **이름** 별 이번 주 매출, 배송 실패가 난 건은 어느 화주의 어느 기사님 건이었는지, 그리고 지역별 매출이랑 배송 건수도요."

화주 이름은 `shippers` 에, 매출은 `orders` 에, 배송 실패와 기사는 `shipments` 에, 기사 차량은 `drivers` 에 있습니다. 관계형 데이터베이스는 중복을 없애려고 데이터를 여러 테이블로 나눠 저장합니다. 그래서 질문에 답하려면 **나눈 것을 다시 잇는 일** 이 필요합니다. 이것이 **조인(JOIN)** 이고, 이어 붙인 결과를 화주별·지역별로 **묶어 세는 일** 이 **집계(aggregation)** 입니다.

이 두 가지가 실무 SQL 의 80% 입니다. 동시에, 초보자가 "틀린 숫자를 자신 있게 보고하는" 사고의 대부분도 여기서 납니다. 짝이 없는 화주가 조용히 사라지거나, 분할 배송된 주문의 금액이 두 번 더해지는 식입니다. 이 강의는 각 기능을 배우면서 그 함정까지 함께 다룹니다.

## 핵심 개념 1: INNER JOIN — 짝이 있는 행끼리 잇기

```sql
SELECT o.order_id, s.name AS shipper, o.amount
FROM orders AS o
JOIN shippers AS s ON s.shipper_id = o.shipper_id;
```

- `JOIN … ON 조건` 은 "왼쪽 테이블의 각 행에 대해, 조건이 맞는 오른쪽 행을 찾아 옆에 붙인다"는 뜻입니다. `JOIN` 은 `INNER JOIN` 의 줄임입니다.
- `AS o`, `AS s` 는 테이블 별칭입니다. 여러 테이블에 같은 이름의 열(`region` 은 orders 에도 shippers 에도 있습니다)이 있으므로 `o.region`, `s.region` 처럼 어느 테이블의 열인지 밝힙니다. 조인 쿼리에서는 모든 열에 별칭을 붙이는 습관을 들이면 나중에 열이 추가되어도 쿼리가 깨지지 않습니다.
- 조인 조건은 보통 **외래 키 = 기본 키** 입니다. `orders.shipper_id` 가 `shippers.shipper_id` 를 가리키니 둘을 같다고 놓습니다.

세 테이블 이상도 같은 방식으로 한 단계씩 이어 붙입니다.

```sql
SELECT sh.shipment_id, o.order_id, s.name AS shipper, sh.status
FROM shipments AS sh
JOIN orders   AS o ON o.order_id = sh.order_id       -- 배송 건 → 주문
JOIN shippers AS s ON s.shipper_id = o.shipper_id    -- 주문 → 화주
WHERE sh.status IN ('FAILED', 'RETURNED');
```

INNER JOIN 의 핵심 성질은 **짝이 없는 행은 결과에서 사라진다** 는 것입니다. 한빛물류에는 화주가 7곳 있지만, 이번 주 주문이 없는 미래문구와 새봄화장품은 `shippers JOIN orders` 결과에 나오지 않습니다. 오류도 경고도 없습니다. "화주별 매출" 표에서 두 화주가 사라진 채로 보고서가 나가면, 미팅에서 "저희 회사는 왜 없어요?"라는 질문을 받게 됩니다.

## 핵심 개념 2: LEFT JOIN — 한쪽을 모두 남기기

`LEFT JOIN` 은 **왼쪽 테이블의 모든 행을 남기고**, 오른쪽에 짝이 없으면 오른쪽 열을 NULL 로 채웁니다.

```mermaid
flowchart LR
    subgraph S["shippers (왼쪽)"]
        S1["대성상사"]
        S2["바다수산"]
        S6["미래문구"]
    end
    subgraph O["orders (오른쪽)"]
        O1["HB-5002 대성상사"]
        O2["HB-5006 바다수산"]
        O3["HB-5010 바다수산"]
    end
    S1 --- O1
    S2 --- O2
    S2 --- O3
    S6 -.-|"짝 없음 → NULL"| N["order_id = NULL"]
```

- INNER JOIN 결과: 대성상사 1행, 바다수산 2행. 미래문구는 사라집니다.
- LEFT JOIN 결과: 대성상사 1행, 바다수산 2행, 미래문구 1행(주문 열은 NULL).

이 성질을 이용하면 **"짝이 없는 것 찾기"(안티 조인, anti-join)** 도 됩니다. 실무에서 아주 자주 쓰는 패턴입니다. "주문이 없는 화주", "한 번도 배송을 맡지 않은 기사", "배송 건이 생성되지 않은 확정 주문"이 모두 이 모양입니다.

```sql
SELECT s.name
FROM shippers AS s
LEFT JOIN orders AS o ON o.shipper_id = s.shipper_id
WHERE o.order_id IS NULL;          -- 짝이 없어서 NULL 로 채워진 행만
```

같은 질문을 `NOT EXISTS` 로 쓸 수도 있습니다. 지난 강의에서 본 `NOT IN` 은 하위 쿼리 결과에 NULL 이 하나라도 있으면 0행이 되는 함정이 있지만, `NOT EXISTS` 와 `LEFT JOIN … IS NULL` 은 그런 문제가 없습니다.

```sql
SELECT d.driver_id FROM drivers AS d
WHERE NOT EXISTS (SELECT 1 FROM shipments AS sh WHERE sh.driver_id = d.driver_id);
```

**LEFT JOIN 의 가장 흔한 실수는 오른쪽 테이블의 조건을 WHERE 에 두는 것입니다.**

```sql
-- 의도: 모든 화주의 "확정" 주문 수 (주문 없는 화주는 0)
SELECT s.name, COUNT(o.order_id)
FROM shippers AS s
LEFT JOIN orders AS o ON o.shipper_id = s.shipper_id
WHERE o.status = 'CONFIRMED'        -- ❌ 주문 없는 화주의 o.status 는 NULL → 행이 버려진다
GROUP BY s.name;
```

조인이 끝난 뒤 WHERE 가 실행됩니다. 주문이 없는 화주 행은 `o.status` 가 NULL 이고, `NULL = 'CONFIRMED'` 는 참이 아니므로 걸러집니다. LEFT JOIN 을 쓴 의미가 사라져 INNER JOIN 과 같아집니다. 오른쪽 테이블의 조건은 **ON 에** 둡니다. ON 의 조건은 "어떤 행을 짝으로 붙일지"를 정할 뿐, 왼쪽 행을 지우지 않습니다.

```sql
LEFT JOIN orders AS o ON o.shipper_id = s.shipper_id AND o.status = 'CONFIRMED'   -- ✅
```

규칙으로 정리하면 이렇습니다. **왼쪽(남길 쪽) 테이블의 조건은 WHERE 에, 오른쪽(붙일 쪽) 테이블의 조건은 ON 에.**

> [!TIP]
> `RIGHT JOIN` 은 LEFT JOIN 의 좌우를 바꾼 것이고, `FULL OUTER JOIN` 은 양쪽을 모두 남깁니다. 실무에서는 테이블 순서를 바꿔 LEFT JOIN 으로 통일하는 편이 읽기 쉽습니다. FULL OUTER JOIN 은 두 시스템의 데이터를 대조할 때(WMS 에는 있는데 엑셀에는 없는 주문, 그 반대) 유용합니다.

▶ 오른쪽 IDE의 `examples/01_inner_left.sql` 을 실행해 보세요. 3번에서 INNER JOIN 이 화주 두 곳을 버리는 것을, 6번과 7번에서 같은 조건을 WHERE 와 ON 에 두었을 때 화주 수가 달라지는 것을 확인하세요.

## 핵심 개념 3: GROUP BY — 묶어서 세고 더하기

`GROUP BY` 는 같은 값을 가진 행을 하나의 그룹으로 묶고, 그룹마다 **집계 함수(aggregate function)** 로 한 줄을 만듭니다. 엑셀의 피벗 테이블, 셸의 `sort | uniq -c`, awk 의 `total[$4] += $7` 과 같은 일입니다.

```sql
SELECT region, COUNT(*) AS orders, SUM(amount) AS total
FROM orders
WHERE status = 'CONFIRMED'
GROUP BY region
ORDER BY total DESC;
```

| 함수 | 뜻 | NULL 처리 |
|---|---|---|
| `COUNT(*)` | 그룹의 행 수 | 모든 행을 센다 |
| `COUNT(열)` | NULL 이 아닌 값의 수 | NULL 제외 |
| `COUNT(DISTINCT 열)` | 서로 다른 값의 수 | NULL 제외 |
| `SUM(열)`, `AVG(열)` | 합계, 평균 | NULL 제외. 값이 전부 NULL 이면 결과도 NULL |
| `MIN(열)`, `MAX(열)` | 최솟값, 최댓값 | NULL 제외 |

**SELECT 에는 GROUP BY 에 적은 열과 집계 함수만 쓸 수 있습니다.** 화주별로 묶었는데 `region` 을 SELECT 하면, 한 화주의 주문이 여러 지역에 걸쳐 있으니 어느 지역을 보여 줄지 정할 수 없습니다. PostgreSQL 은 이 쿼리를 오류로 거부합니다. 그런데 **SQLite 와 예전 MySQL 은 오류 없이 아무 행의 값을 골라 줍니다.** 결과가 그럴듯해 보여서 더 위험합니다. SQLite 에서 연습할 때도 PostgreSQL 규칙을 지키세요.

LEFT JOIN 과 집계를 함께 쓸 때는 `COUNT(*)` 대신 **`COUNT(오른쪽 테이블의 열)`** 을 씁니다. 주문이 없는 화주도 LEFT JOIN 결과에는 NULL 로 채워진 한 행이 있으므로, `COUNT(*)` 는 1 을, `COUNT(o.order_id)` 는 0 을 냅니다. 마찬가지로 `SUM(o.amount)` 는 NULL 이 되므로 보고서에는 `COALESCE(SUM(o.amount), 0)` 으로 0 을 넣습니다.

비율을 구할 때는 정수 나눗셈을 조심합니다. SQLite 와 PostgreSQL 에서 `1 / 8` 은 0 입니다. `100.0 * 실패건수 / 전체건수` 처럼 실수를 한 번 섞어야 소수점이 남습니다. 조건부 건수는 `SUM(CASE WHEN status = 'FAILED' THEN 1 ELSE 0 END)` 로 셉니다. PostgreSQL 에서는 `COUNT(*) FILTER (WHERE status = 'FAILED')` 라는 더 읽기 쉬운 문법도 쓸 수 있습니다.

## 핵심 개념 4: WHERE 와 HAVING

둘 다 "거르기"지만 거르는 시점이 다릅니다.

```mermaid
flowchart LR
    A["FROM / JOIN<br/>테이블 잇기"] --> B["WHERE<br/>행 거르기"]
    B --> C["GROUP BY<br/>묶기"]
    C --> D["HAVING<br/>그룹 거르기"]
    D --> E["SELECT<br/>열·집계 계산"]
    E --> F["ORDER BY → LIMIT"]
```

- **WHERE** 는 묶기 전에 **행** 을 거릅니다. "배송 완료된 건만 세자" → `WHERE status = 'DELIVERED'`
- **HAVING** 은 묶은 뒤에 **그룹** 을 거릅니다. "완료가 5건 이상인 기사만 보자" → `HAVING COUNT(*) >= 5`

```sql
SELECT driver_id, COUNT(*) AS delivered
FROM shipments
WHERE status = 'DELIVERED'      -- 행: 완료된 배송 건만
GROUP BY driver_id
HAVING COUNT(*) >= 5            -- 그룹: 5건 이상인 기사만
ORDER BY delivered DESC;
```

집계 함수(`COUNT`, `SUM` …)가 들어간 조건은 WHERE 에 쓸 수 없습니다. WHERE 가 실행될 때는 아직 그룹이 없기 때문입니다. 반대로 집계와 관계없는 조건은 HAVING 이 아니라 WHERE 에 두는 것이 좋습니다. 일찍 거를수록 묶을 행이 줄어 빠릅니다.

▶ 오른쪽 IDE의 `examples/02_group_having.sql` 을 실행해 보세요. 6번의 기사별 실패·반품 비율 쿼리와, 7번에서 SQLite 가 GROUP BY 에 없는 열을 조용히 허용하는 모습을 확인하세요.

## 핵심 개념 5: 팬아웃 — 조인했더니 숫자가 부풀었다

이 강의에서 가장 중요한 함정입니다. 한빛물류는 가구처럼 큰 주문을 **두 번에 나눠 배송** 합니다. 그래서 주문 HB-5001 에는 배송 건이 2개(7001, 7002) 있습니다. 주문과 배송 건을 조인하면 어떻게 될까요?

| order_id | amount | shipment_id |
|---|---|---|
| HB-5001 | 1,050,000 | 7001 |
| HB-5001 | 1,050,000 | 7002 |

주문 행이 배송 건 수만큼 **복제** 됩니다. 이 상태에서 `SUM(o.amount)` 를 하면 HB-5001 의 금액이 두 번 더해집니다. 이것이 **팬아웃(fan-out)** 입니다. 1:N 관계에서 1쪽의 값이 N 번 반복되는 현상입니다.

실제로 확정 주문 금액 합계는 10,343,500 원인데, 배송 건과 조인한 뒤 더하면 11,963,500 원이 나옵니다. 분할 배송된 두 주문(HB-5001, HB-5028)의 금액이 한 번씩 더 들어간 것입니다. 지역별로 보면 광주와 대구의 매출만 부풀어 있어서, 전체만 봐서는 눈치채기도 어렵습니다.

팬아웃을 고치는 원칙은 하나입니다. **N 쪽을 먼저 1 쪽의 단위로 묶은 다음 조인한다.**

```sql
SELECT o.region,
       SUM(o.amount) AS total_amount,
       SUM(sc.n)     AS shipment_count
FROM orders AS o
JOIN (SELECT order_id, COUNT(*) AS n          -- 배송 건을 주문 단위로 먼저 묶는다
      FROM shipments GROUP BY order_id) AS sc
  ON sc.order_id = o.order_id                 -- 이제 주문 1 : 묶음 1
WHERE o.status = 'CONFIRMED'
GROUP BY o.region;
```

FROM 안에 들어간 괄호 쿼리를 **하위 쿼리(subquery)** 또는 파생 테이블이라고 부릅니다. 하위 쿼리의 결과는 주문당 한 행이므로 조인해도 주문 행이 복제되지 않습니다. 다음 강의에서 배울 `WITH`(CTE)를 쓰면 같은 일을 더 읽기 쉽게 쓸 수 있습니다.

몇 가지 덧붙입니다.

- **세는 것은 `COUNT(DISTINCT 키)` 로 막을 수 있지만, 더하는 것은 `SUM(DISTINCT)` 로 고칠 수 없습니다.** `SUM(DISTINCT amount)` 는 "서로 다른 금액 값"을 더하므로, 서로 다른 주문의 금액이 우연히 같으면(30,000 원짜리 주문이 여러 건) 그것까지 하나로 합쳐 버립니다. 이번 데이터에서는 10,008,500 원이라는 또 다른 틀린 숫자가 나옵니다.
- **N 쪽 테이블 두 개를 동시에 붙이면 곱셈으로 부풉니다.** 품목 2개, 배송 건 2개인 주문은 조인 결과가 2 × 2 = 4행이 됩니다. 주문·품목·배송을 한 번에 조인해 품목 금액과 배송 건수를 같이 내는 쿼리는 거의 항상 틀립니다. 각각 주문 단위로 묶은 뒤 붙입니다.
- **조인 전후의 행 수를 비교하는 습관이 가장 확실한 검사입니다.** 확정 주문은 37건인데 조인 뒤 39행이라면, 어딘가에 1:N 이 있다는 신호입니다.

```mermaid
flowchart TD
    Q["조인 쿼리를 썼다"] --> C{"조인 전후 행 수가 같은가?"}
    C -->|"같다"| OK["1:1 조인 — 합계를 믿어도 된다"]
    C -->|"늘었다"| F["1:N 팬아웃"]
    F --> W{"1쪽의 값을 SUM/AVG 하는가?"}
    W -->|"예"| FIX["N쪽을 먼저 GROUP BY 한 하위 쿼리로 바꿔 조인"]
    W -->|"아니오 (개수만)"| D["COUNT(DISTINCT 키) 로도 충분"]
```

▶ 오른쪽 IDE의 `examples/03_fanout.sql` 을 실행해 보세요. 2번에서 합계가 부풀고, 4번에서 광주·대구만 틀리고, 5번에서 바로잡히는 과정을 차례로 확인하세요. 7번의 "곱셈으로 부푸는" 경우도 눈여겨보세요.

## 실무에서는

**새 조인을 쓰면 키의 관계(1:1, 1:N, N:M)부터 확인합니다.** 고객 스키마 문서에는 관계가 적혀 있지 않은 경우가 많습니다. `SELECT order_id, COUNT(*) FROM shipments GROUP BY order_id HAVING COUNT(*) > 1` 처럼 조인 키가 중복되는지 직접 세어 봅니다. 문서에 "주문당 배송 1건"이라고 적혀 있어도 실제 데이터는 다를 수 있습니다.

**보고서 숫자는 원천 테이블의 숫자와 대조합니다.** 화주별 매출의 합이 `SELECT SUM(amount) FROM orders WHERE status = 'CONFIRMED'` 와 같은지, 지역별 배송 건수의 합이 `SELECT COUNT(*) FROM shipments` 와 맞는지 확인합니다. 어긋나면 팬아웃이거나 INNER JOIN 으로 사라진 행이 있는 것입니다. 이 대조 쿼리를 보고서 쿼리 옆에 같이 남겨 두면 다음 사람도 검증할 수 있습니다.

**"0" 도 정보입니다.** 고객 미팅 자료에서 주문이 없는 화주, 배송을 맡지 않은 기사가 빠지면 오히려 질문을 받습니다. 목록의 기준이 되는 테이블(화주 전체, 기사 전체)을 왼쪽에 두고 LEFT JOIN 하는 것이 기본입니다.

**조인 키의 타입과 표기를 확인합니다.** 레거시 시스템에서는 한쪽 테이블의 주문 ID 가 `'HB-5001'`, 다른 쪽이 `'HB-5001 '`(끝 공백)이거나 숫자 `5001` 인 일이 흔합니다. 조인 결과가 예상보다 훨씬 적다면 키 값을 몇 개 꺼내 눈으로 비교해 봅니다. 이런 정리는 이 모듈의 마지막 강의에서 다룹니다.

> [!TIP]
> 조인이 데이터베이스 안에서 어떻게 실행되는지(중첩 루프·해시·머지 조인), 서브쿼리와 조인 중 무엇이 빠른지는 CS 코스의 [조인·집계·윈도](/courses/cs-db/01-relational/03-joins-aggregation-windows) 와 [쿼리 처리와 옵티마이저](/courses/cs-db/02-internals/03-query-processing) 에서 다룹니다.

## 실습 과제

`exercise.sql` 에는 화주 미팅 자료에 들어갈 표 다섯 개가 TODO 로 들어 있습니다. 주문 없는 화주까지 포함한 화주별 매출(LEFT JOIN 과 ON), 실패·반품 배송 건 목록(세 테이블 조인), 완료 5건 이상 기사(HAVING), 지역별 매출과 배송 건수(팬아웃 주의), 품목이 3종류 이상인 주문(조인 + HAVING)입니다. 틀리면 채점 메시지가 "주문 없는 화주가 빠졌다", "광주·대구의 금액이 부풀었다"처럼 어떤 함정에 빠졌는지 알려 줍니다. 쿼리를 쓰기 전에 조인 전후 행 수를 한 번씩 세어 보세요.

## 정리

- `JOIN … ON` 은 키로 테이블을 잇습니다. INNER JOIN 은 짝 없는 행을 버리고, LEFT JOIN 은 왼쪽 행을 모두 남기고 짝이 없으면 NULL 로 채웁니다.
- `LEFT JOIN … WHERE 오른쪽.키 IS NULL` 과 `NOT EXISTS` 는 "짝이 없는 것"을 찾는 안티 조인입니다.
- LEFT JOIN 에서 오른쪽 테이블의 조건은 ON 에 둡니다. WHERE 에 두면 INNER JOIN 이 됩니다.
- `GROUP BY` 는 그룹마다 한 행을 만들고, SELECT 에는 묶은 열과 집계 함수만 씁니다. 행 조건은 WHERE, 그룹 조건은 HAVING 입니다.
- 1:N 조인은 1쪽 행을 복제합니다(팬아웃). N쪽을 먼저 묶은 뒤 조인하고, 조인 전후 행 수를 비교해 검증합니다.

## 다음 강의 예고

"배송 건마다 마지막 상태는?", "화주별 금액 상위 2건은?", "날짜별 누적 매출은?", "주문이 없던 날도 0으로 보여 주세요" 같은 질문은 GROUP BY 만으로는 답하기 어렵습니다. 다음 강의 [윈도 함수와 CTE](/courses/fde/04-data-sql/03-window-cte) 에서는 행을 줄이지 않고 순위·이전 값·누적합을 계산하는 윈도 함수와, 긴 쿼리를 단계별로 나눠 쓰는 WITH(CTE), 날짜 달력을 만드는 재귀 CTE 를 배웁니다.
