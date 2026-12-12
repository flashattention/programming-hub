-- 예제 3: SAVEPOINT 로 트랜잭션의 일부만 되돌리기
-- "할인 적용을 시도했다가 취소" 같은 중간 실패를 전체 롤백 없이 처리한다.

BEGIN;

SAVEPOINT apply_discount;
UPDATE orders SET total_cents = total_cents - 1000 WHERE order_id = 'HB-8001';
SELECT 'after_discount' AS stage, total_cents FROM orders WHERE order_id = 'HB-8001';

ROLLBACK TO apply_discount;
RELEASE apply_discount;

SELECT 'after_rollback' AS stage, total_cents FROM orders WHERE order_id = 'HB-8001';
COMMIT;

-- 예제 4: 확장-이관-축소 마이그레이션의 첫 단계
-- 새 열을 추가하고, 기존 값을 채운 뒤, 나중에 읽기를 전환한다.
ALTER TABLE orders ADD COLUMN status_v2 TEXT;

UPDATE orders
SET status_v2 = CASE status
    WHEN 'PENDING'   THEN 'pending'
    WHEN 'PAID'      THEN 'paid'
    WHEN 'SHIPPED'   THEN 'shipped'
    WHEN 'CANCELLED' THEN 'cancelled'
END;

SELECT status, status_v2, COUNT(*) AS n
FROM orders
GROUP BY status, status_v2
ORDER BY status;
