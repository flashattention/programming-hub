---
title: "윈도 함수와 CTE"
summary: "WITH(CTE)로 긴 쿼리를 이름 붙인 단계로 나누고, 윈도 함수(ROW_NUMBER·RANK·LAG·LEAD·누적 SUM)로 행을 줄이지 않은 채 순위·이전 값·누적합을 계산합니다. 재귀 CTE 로 빈 날짜까지 채운 달력을 만들어, 배송 이력 테이블에서 운영팀이 매주 보는 리포트 쿼리를 완성합니다."
duration: 65
level: 중급
tags: [sql, window-function, cte, recursive, row_number, lag, 리포트]
requiresKey: false
objectives:
  - WITH 로 쿼리를 단계별로 나누고, 중간 단계를 들여다보며 디버깅할 수 있다
  - PARTITION BY 와 ORDER BY 가 들어간 OVER 절이 어떤 행 묶음을 보는지 설명할 수 있다
  - ROW_NUMBER 로 "그룹별 최신 1건·상위 N건"을 뽑고, RANK·DENSE_RANK 와 동점 처리 차이를 구분할 수 있다
  - LAG·LEAD 로 이벤트 사이의 시간을, SUM() OVER (ORDER BY …) 로 누적합을 계산할 수 있다
  - 재귀 CTE 로 날짜 달력과 계층 구조를 만들고, 빈 날도 0 으로 나오는 리포트를 쓸 수 있다
---

## 왜 필요한가요?

한빛물류의 배송 상태는 `shipment_events` 테이블에 **이력** 으로 쌓입니다. 배송 건 하나가 접수(RECEIVED) → 피킹(PICKED) → 출고(SHIPPED) → 배송 출발(OUT_FOR_DELIVERY) → 완료(DELIVERED)로 바뀔 때마다 한 행씩 늘어납니다. 실패하면 FAILED 가 찍히고, 다음 날 다시 OUT_FOR_DELIVERY 가 찍힙니다.

CS 상담원이 가장 자주 받는 질문은 "제 물건 지금 어디 있어요?"입니다. 답하려면 **배송 건마다 가장 최근 이벤트 한 행** 을 골라야 합니다. 운영팀장은 또 이렇게 묻습니다.

> "실패 나고 재배송까지 보통 몇 시간 걸려요? 화주별로 큰 주문 두 건씩만 뽑아 주세요. 일별 매출이랑 누적도요. 아, 주문 없던 날도 0으로 표에 나와야 해요. 빈칸이 있으면 사장님이 물어보세요."

지난 강의의 GROUP BY 는 그룹마다 **한 행으로 줄여** 버립니다. 그래서 "그룹 안에서 몇 번째인가", "바로 앞 행과 얼마나 차이 나는가", "처음부터 지금까지 합이 얼마인가"처럼 **행을 유지한 채 이웃 행을 봐야 하는 질문** 에는 답하기 어렵습니다. 이것이 **윈도 함수(window function)** 의 영역입니다. 그리고 이런 쿼리는 길어지기 마련이라, 단계를 나눠 읽기 쉽게 만드는 **CTE(Common Table Expression, `WITH`)** 가 함께 쓰입니다. 둘 다 PostgreSQL·SQLite·DuckDB·BigQuery·Snowflake 에서 같은 문법으로 동작하는, 실무 리포트 SQL 의 핵심 도구입니다.

## 핵심 개념 1: WITH(CTE) — 쿼리에 단계 이름 붙이기

지난 강의에서 팬아웃을 피하려고 FROM 안에 하위 쿼리를 넣었습니다. 하위 쿼리가 두세 개 겹치면 안쪽부터 바깥으로 읽어야 해서 금방 읽기 어려워집니다. `WITH` 는 하위 쿼리에 이름을 붙여 **위에서 아래로** 읽히게 합니다.

