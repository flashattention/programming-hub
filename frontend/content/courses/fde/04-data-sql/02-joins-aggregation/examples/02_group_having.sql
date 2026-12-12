-- 예제 2: GROUP BY 와 HAVING — 묶어서 세고 더하기

-- 1) 지역별 주문 수와 금액 합계 (엑셀 피벗 테이블과 같은 일)
SELECT region, COUNT(*) AS orders, SUM(amount) AS total
FROM orders
WHERE status = 'CONFIRMED'
GROUP BY region
ORDER BY total DESC;

-- 2) 집계 함수 모음: 한 번에 여러 개를 구할 수 있다
SELECT region,
       COUNT(*)              AS orders,
       COUNT(memo)           AS with_memo,      -- NULL 이 아닌 메모 수
       COUNT(DISTINCT shipper_id) AS shippers,  -- 서로 다른 화주 수
       MIN(amount)           AS min_amount,
       MAX(amount)           AS max_amount,
       ROUND(AVG(amount))    AS avg_amount
FROM orders
WHERE status = 'CONFIRMED'
GROUP BY region
ORDER BY orders DESC;

-- 3) 조인한 뒤 묶기: 화주 이름별 확정 주문 금액
SELECT s.name AS shipper, COUNT(*) AS orders, SUM(o.amount) AS total
FROM orders AS o
JOIN shippers AS s ON s.shipper_id = o.shipper_id
WHERE o.status = 'CONFIRMED'
GROUP BY s.shipper_id, s.name
ORDER BY total DESC;

-- 4) 두 열로 묶기: 기사별·상태별 배송 건수
SELECT driver_id, status, COUNT(*) AS n
FROM shipments
WHERE driver_id IS NOT NULL
GROUP BY driver_id, status
ORDER BY driver_id, n DESC;

-- 5) HAVING: 묶은 "뒤의" 결과로 거르기 — 배송 완료가 5건 이상인 기사
SELECT driver_id, COUNT(*) AS delivered
FROM shipments
WHERE status = 'DELIVERED'          -- 묶기 전에 행을 거른다
GROUP BY driver_id
HAVING COUNT(*) >= 5                -- 묶은 뒤에 그룹을 거른다
ORDER BY delivered DESC;

-- 6) 비율 구하기: 기사별 실패·반품 비율. 정수끼리 나누면 소수점이 버려지므로 1.0 을 곱한다
SELECT driver_id,
       COUNT(*) AS total,
       SUM(CASE WHEN status IN ('FAILED', 'RETURNED') THEN 1 ELSE 0 END) AS bad,
       ROUND(100.0 * SUM(CASE WHEN status IN ('FAILED', 'RETURNED') THEN 1 ELSE 0 END) / COUNT(*), 1) AS bad_pct
FROM shipments
WHERE driver_id IS NOT NULL
GROUP BY driver_id
ORDER BY bad_pct DESC, driver_id;

-- 7) 주의: SQLite 는 GROUP BY 에 없는 열(region)을 SELECT 해도 오류를 내지 않고 아무 행의 값을 골라 준다.
--    PostgreSQL 은 "must appear in the GROUP BY clause" 오류를 낸다. 결과를 믿으면 안 되는 쿼리다.
SELECT shipper_id, region, COUNT(*) AS orders
FROM orders
GROUP BY shipper_id;
