-- 예제 1: WITH(CTE) — 긴 쿼리를 이름 붙인 단계로 나누기

-- 1) 하위 쿼리로 쓴 "지역별 매출과 배송 건수" (지난 강의의 팬아웃 해결 쿼리)
SELECT o.region, SUM(o.amount) AS total_amount, SUM(sc.n) AS shipment_count
FROM orders AS o
JOIN (SELECT order_id, COUNT(*) AS n FROM shipments GROUP BY order_id) AS sc
  ON sc.order_id = o.order_id
WHERE o.status = 'CONFIRMED'
GROUP BY o.region
ORDER BY total_amount DESC;

-- 2) 같은 쿼리를 CTE 로: 위에서 아래로 읽힌다
WITH ship_count AS (            -- 단계 1: 주문별 배송 건수
    SELECT order_id, COUNT(*) AS n
    FROM shipments
    GROUP BY order_id
),
confirmed AS (                  -- 단계 2: 확정 주문만
    SELECT order_id, region, amount
    FROM orders
    WHERE status = 'CONFIRMED'
)
SELECT c.region, SUM(c.amount) AS total_amount, SUM(sc.n) AS shipment_count
FROM confirmed AS c
JOIN ship_count AS sc ON sc.order_id = c.order_id
GROUP BY c.region
ORDER BY total_amount DESC;

-- 3) 앞 단계의 결과를 다음 단계에서 여러 번 재사용: 화주별 매출과 전체 대비 비중
WITH by_shipper AS (
    SELECT s.name AS shipper, SUM(o.amount) AS total
    FROM orders AS o
    JOIN shippers AS s ON s.shipper_id = o.shipper_id
    WHERE o.status = 'CONFIRMED'
    GROUP BY s.name
),
grand AS (
    SELECT SUM(total) AS grand_total FROM by_shipper
)
SELECT b.shipper, b.total, ROUND(100.0 * b.total / g.grand_total, 1) AS share_pct
FROM by_shipper AS b
CROSS JOIN grand AS g           -- 한 행짜리 결과를 모든 행 옆에 붙인다
ORDER BY b.total DESC;

-- 4) 디버깅 요령: 마지막 SELECT 만 바꿔 중간 단계를 들여다본다
WITH ship_count AS (
    SELECT order_id, COUNT(*) AS n FROM shipments GROUP BY order_id
)
SELECT * FROM ship_count WHERE n > 1;