```sql
WITH ship_count AS (            -- 단계 1: 주문별 배송 건수
    SELECT order_id, COUNT(*) AS n FROM shipments GROUP BY order_id
),
confirmed AS (                  -- 단계 2: 확정 주문만
    SELECT order_id, region, amount FROM orders WHERE status = 'CONFIRMED'
)
SELECT c.region, SUM(c.amount) AS total_amount, SUM(sc.n) AS shipment_count
FROM confirmed AS c
JOIN ship_count AS sc ON sc.order_id = c.order_id
GROUP BY c.region;
```

- `WITH 이름 AS (쿼리)` 를 쉼표로 이어 여러 단계를 만들고, 뒤 단계는 앞 단계를 테이블처럼 씁니다.
- CTE 는 그 쿼리 한 번 안에서만 존재합니다. 테이블을 만드는 것이 아닙니다.
- **디버깅이 쉬워집니다.** 결과가 이상하면 마지막 SELECT 만 `SELECT * FROM ship_count` 로 바꿔 중간 단계를 확인합니다. 파이프라인을 한 단계씩 쌓으며 `| head` 로 확인하던 셸 습관과 같습니다.

> [!TIP]
> 성능 면에서 CTE 와 하위 쿼리는 대부분 같습니다. PostgreSQL 12 이후로는 한 번만 참조되는 CTE 를 옵티마이저가 하위 쿼리처럼 펼쳐서 최적화합니다(한 번만 계산해 두게 강제하려면 `AS MATERIALIZED`, 반대로 펼치게 하려면 `AS NOT MATERIALIZED` 를 씁니다). 그러니 성능 걱정보다 **읽기 쉬운 쪽** 을 고르세요. 리포트 쿼리는 쓰는 시간보다 남이 읽고 고치는 시간이 훨씬 깁니다.

▶ 오른쪽 IDE의 `examples/01_cte.sql` 을 실행해 보세요. 같은 결과를 하위 쿼리와 CTE 로 쓴 1번과 2번을 비교하고, 3번에서 앞 단계 결과를 두 번 재사용해 비중(%)을 구하는 방식을 보세요.

## 핵심 개념 2: 윈도 함수의 구조 — OVER, PARTITION BY, ORDER BY

윈도 함수는 `함수() OVER (…)` 모양입니다. OVER 안이 "이 행을 계산할 때 어떤 행들을 볼지(창, window)"를 정합니다.

```sql
SELECT order_id, shipper_id, amount,
       SUM(amount) OVER (PARTITION BY shipper_id) AS shipper_total
FROM orders;
```

GROUP BY 였다면 화주당 한 행으로 줄었겠지만, 윈도 함수는 **주문 행을 모두 그대로 두고** 각 행 옆에 "그 행이 속한 화주의 합계"를 붙입니다. 그래서 `amount / shipper_total` 처럼 개별 값과 그룹 값을 한 행에서 비교할 수 있습니다.

```mermaid
flowchart LR
    subgraph P1["PARTITION shipper_id = 1"]
        direction TB
        A1["HB-5002 237,000 → rn 1"]
        A2["HB-5004 134,000 → rn 2"]
        A3["HB-5037 111,000 → rn 3"]
    end
    subgraph P2["PARTITION shipper_id = 3"]
        direction TB
        B1["HB-5040 2,670,000 → rn 1"]
        B2["HB-5036 1,350,000 → rn 2"]
        B3["HB-5001 1,050,000 → rn 3"]
    end
    P1 ~~~ P2
```

| OVER 안의 요소 | 뜻 | 없으면 |
|---|---|---|
| `PARTITION BY 열` | 이 열이 같은 행끼리 따로 계산 (그룹마다 새로 시작) | 전체를 하나의 창으로 |
| `ORDER BY 열` | 창 안의 순서. 순위·LAG·누적합에 필요 | 순서 없음 (합계는 창 전체) |
| `ROWS BETWEEN …` | 창의 범위(프레임)를 직접 지정 | ORDER BY 가 있으면 "처음부터 현재 행까지" |

