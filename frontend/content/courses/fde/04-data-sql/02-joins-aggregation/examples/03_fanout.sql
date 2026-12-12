-- 예제 3: 팬아웃(fan-out) — 조인했더니 금액이 부풀었다
-- 주문 하나에 배송 건이 여러 개(분할 배송)면, 주문 행이 배송 건 수만큼 복제됩니다.

-- 1) 기준값: 확정 주문 금액 합계 (주문 테이블만)
SELECT SUM(amount) AS true_total, COUNT(*) AS orders
FROM orders
WHERE status = 'CONFIRMED';

-- 2) 배송 건과 조인한 뒤 같은 합계를 내면? → 더 크다!
SELECT SUM(o.amount) AS inflated_total, COUNT(*) AS joined_rows
FROM orders AS o
JOIN shipments AS sh ON sh.order_id = o.order_id
WHERE o.status = 'CONFIRMED';

-- 3) 원인 찾기: 배송 건이 2개 이상인 주문
SELECT order_id, COUNT(*) AS shipments
FROM shipments
GROUP BY order_id
HAVING COUNT(*) > 1;

-- 4) 지역별로 보면 어느 숫자가 틀렸는지 보인다 (광주·대구)
SELECT o.region,
       SUM(o.amount)          AS wrong_total,
       COUNT(sh.shipment_id)  AS shipment_count
FROM orders AS o
JOIN shipments AS sh ON sh.order_id = o.order_id
WHERE o.status = 'CONFIRMED'
GROUP BY o.region
ORDER BY o.region;

-- 5) 해결 1: 많은 쪽(shipments)을 "먼저 주문 단위로 묶은 뒤" 조인한다 → 1:1 이 되어 복제가 없다
SELECT o.region,
       SUM(o.amount)        AS total_amount,
       SUM(sc.n)            AS shipment_count
FROM orders AS o
JOIN (SELECT order_id, COUNT(*) AS n FROM shipments GROUP BY order_id) AS sc
  ON sc.order_id = o.order_id
WHERE o.status = 'CONFIRMED'
GROUP BY o.region
ORDER BY o.region;

-- 6) 해결 2: 세는 것은 COUNT(DISTINCT) 로 막을 수 있다. 하지만 SUM 은 DISTINCT 로 고칠 수 없다
--    (서로 다른 주문의 금액이 우연히 같으면 SUM(DISTINCT) 는 그것까지 하나로 합쳐 버린다)
SELECT COUNT(DISTINCT o.order_id) AS orders_ok,
       SUM(DISTINCT o.amount)     AS sum_distinct_wrong
FROM orders AS o
JOIN shipments AS sh ON sh.order_id = o.order_id
WHERE o.status = 'CONFIRMED';

-- 7) 품목(order_items)과 배송(shipments)을 동시에 붙이면 곱셈으로 부푼다: 2품목 × 2배송 = 4행
SELECT o.order_id,
       COUNT(*) AS joined_rows,
       COUNT(DISTINCT i.item_id) AS items,
       COUNT(DISTINCT sh.shipment_id) AS shipments
FROM orders AS o
JOIN order_items AS i ON i.order_id = o.order_id
JOIN shipments AS sh ON sh.order_id = o.order_id
WHERE o.order_id IN ('HB-5001', 'HB-5028', 'HB-5002')
GROUP BY o.order_id;

-- 8) 습관: 조인 전후의 행 수를 비교한다. 다르면 어느 쪽이 "여러 개"인지 확인할 때다
SELECT (SELECT COUNT(*) FROM orders WHERE status = 'CONFIRMED') AS before_join,
       (SELECT COUNT(*) FROM orders AS o JOIN shipments AS sh ON sh.order_id = o.order_id
         WHERE o.status = 'CONFIRMED') AS after_join;
