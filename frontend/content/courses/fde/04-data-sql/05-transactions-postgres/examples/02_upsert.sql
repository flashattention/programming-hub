-- 예제 2: 업서트와 멱등성
-- 재고가 있으면 더하고, 없으면 새로 넣는다. SELECT 후 분기하면 동시 요청에서 경쟁 조건이 생긴다.

INSERT INTO inventory (warehouse_id, product_id, qty)
VALUES ('WH-ICN', 'P-100', 5)
ON CONFLICT (warehouse_id, product_id)
DO UPDATE SET qty = inventory.qty + EXCLUDED.qty;

INSERT INTO inventory (warehouse_id, product_id, qty)
VALUES ('WH-BSN', 'P-300', 7)
ON CONFLICT (warehouse_id, product_id) DO NOTHING;

SELECT warehouse_id, product_id, qty
FROM inventory
WHERE (warehouse_id = 'WH-ICN' AND product_id = 'P-100')
   OR (warehouse_id = 'WH-BSN' AND product_id = 'P-300')
ORDER BY warehouse_id, product_id;

-- 같은 결제 요청이 재시도되어도 idempotency_key 가 중복이면 새 결제를 만들지 않는다
INSERT INTO payments (order_id, amount_cents, status, idempotency_key, created_at)
VALUES ('HB-8001', 42000, 'CAPTURED', 'pay-HB-8001', '2026-04-21T09:00:00+09:00')
ON CONFLICT (idempotency_key) DO NOTHING;

SELECT idempotency_key, COUNT(*) AS n, MAX(amount_cents) AS amount
FROM payments
WHERE idempotency_key = 'pay-HB-8001'
GROUP BY idempotency_key;