윈도 함수는 SELECT 단계에서 계산됩니다. 즉 **WHERE·GROUP BY 가 끝난 뒤** 입니다. 그래서 두 가지가 따라옵니다.

1. WHERE 에서 윈도 함수 결과를 쓸 수 없습니다. `WHERE ROW_NUMBER() OVER (…) = 1` 은 오류입니다. CTE 로 한 번 감싼 뒤 바깥에서 거릅니다.
2. WHERE 로 먼저 거른 행만 창에 들어갑니다. 취소 주문을 빼고 순위를 매기려면 WHERE 에서 빼면 되고, 반대로 "다음 이벤트"를 봐야 하는데 WHERE 로 실패 이벤트만 남기면 다음 이벤트가 창에서 사라져 버립니다(이번 과제의 함정입니다).

## 핵심 개념 3: 순위 함수 — ROW_NUMBER, RANK, DENSE_RANK

"배송 건마다 최신 상태"는 실무에서 가장 많이 쓰는 윈도 패턴입니다. **그룹별 최신 1건(또는 상위 N건)** 이라고 부릅니다.

```sql
WITH ranked AS (
    SELECT shipment_id, status, event_at,
           ROW_NUMBER() OVER (PARTITION BY shipment_id ORDER BY event_at DESC) AS rn
    FROM shipment_events
)
SELECT shipment_id, status AS last_status, event_at AS last_event_at
FROM ranked
WHERE rn = 1;
```

배송 건(PARTITION)마다 최신순(ORDER BY … DESC)으로 1, 2, 3… 번호를 매기고, 바깥에서 1번만 남깁니다. `rn <= 2` 로 바꾸면 그룹별 상위 2건이 됩니다. 이 패턴 하나로 "고객별 마지막 주문", "기사별 가장 최근 실패", "SKU 별 최신 재고 스냅숏"을 모두 풉니다.

세 순위 함수는 **동점** 을 다르게 다룹니다. 금액이 36,000 원인 주문이 두 건, 30,000 원이 네 건일 때입니다.

| amount | ROW_NUMBER | RANK | DENSE_RANK |
|---|---|---|---|
| 36,000 | 1 | 1 | 1 |
| 36,000 | 2 | 1 | 1 |
| 34,000 | 3 | 3 | 2 |
| 31,500 | 4 | 4 | 3 |
| 30,000 | 5 | 5 | 4 |

- `ROW_NUMBER` 는 동점이어도 무조건 다른 번호를 줍니다. 동점끼리의 순서는 **정해지지 않으므로**, 결과를 재현하려면 `ORDER BY amount DESC, order_id` 처럼 동점을 가를 기준을 더합니다. "최신 1건"처럼 정확히 하나만 골라야 할 때 씁니다.
- `RANK` 는 동점에 같은 번호를 주고 다음 번호를 건너뜁니다(1, 1, 3). 운동 경기 순위와 같습니다.
- `DENSE_RANK` 는 건너뛰지 않습니다(1, 1, 2). "상위 3개 금액대"처럼 값의 단계를 셀 때 씁니다.

> [!WARNING]
> "최신 이벤트"를 고를 때 같은 배송 건에 시각이 똑같은 이벤트가 두 개 있으면, ROW_NUMBER 는 실행할 때마다 다른 행을 고를 수 있습니다. 실제 고객 데이터에서는 초 단위 타임스탬프가 겹치는 일이 흔합니다. `ORDER BY event_at DESC, event_id DESC` 처럼 유일한 열을 두 번째 기준으로 넣어 결과를 고정합니다.

## 핵심 개념 4: LAG·LEAD 와 누적합

**`LAG(열)`** 은 창 안에서 바로 앞 행의 값, **`LEAD(열)`** 은 바로 다음 행의 값입니다. 이력 데이터에서 "상태가 바뀌는 데 걸린 시간"을 구할 때 씁니다.

