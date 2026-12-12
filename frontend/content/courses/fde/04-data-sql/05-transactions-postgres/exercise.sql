-- 과제: 주문·재고·결제를 트랜잭션으로 묶고, 업서트와 마이그레이션을 연습하기
--
-- 각 TODO 아래의 "SELECT 'TODO n' AS todo;" 를 지우고 답을 쓰세요.
-- 채점은 결과 표의 열 이름으로 답을 찾습니다. 열 이름·순서·정렬을 지켜 주세요.
--
-- 테이블
--   products(product_id, name, price_cents)
--   inventory(warehouse_id, product_id, qty)  PK(warehouse_id, product_id)
--   orders(order_id, customer_id, status, total_cents, created_at)
--   order_items(order_id, product_id, qty, price_cents)
--   payments(payment_id, order_id, amount_cents, status, idempotency_key, created_at)

-- TODO 1: 주문 HB-9002 를 하나의 트랜잭션으로 생성하세요.
--         - customer_id 7, status PAID, total 80000
--         - 품목: WH-ICN 의 P-200 3개(25000), P-300 1개(5000)
--         - 재고를 각각 3, 1만큼 차감
--         - 결제: 80000, CAPTURED, idempotency_key 'pay-HB-9002'
--         결과 1: 주문  order_id, total_cents, status
--         결과 2: 재고  product_id, qty  (WH-ICN 의 P-200, P-300, product_id 순)
SELECT 'TODO 1' AS todo;

-- TODO 2: 업서트로 재고를 보충하세요.
--         - WH-ICN P-300 에 4개 추가 (기존 4 → 8)
--         - WH-BSN P-100 에 2개 추가 (기존 3 → 5)
--         열: warehouse_id, product_id, qty   정렬: warehouse_id, product_id
SELECT 'TODO 2' AS todo;

-- TODO 3: SAVEPOINT 로 할인 적용을 시도했다가 되돌리세요.
--         - HB-8001 의 total_cents 에서 1000을 뺀 뒤 stage 'after_discount' 로 조회
--         - SAVEPOINT 로 되돌린 뒤 stage 'after_rollback' 으로 조회
--         열: stage, total_cents   (두 행)
SELECT 'TODO 3' AS todo;

-- TODO 4: 확장-이관 마이그레이션을 연습하세요.
--         - orders 에 status_v2 열 추가
--         - 기존 status 를 소문자로 채우기 (PENDING → pending 등)
--         - HB-800% 주문만 status, status_v2, 건수 조회
--         열: status, status_v2, n   정렬: status
SELECT 'TODO 4' AS todo;

-- TODO 5: 같은 결제 요청이 재시도되어도 중복되지 않게 하세요.
--         - idempotency_key 'pay-HB-8001' 로 금액 999 결제를 한 번 더 시도
--         - ON CONFLICT (idempotency_key) DO NOTHING 사용
--         - 결과: idempotency_key, COUNT(*) AS n, MAX(amount_cents) AS amount
SELECT 'TODO 5' AS todo;
