-- 정답: 주문·재고·결제를 트랜잭션으로 묶고, 업서트와 마이그레이션을 연습하기

-- TODO 1: 원자적 주문 생성
BEGIN;

INSERT INTO orders (order_id, customer_id, status, total_cents, created_at)
VALUES ('HB-9002', 7, 'PAID', 80000, '2026-04-22T09:00:00+09:00');

INSERT INTO order_items (order_id, product_id, qty, price_cents) VALUES
  ('HB-9002', 'P-200', 3, 25000),
  ('HB-9002', 'P-300', 1, 5000);

UPDATE inventory SET qty = qty - 3
WHERE warehouse_id = 'WH-ICN' AND product_id = 'P-200';

UPDATE inventory SET qty = qty - 1
WHERE warehouse_id = 'WH-ICN' AND product_id = 'P-300';

INSERT INTO payments (order_id, amount_cents, status, idempotency_key, created_at)
VALUES ('HB-9002', 80000, 'CAPTURED', 'pay-HB-9002', '2026-04-22T09:00:01+09:00');

COMMIT;

SELECT order_id, total_cents, status
FROM orders
WHERE order_id = 'HB-9002';

SELECT product_id, qty
FROM inventory
WHERE warehouse_id = 'WH-ICN' AND product_id IN ('P-200', 'P-300')
ORDER BY product_id;

-- TODO 2: 업서트
INSERT INTO inventory (warehouse_id, product_id, qty)
VALUES ('WH-ICN', 'P-300', 4)
ON CONFLICT (warehouse_id, product_id)
DO UPDATE SET qty = inventory.qty + EXCLUDED.qty;

INSERT INTO inventory (warehouse_id, product_id, qty)
VALUES ('WH-BSN', 'P-100', 2)
ON CONFLICT (warehouse_id, product_id)
DO UPDATE SET qty = inventory.qty + EXCLUDED.qty;

SELECT warehouse_id, product_id, qty
FROM inventory
WHERE (warehouse_id = 'WH-BSN' AND product_id = 'P-100')
   OR (warehouse_id = 'WH-ICN' AND product_id = 'P-300')
ORDER BY warehouse_id, product_id;

-- TODO 3: SAVEPOINT
BEGIN;

SAVEPOINT apply_discount;
UPDATE orders SET total_cents = total_cents - 1000 WHERE order_id = 'HB-8001';
SELECT 'after_discount' AS stage, total_cents FROM orders WHERE order_id = 'HB-8001';

ROLLBACK TO apply_discount;
RELEASE apply_discount;

SELECT 'after_rollback' AS stage, total_cents FROM orders WHERE order_id = 'HB-8001';

COMMIT;

-- TODO 4: 확장-이관
ALTER TABLE orders ADD COLUMN status_v2 TEXT;

UPDATE orders
SET status_v2 = lower(status);

SELECT status, status_v2, COUNT(*) AS n
FROM orders
WHERE order_id LIKE 'HB-800%'
GROUP BY status, status_v2
ORDER BY status;

-- TODO 5: 멱등성 키
INSERT INTO payments (order_id, amount_cents, status, idempotency_key, created_at)
VALUES ('HB-8001', 999, 'CAPTURED', 'pay-HB-8001', '2026-04-22T10:00:00+09:00')
ON CONFLICT (idempotency_key) DO NOTHING;

SELECT idempotency_key, COUNT(*) AS n, MAX(amount_cents) AS amount
FROM payments
WHERE idempotency_key = 'pay-HB-8001'
GROUP BY idempotency_key;
