-- 예제 1: 주문 생성은 하나의 트랜잭션이다
-- 주문·품목·재고·결제 중 하나라도 실패하면 전부 없던 일이 되어야 한다.

BEGIN;

INSERT INTO orders (order_id, customer_id, status, total_cents, created_at)
VALUES ('HB-9001', 9, 'PAID', 58500, '2026-04-20T09:00:00+09:00');

INSERT INTO order_items (order_id, product_id, qty, price_cents) VALUES
  ('HB-9001', 'P-100', 1, 8500),
  ('HB-9001', 'P-200', 2, 25000);

UPDATE inventory SET qty = qty - 1 WHERE warehouse_id = 'WH-ICN' AND product_id = 'P-100';
UPDATE inventory SET qty = qty - 2 WHERE warehouse_id = 'WH-ICN' AND product_id = 'P-200';

INSERT INTO payments (order_id, amount_cents, status, idempotency_key, created_at)
VALUES ('HB-9001', 58500, 'CAPTURED', 'pay-HB-9001', '2026-04-20T09:00:01+09:00');

COMMIT;

SELECT order_id, status, total_cents FROM orders WHERE order_id = 'HB-9001';
SELECT product_id, qty FROM inventory
WHERE warehouse_id = 'WH-ICN' AND product_id IN ('P-100', 'P-200')
ORDER BY product_id;

-- 롤백: 재고를 줄였다가 마음이 바뀌면 COMMIT 전에 되돌린다
BEGIN;
UPDATE inventory SET qty = qty - 1 WHERE warehouse_id = 'WH-ICN' AND product_id = 'P-300';
SELECT product_id, qty FROM inventory WHERE warehouse_id = 'WH-ICN' AND product_id = 'P-300';
ROLLBACK;
SELECT product_id, qty FROM inventory WHERE warehouse_id = 'WH-ICN' AND product_id = 'P-300';
