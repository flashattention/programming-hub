-- 정답: 레거시 덤프를 정규화하고, 인덱스와 스타 스키마를 설계하기

-- TODO 1: 화주별 등급 종류
SELECT shipper_name,
       COUNT(DISTINCT shipper_tier) AS tier_count
FROM wms_dump
GROUP BY shipper_name
ORDER BY shipper_name;

-- TODO 2: 정규화 검증 요약
SELECT 'order_fields' AS check_name, COUNT(*) AS mismatches
FROM (
    SELECT DISTINCT d.order_id
    FROM wms_dump AS d
    JOIN orders AS o ON o.order_id = d.order_id
    JOIN shippers AS s ON s.shipper_id = o.shipper_id
    WHERE d.order_date != o.order_date
       OR d.region != o.region
       OR d.order_status != o.status
       OR d.shipper_name != s.name
) AS order_mismatch
UNION ALL
SELECT 'shipper_tier', COUNT(*)
FROM (
    SELECT DISTINCT d.shipper_name
    FROM wms_dump AS d
    JOIN shippers AS s ON s.name = d.shipper_name
    WHERE d.shipper_tier != s.tier
) AS tier_mismatch
ORDER BY check_name;

-- TODO 3: 복합 인덱스와 실행 계획
CREATE INDEX idx_shipments_driver_status
    ON shipments (driver_id, status);

SELECT name, sql
FROM sqlite_master
WHERE type = 'index' AND name = 'idx_shipments_driver_status';

EXPLAIN QUERY PLAN
SELECT shipment_id
FROM shipments
WHERE driver_id = 'D11' AND status = 'FAILED';

-- TODO 4: 스타 스키마 사실 테이블과 집계
DROP TABLE IF EXISTS fact_shipments;

CREATE TABLE fact_shipments AS
SELECT sh.shipment_id,
       substr(COALESCE(sh.delivered_at, sh.shipped_at), 1, 10) AS date_key,
       o.shipper_id,
       sh.driver_id,
       sh.warehouse_id,
       o.region,
       CASE WHEN sh.status = 'DELIVERED' THEN 1 ELSE 0 END AS delivered_cnt,
       CASE WHEN sh.status IN ('FAILED', 'RETURNED') THEN 1 ELSE 0 END AS failed_cnt
FROM shipments AS sh
JOIN orders AS o ON o.order_id = sh.order_id;

SELECT s.tier,
       w.name AS warehouse,
       SUM(f.delivered_cnt) AS delivered,
       SUM(f.failed_cnt) AS failed
FROM fact_shipments AS f
JOIN shippers AS s ON s.shipper_id = f.shipper_id
JOIN warehouses AS w ON w.warehouse_id = f.warehouse_id
GROUP BY s.tier, w.name
ORDER BY s.tier, w.name;