```sql
SELECT shipment_id, status, event_at,
       LAG(status) OVER w AS prev_status,
       CAST(ROUND((julianday(event_at) - julianday(LAG(event_at) OVER w)) * 24 * 60) AS INTEGER)
         AS minutes_since_prev
FROM shipment_events
WINDOW w AS (PARTITION BY shipment_id ORDER BY event_at);
```

- `WINDOW w AS (…)` 는 같은 OVER 절을 여러 번 쓸 때 이름을 붙이는 문법입니다(PostgreSQL·SQLite·DuckDB 지원).
- 첫 행에는 앞 행이 없으므로 LAG 는 NULL 입니다. `LAG(열, 1, 기본값)` 으로 기본값을 줄 수 있습니다.
- SQLite 의 `julianday()` 는 시각을 "일" 단위 실수로 바꿉니다. 두 값의 차에 24 × 60 을 곱하면 분입니다. PostgreSQL 에서는 `EXTRACT(EPOCH FROM (b - a)) / 60` 처럼 타임스탬프끼리 빼서 구합니다.

**누적합** 은 `SUM() OVER (ORDER BY …)` 입니다. OVER 에 ORDER BY 가 들어가면 창이 "처음부터 현재 행까지"로 바뀌기 때문입니다.

```sql
WITH daily AS (
    SELECT order_date, SUM(amount) AS daily_amount
    FROM orders WHERE status = 'CONFIRMED'
    GROUP BY order_date
)
SELECT order_date, daily_amount,
       SUM(daily_amount) OVER (ORDER BY order_date) AS running_amount
FROM daily;
```

집계(GROUP BY)를 먼저 CTE 에서 하고, 그 결과 위에 윈도 함수를 얹는 2단 구조가 리포트 쿼리의 전형입니다. 이동 평균은 `AVG(…) OVER (ORDER BY order_date ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)` 처럼 프레임을 지정합니다. 이때 `ROWS` 는 "행 3개"이지 "3일"이 아니라는 점을 기억하세요. 중간에 주문이 없는 날이 빠져 있으면 3행이 4일이나 5일에 걸칠 수 있습니다. 그래서 다음 개념인 달력이 필요합니다.

> [!CAUTION]
> **시간대 함정.** 한빛물류의 시각은 `2026-04-15T06:06:59+09:00` 처럼 한국 시간(+09:00)으로 저장되어 있습니다. SQLite 의 `date(event_at)` 는 이 값을 **UTC 로 바꾼 뒤** 날짜를 자르므로 `2026-04-14` 가 나옵니다. 새벽 6~9시 이벤트가 모두 전날로 집계됩니다. 한국 날짜가 필요하면 `substr(event_at, 1, 10)` 으로 앞 10글자를 자르거나 `date(event_at, '+9 hours')` 처럼 보정합니다. PostgreSQL 에서는 `(event_at AT TIME ZONE 'Asia/Seoul')::date` 처럼 시간대를 명시합니다. "일별 집계"를 만들 때는 **어느 시간대의 하루인지** 를 반드시 정하고 시작합니다.

▶ 오른쪽 IDE의 `examples/02_window.sql` 을 실행해 보세요. 3번의 "배송 건별 최신 상태", 4번의 동점 처리 차이, 5번에서 실패 후 재출발까지 걸린 시간(1,214분), 7번의 시간대 함정을 차례로 확인하세요.

## 핵심 개념 5: 재귀 CTE — 달력과 계층

**주문이 없던 날은 GROUP BY 결과에 아예 나오지 않습니다.** 데이터에 없는 날을 GROUP BY 가 만들어 낼 수는 없기 때문입니다. 한빛물류는 4/16 에 전산 장애로 주문을 받지 못했고 4/19 는 일요일인데, 일별 리포트에는 13, 14, 15, 17, 18일만 나옵니다. 차트로 그리면 4/15 다음이 바로 4/17 이 되어 장애가 보이지 않습니다.

