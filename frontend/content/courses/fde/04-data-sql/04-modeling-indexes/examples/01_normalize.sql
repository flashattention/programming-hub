-- 예제 1: 한 장짜리 레거시 표(wms_dump)를 정규화하기, 그리고 분석용 스타 스키마 맛보기

-- 1) 레거시 덤프의 모양: 주문 품목 한 줄마다 화주 이름·등급·주문 정보가 반복된다
SELECT order_id, shipper_name, shipper_tier, sku, item_name, qty
FROM wms_dump
ORDER BY order_id
LIMIT 6;

-- 2) 반복이 얼마나 되나? 행 69개에 화주는 5곳뿐
SELECT COUNT(*) AS rows_, COUNT(DISTINCT shipper_name) AS shippers,
       COUNT(DISTINCT order_id) AS orders, COUNT(DISTINCT sku) AS products
FROM wms_dump;

-- 3) 갱신 이상(update anomaly): 대성상사 등급을 "한 줄만" 고치면 같은 화주가 두 등급을 갖게 된다
UPDATE wms_dump SET shipper_tier = 'BASIC' WHERE order_id = 'HB-5002' AND sku = 'DS-BOX-L';
SELECT shipper_name, shipper_tier, COUNT(*) AS n
FROM wms_dump
WHERE shipper_name = '대성상사'
GROUP BY shipper_name, shipper_tier;
UPDATE wms_dump SET shipper_tier = 'PREMIUM' WHERE shipper_name = '대성상사';   -- 원래대로

-- 4) 정규화: "한 가지 사실은 한 곳에". 화주 정보는 화주 테이블에 한 번만
CREATE TABLE d_shippers (
  shipper_name TEXT PRIMARY KEY,
  tier         TEXT NOT NULL CHECK (tier IN ('BASIC', 'PREMIUM'))
);
INSERT INTO d_shippers (shipper_name, tier)
SELECT DISTINCT shipper_name, shipper_tier FROM wms_dump;

-- 주문 정보는 주문 테이블에 (주문 ID 하나에 날짜·화주·지역은 하나뿐 → 주문 ID 에만 의존하는 열)
CREATE TABLE d_orders (
  order_id     TEXT PRIMARY KEY,
  order_date   TEXT NOT NULL,
  shipper_name TEXT NOT NULL REFERENCES d_shippers (shipper_name),
  region       TEXT NOT NULL
);
INSERT INTO d_orders
SELECT DISTINCT order_id, order_date, shipper_name, region FROM wms_dump;

SELECT 'd_shippers' AS table_name, COUNT(*) AS n FROM d_shippers
UNION ALL SELECT 'd_orders', COUNT(*) FROM d_orders;

-- 5) 이제 등급 변경은 한 행만 고치면 끝 (모든 주문에 반영됨)
UPDATE d_shippers SET tier = 'BASIC' WHERE shipper_name = '푸른식품';
SELECT o.order_id, o.shipper_name, s.tier
FROM d_orders AS o JOIN d_shippers AS s ON s.shipper_name = o.shipper_name
WHERE o.shipper_name = '푸른식품';

-- 6) 정규화 검증: 나눈 테이블을 다시 조인하면 원래 정보가 그대로 나와야 한다 (빠진 것 = 0행)
SELECT order_id, order_date, shipper_name, region FROM wms_dump
EXCEPT
SELECT order_id, order_date, shipper_name, region FROM d_orders;

-- 7) 스타 스키마: 분석용으로는 "사실(fact)" 테이블 하나에 숫자를, 주변 "차원(dimension)" 테이블에 설명을 둔다
CREATE TABLE fact_shipments AS
SELECT sh.shipment_id,
       substr(COALESCE(sh.delivered_at, sh.shipped_at), 1, 10) AS date_key,   -- 날짜 차원 키
       o.shipper_id, sh.driver_id, sh.warehouse_id, o.region,
       CASE WHEN sh.status = 'DELIVERED' THEN 1 ELSE 0 END AS delivered_cnt,
       CASE WHEN sh.status IN ('FAILED', 'RETURNED') THEN 1 ELSE 0 END AS failed_cnt
FROM shipments AS sh
JOIN orders AS o ON o.order_id = sh.order_id;

-- 분석 쿼리는 "사실 + 차원 조인 + GROUP BY" 의 같은 모양이 된다
SELECT s.tier, w.name AS warehouse,
       SUM(f.delivered_cnt) AS delivered, SUM(f.failed_cnt) AS failed
FROM fact_shipments AS f
JOIN shippers   AS s ON s.shipper_id = f.shipper_id
JOIN warehouses AS w ON w.warehouse_id = f.warehouse_id
GROUP BY s.tier, w.name
ORDER BY s.tier, w.name;
