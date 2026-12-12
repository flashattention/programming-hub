-- 예제 1: INNER JOIN 과 LEFT JOIN
-- 주문(orders)에는 화주 번호(shipper_id)만 있습니다. 화주 이름은 shippers 에 있습니다.

-- 1) INNER JOIN: 양쪽에 짝이 있는 행만. o, s 는 테이블 별칭
SELECT o.order_id, o.shipper_id, s.name AS shipper, o.amount
FROM orders AS o
JOIN shippers AS s ON s.shipper_id = o.shipper_id
ORDER BY o.order_id
LIMIT 5;

-- 2) 세 테이블 잇기: 배송 건 → 주문 → 화주
SELECT sh.shipment_id, o.order_id, s.name AS shipper, sh.status
FROM shipments AS sh
JOIN orders   AS o ON o.order_id = sh.order_id
JOIN shippers AS s ON s.shipper_id = o.shipper_id
WHERE sh.status IN ('FAILED', 'RETURNED')
ORDER BY sh.shipment_id;

-- 3) INNER JOIN 은 짝 없는 행을 버린다: 화주는 7곳인데 결과에 나오는 화주는?
SELECT COUNT(DISTINCT s.shipper_id) AS shippers_with_orders
FROM shippers AS s
JOIN orders AS o ON o.shipper_id = s.shipper_id;

-- 4) LEFT JOIN: 왼쪽(shippers)은 모두 남기고, 짝이 없으면 오른쪽 열을 NULL 로 채운다
SELECT s.name, o.order_id
FROM shippers AS s
LEFT JOIN orders AS o ON o.shipper_id = s.shipper_id
WHERE o.order_id IS NULL;          -- "주문이 하나도 없는 화주" (안티 조인)

-- 5) 같은 질문을 NOT EXISTS 로: "배송을 한 번도 맡지 않은 기사"
SELECT d.driver_id, d.region
FROM drivers AS d
WHERE NOT EXISTS (SELECT 1 FROM shipments AS sh WHERE sh.driver_id = d.driver_id);

-- 6) 함정: LEFT JOIN 의 오른쪽 테이블 조건을 WHERE 에 두면 INNER JOIN 이 되어 버린다
--    (주문 없는 화주의 o.status 는 NULL 이고, NULL = 'CONFIRMED' 는 참이 아니므로 그 행이 버려진다)
SELECT 'WHERE 에 조건' AS how, COUNT(DISTINCT s.shipper_id) AS shippers
FROM shippers AS s
LEFT JOIN orders AS o ON o.shipper_id = s.shipper_id
WHERE o.status = 'CONFIRMED';

-- 7) 해결: 오른쪽 테이블의 조건은 ON 에 둔다 → 짝을 고를 때만 쓰이고 왼쪽 행은 그대로 남는다
SELECT 'ON 에 조건' AS how, COUNT(DISTINCT s.shipper_id) AS shippers
FROM shippers AS s
LEFT JOIN orders AS o ON o.shipper_id = s.shipper_id AND o.status = 'CONFIRMED';

-- 8) 배차 전(driver_id 가 NULL)인 배송 건도 남기려면 기사 쪽은 LEFT JOIN
SELECT sh.shipment_id, sh.status, sh.driver_id, d.vehicle
FROM shipments AS sh
LEFT JOIN drivers AS d ON d.driver_id = sh.driver_id
WHERE sh.status NOT IN ('DELIVERED')
ORDER BY sh.shipment_id;