해결책은 **날짜 목록(달력)을 먼저 만들고 그것을 왼쪽에 두고 LEFT JOIN** 하는 것입니다. 달력은 재귀 CTE 로 만듭니다.

```sql
WITH RECURSIVE calendar(day) AS (
    SELECT '2026-04-13'                                   -- ① 앵커: 시작 행
    UNION ALL
    SELECT date(day, '+1 day') FROM calendar              -- ② 재귀: 앞 행으로 다음 행을 만든다
    WHERE day < '2026-04-19'                              -- ③ 멈춤 조건
)
SELECT c.day, COUNT(o.order_id) AS orders, COALESCE(SUM(o.amount), 0) AS amount
FROM calendar AS c
LEFT JOIN orders AS o ON o.order_date = c.day AND o.status = 'CONFIRMED'
GROUP BY c.day;
```

```mermaid
flowchart LR
    A["① 앵커<br/>'2026-04-13'"] --> R["② 재귀 단계<br/>day + 1일"]
    R --> C{"③ day < '2026-04-19' ?"}
    C -->|"예: 새 행 추가"| R
    C -->|"아니오"| D["멈춤 → 7행 달력"]
    D --> J["LEFT JOIN orders<br/>빈 날은 0"]
```

재귀 CTE 는 앵커가 만든 행에서 출발해, 재귀 부분이 새 행을 더 이상 만들지 않을 때까지 반복합니다. **멈춤 조건을 빠뜨리면 무한 반복** 하므로 항상 WHERE 를 먼저 씁니다. LEFT JOIN 쪽은 지난 강의에서 배운 그대로입니다. 오른쪽(orders) 조건은 ON 에 두고, `COUNT(o.order_id)` 와 `COALESCE(SUM(…), 0)` 으로 빈 날을 0 으로 만듭니다.

PostgreSQL 에는 `generate_series('2026-04-13'::date, '2026-04-19', interval '1 day')` 라는 함수가 있어서 달력을 더 짧게 만들 수 있고, DuckDB 에도 같은 이름의 함수가 있습니다. SQLite 처럼 그런 함수가 없는 환경에서도 재귀 CTE 는 어디서나 동작합니다.

재귀 CTE 의 또 다른 쓰임은 **계층 구조** 입니다. 창고 → 구역 → 랙처럼 각 행이 부모를 가리키는(`parent_id`) 테이블에서 "부산센터 아래 모든 위치"를 찾을 때, 앵커는 최상위 행, 재귀 부분은 "방금 찾은 행을 부모로 가진 행"입니다. 조직도, 부품 구성표(BOM), 카테고리 트리가 모두 이 모양입니다.

▶ 오른쪽 IDE의 `examples/03_recursive.sql` 을 실행해 보세요. 3번에서 빠졌던 4/16 과 4/19 가 4번에서 0 으로 채워지는 것과, 5번의 창고 위치 트리를 확인하세요.

## 실무에서는

**리포트 쿼리는 CTE 단계마다 "한 가지 일"만 하게 짭니다.** 거르기 → 묶기 → 순위·누적 → 모양 맞추기 순서로 단계를 나누면, 숫자가 이상할 때 어느 단계에서 틀렸는지 바로 찾을 수 있습니다. 단계 이름은 `daily`, `ranked`, `calendar` 처럼 내용을 설명하는 말로 짓습니다.

**"최신 상태"는 이벤트 테이블에서 다시 계산할 수 있어야 합니다.** 한빛물류에는 `shipments.status` 라는 "현재 상태" 열도 있습니다. 레거시 시스템에서는 이 열이 이벤트와 어긋나는 경우가 흔합니다(이벤트는 들어왔는데 상태 갱신 배치가 실패한 경우 등). ROW_NUMBER 로 구한 최신 이벤트와 `shipments.status` 를 비교해 다른 건수를 세어 보는 쿼리는 데이터 품질 점검의 좋은 출발점입니다.

