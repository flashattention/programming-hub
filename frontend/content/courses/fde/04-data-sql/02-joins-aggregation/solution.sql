-- 정답: 화주·기사·지역별 주간 리포트

-- TODO 1: 모든 화주를 남기려면 LEFT JOIN, 오른쪽(orders) 조건은 ON 에.
--         COUNT(o.order_id) 는 짝이 없을 때 0, SUM 은 NULL 이므로 COALESCE.
SELECT s.name AS shipper,
       COUNT(o.order_id) AS orders,
       COALESCE(SUM(o.amount), 0) AS total
FROM shippers AS s
LEFT JOIN orders AS o
  ON o.shipper_id = s.shipper_id AND o.status = 'CONFIRMED'
GROUP BY s.shipper_id, s.name
ORDER BY total DESC, shipper;

-- TODO 2: 배송 건 → 주문 → 화주 세 테이블 INNER JOIN
SELECT sh.shipment_id, s.name AS shipper, o.region, sh.driver_id, sh.fail_reason
FROM shipments AS sh
JOIN orders   AS o ON o.order_id = sh.order_id
JOIN shippers AS s ON s.shipper_id = o.shipper_id
WHERE sh.status IN ('FAILED', 'RETURNED')
ORDER BY sh.shipment_id;

-- TODO 3: WHERE 로 완료만 고르고, 묶은 뒤 HAVING 으로 5건 이상
SELECT d.driver_id, d.vehicle, COUNT(*) AS delivered
FROM shipments AS sh
JOIN drivers AS d ON d.driver_id = sh.driver_id
WHERE sh.status = 'DELIVERED'
GROUP BY d.driver_id, d.vehicle
HAVING COUNT(*) >= 5
ORDER BY delivered DESC, d.driver_id;

-- TODO 4: 배송 건을 주문 단위로 먼저 묶어 1:1 로 만든 뒤 조인 (팬아웃 방지)
SELECT o.region,
       SUM(o.amount) AS total_amount,
       SUM(sc.n) AS shipment_count
FROM orders AS o
JOIN (SELECT order_id, COUNT(*) AS n FROM shipments GROUP BY order_id) AS sc
  ON sc.order_id = o.order_id
WHERE o.status = 'CONFIRMED'
GROUP BY o.region
ORDER BY total_amount DESC;

-- TODO 5: 품목과 조인해 주문별로 묶고 HAVING 으로 3종류 이상
SELECT o.order_id,
       s.name AS shipper,
       COUNT(*) AS item_kinds,
       SUM(i.qty * i.unit_price) AS items_total
FROM orders AS o
JOIN shippers AS s ON s.shipper_id = o.shipper_id
JOIN order_items AS i ON i.order_id = o.order_id
WHERE o.status = 'CONFIRMED'
GROUP BY o.order_id, s.name
HAVING COUNT(*) >= 3
ORDER BY o.order_id;
