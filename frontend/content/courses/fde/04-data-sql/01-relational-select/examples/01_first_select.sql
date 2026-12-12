-- 예제 1: 테이블 둘러보기와 첫 SELECT
-- setup.sql 이 먼저 실행되어 warehouses·shippers·drivers·orders 테이블이 준비되어 있습니다.
-- 문장마다 결과 표가 [번호] 아래에 출력됩니다.

-- 1) 이 데이터베이스에 어떤 테이블이 있나? (SQLite 의 목록표 sqlite_master)
SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name;

-- 2) 화주 테이블 전체 보기. 처음 보는 테이블은 * 로 모양부터 확인합니다.
SELECT * FROM shippers;

-- 3) 필요한 열만, 원하는 순서로. 실무 쿼리에서는 * 대신 열 이름을 적습니다.
SELECT order_id, order_date, region, amount
FROM orders
LIMIT 5;

-- 4) 계산한 열과 별칭(AS). 부가세 10% 를 뺀 공급가액을 정수로 구해 봅니다.
SELECT order_id,
       amount,
       amount * 10 / 11 AS supply_amount,
       amount - amount * 10 / 11 AS vat
FROM orders
LIMIT 5;

-- 5) 행이 몇 개인가? COUNT(*) 는 "행의 수"를 셉니다.
SELECT COUNT(*) AS order_count FROM orders;

-- 6) 어떤 값들이 있나? DISTINCT 는 중복을 없앤 값 목록입니다.
SELECT DISTINCT status FROM orders;
SELECT DISTINCT region FROM orders ORDER BY region;

-- 7) 기본 키(PRIMARY KEY)가 막아 주는 것: 같은 주문 ID 는 두 번 들어갈 수 없습니다.
--    (아래 문장은 주석으로 막아 두었습니다. 주석을 풀고 실행하면 UNIQUE constraint failed 오류가 납니다)
-- INSERT INTO orders VALUES ('HB-5001', 1, '2026-04-20', '서울', 1000, 'CONFIRMED', NULL, NULL);
SELECT order_id, shipper_id, amount FROM orders WHERE order_id = 'HB-5001';