**빈 날, 빈 화주, 빈 기사를 채워서 보여 줍니다.** 경영진용 리포트에서 "없는 것"은 "0"보다 훨씬 많은 질문을 부릅니다. 달력·화주 목록·기사 목록을 왼쪽에 두는 습관을 들이세요.

**윈도 함수는 비싼 연산입니다.** PARTITION BY·ORDER BY 를 위해 정렬이 필요하므로, 수천만 행 이벤트 테이블 전체에 ROW_NUMBER 를 걸면 느립니다. 날짜 범위를 WHERE 로 먼저 좁히고, 필요하면 `(shipment_id, event_at)` 인덱스를 만듭니다. 인덱스는 다음 강의에서 다룹니다.

> [!TIP]
> 윈도 함수와 서브쿼리·조인의 관계, 옵티마이저가 이것을 어떻게 실행하는지는 CS 코스의 [조인·집계·윈도](/courses/cs-db/01-relational/03-joins-aggregation-windows) 에서 더 깊이 다룹니다.

## 실습 과제

`exercise.sql` 에는 월요일 아침 리포트에 들어갈 쿼리 다섯 개가 TODO 로 들어 있습니다. 배송 건별 최신 상태(ROW_NUMBER), 화주별 금액 상위 2건(PARTITION BY), 일별 매출과 누적(집계 뒤 윈도), 빈 날을 0 으로 채운 주간 달력(재귀 CTE), 실패 이벤트 뒤 다음 이벤트와 걸린 분(LEAD)입니다. 마지막 문제는 "실패 이벤트만 먼저 거르면 다음 이벤트가 사라진다"는 함정이 있으니, 윈도 함수가 WHERE 뒤에 계산된다는 점을 떠올리세요. 채점은 결과 표를 setup 데이터로 직접 계산한 정답과 비교합니다.

## 정리

- `WITH 이름 AS (…)` 는 쿼리를 위에서 아래로 읽히는 단계로 나눕니다. 디버깅할 때는 마지막 SELECT 를 바꿔 중간 단계를 봅니다.
- 윈도 함수 `함수() OVER (PARTITION BY … ORDER BY …)` 는 행을 줄이지 않고 이웃 행을 보며 계산합니다. WHERE 뒤, SELECT 단계에서 계산되므로 결과로 거르려면 CTE 로 감쌉니다.
- 그룹별 최신·상위 N건은 `ROW_NUMBER` + 바깥 `WHERE rn <= N`. 동점은 RANK(1,1,3)·DENSE_RANK(1,1,2)로 다르게 처리되고, ROW_NUMBER 의 동점 순서는 두 번째 기준으로 고정합니다.
- `LAG`·`LEAD` 는 앞뒤 행의 값, `SUM() OVER (ORDER BY …)` 는 누적합입니다. 시간대가 있는 시각을 날짜로 자를 때는 어느 시간대의 날짜인지 확인합니다.
- 재귀 CTE 는 앵커 + 재귀 + 멈춤 조건으로 달력과 계층을 만듭니다. 달력을 왼쪽에 두고 LEFT JOIN 하면 빈 날도 0 으로 나옵니다.

## 다음 강의 예고

지금까지는 이미 잘 설계된 테이블에 질문만 했습니다. 하지만 FDE 가 고객 현장에서 처음 만나는 것은 "품목1, 품목2, 품목3" 열이 달린 거대한 엑셀 같은 테이블과, 문서 없는 수백 개 테이블의 레거시 스키마입니다. 다음 강의 [데이터 모델링과 인덱스](/courses/fde/04-data-sql/04-modeling-indexes) 에서는 정규화로 테이블을 나누는 기준, 분석용 스타 스키마, 쿼리를 빠르게 하는 인덱스와 EXPLAIN, 그리고 처음 보는 고객 스키마를 읽는 순서를 배웁니다.
