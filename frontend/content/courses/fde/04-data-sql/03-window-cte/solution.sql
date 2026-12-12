-- 정답: 배송 이력으로 운영 리포트 쿼리 만들기

-- TODO 1: 그룹별 최신 1건 = ROW_NUMBER + rn = 1
WITH ranked AS (
    SELECT shipment_id, status, event_at,
           ROW_NUMBER() OVER (PARTITION BY shipment_id ORDER BY event_at DESC) AS rn
    FROM shipment_events
)
SELECT shipment_id, status AS last_status, event_at AS last_event_at
FROM ranked
WHERE rn = 1
ORDER BY shipment_id;

-- TODO 2: 화주별(PARTITION BY) 금액 순위, 바깥에서 2위까지
WITH ranked AS (
    SELECT s.name AS shipper, o.order_id, o.amount,
           ROW_NUMBER() OVER (PARTITION BY o.shipper_id ORDER BY o.amount DESC) AS rnk
    FROM orders AS o
    JOIN shippers AS s ON s.shipper_id = o.shipper_id
    WHERE o.status = 'CONFIRMED'
)
SELECT shipper, order_id, amount, rnk
FROM ranked
WHERE rnk <= 2
ORDER BY shipper, rnk;

-- TODO 3: 일별로 먼저 묶고, 그 결과에 누적합 윈도
WITH daily AS (
    SELECT order_date, SUM(amount) AS daily_amount
    FROM orders
    WHERE status = 'CONFIRMED'
    GROUP BY order_date
)
SELECT order_date, daily_amount,
       SUM(daily_amount) OVER (ORDER BY order_date) AS running_amount
FROM daily
ORDER BY order_date;

-- TODO 4: 달력을 왼쪽에 두고 LEFT JOIN, 확정 조건은 ON 에
WITH RECURSIVE calendar(day) AS (
    SELECT '2026-04-13'
    UNION ALL
    SELECT date(day, '+1 day') FROM calendar WHERE day < '2026-04-19'
)
SELECT c.day,
       COUNT(o.order_id) AS orders,
       COALESCE(SUM(o.amount), 0) AS amount
FROM calendar AS c
LEFT JOIN orders AS o ON o.order_date = c.day AND o.status = 'CONFIRMED'
GROUP BY c.day
ORDER BY c.day;

-- TODO 5: 모든 이벤트에 LEAD 를 먼저 계산한 뒤, 바깥에서 FAILED 만 거른다
WITH timeline AS (
    SELECT shipment_id, status, event_at,
           LEAD(status)   OVER w AS next_status,
           LEAD(event_at) OVER w AS next_at
    FROM shipment_events
    WINDOW w AS (PARTITION BY shipment_id ORDER BY event_at)
)
SELECT shipment_id,
       event_at AS failed_at,
       next_status,
       CAST(ROUND((julianday(next_at) - julianday(event_at)) * 24 * 60) AS INTEGER) AS minutes_to_next
FROM timeline
WHERE status = 'FAILED'
ORDER BY shipment_id;
