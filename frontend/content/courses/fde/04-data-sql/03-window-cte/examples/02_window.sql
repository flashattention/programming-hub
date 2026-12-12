-- 예제 2: 윈도 함수 — 행을 줄이지 않고 "옆 행들"을 보며 계산하기

-- 1) GROUP BY 와 비교: GROUP BY 는 화주당 한 행, 윈도는 주문 행을 그대로 두고 화주 합계를 옆에 붙인다
SELECT order_id, shipper_id, amount,
       SUM(amount) OVER (PARTITION BY shipper_id) AS shipper_total
FROM orders
WHERE status = 'CONFIRMED'
ORDER BY shipper_id, order_id
LIMIT 8;

-- 2) ROW_NUMBER: 배송 건마다 이벤트에 최신순 번호를 매긴다 (1 = 가장 최근)
SELECT shipment_id, status, event_at,
       ROW_NUMBER() OVER (PARTITION BY shipment_id ORDER BY event_at DESC) AS rn
FROM shipment_events
WHERE shipment_id IN (7005, 7022)
ORDER BY shipment_id, rn;

-- 3) "그룹별 최신 1건" 패턴: 번호를 매긴 뒤 바깥에서 rn = 1 만 남긴다
--    (윈도 함수 결과는 WHERE 에서 바로 쓸 수 없으므로 CTE 로 한 번 감싼다)
WITH ranked AS (
    SELECT shipment_id, status, event_at,
           ROW_NUMBER() OVER (PARTITION BY shipment_id ORDER BY event_at DESC) AS rn
    FROM shipment_events
)
SELECT shipment_id, status AS last_status, event_at AS last_event_at
FROM ranked
WHERE rn = 1
ORDER BY shipment_id
LIMIT 8;

-- 4) RANK / DENSE_RANK / ROW_NUMBER 의 차이: 같은 금액(동점)을 어떻게 처리하나
SELECT order_id, amount,
       ROW_NUMBER() OVER (ORDER BY amount DESC) AS row_number,
       RANK()       OVER (ORDER BY amount DESC) AS rank,
       DENSE_RANK() OVER (ORDER BY amount DESC) AS dense_rank
FROM orders
WHERE amount BETWEEN 30000 AND 36000
ORDER BY amount DESC, order_id;

-- 5) LAG / LEAD: 이전·다음 행의 값. 상태가 바뀌는 데 걸린 시간(분)
SELECT shipment_id, status, event_at,
       LAG(status) OVER w AS prev_status,
       CAST(ROUND((julianday(event_at) - julianday(LAG(event_at) OVER w)) * 24 * 60) AS INTEGER) AS minutes_since_prev
FROM shipment_events
WHERE shipment_id = 7005
WINDOW w AS (PARTITION BY shipment_id ORDER BY event_at)
ORDER BY event_at;

-- 6) 누적합: ORDER BY 가 들어간 SUM() OVER 는 "처음부터 지금 행까지"의 합
WITH daily AS (
    SELECT order_date, SUM(amount) AS daily_amount
    FROM orders
    WHERE status = 'CONFIRMED'
    GROUP BY order_date
)
SELECT order_date, daily_amount,
       SUM(daily_amount) OVER (ORDER BY order_date) AS running_amount,
       ROUND(AVG(daily_amount) OVER (ORDER BY order_date ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)) AS avg_3rows
FROM daily
ORDER BY order_date;

-- 7) 시간대 함정: SQLite 의 date() 는 +09:00 을 UTC 로 바꾼 뒤 날짜를 자른다 → 새벽 이벤트가 전날이 된다
SELECT event_at,
       date(event_at)           AS date_utc_wrong,
       substr(event_at, 1, 10)  AS date_kst_right
FROM shipment_events
WHERE event_id IN (87, 120);
