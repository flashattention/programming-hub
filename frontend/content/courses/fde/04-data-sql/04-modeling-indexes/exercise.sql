-- 과제: 레거시 덤프를 정규화하고, 인덱스와 스타 스키마를 설계하기
--
-- 한빛물류 WMS 에서 내려받은 wms_dump 는 주문 품목 한 줄마다 화주 정보와
-- 주문 정보가 반복되는 "한 장짜리 표"입니다. 이 표를 정규화된 테이블과
-- 비교해 데이터 품질을 확인하고, 배송 조회용 인덱스를 만들고, 분석용
-- 사실 테이블을 설계합니다.
--
-- 각 TODO 아래의 "SELECT 'TODO n' AS todo;" 를 지우고 답을 쓰세요.
-- 채점은 결과 표의 열 이름으로 답을 찾습니다. 열 이름·순서·정렬을 지켜 주세요.
--
-- 테이블
--   wms_dump(order_id, order_date, shipper_name, shipper_tier, region,
--            order_status, sku, item_name, qty, unit_price)
--   shippers(shipper_id, name, tier, region, contract_start)
--   orders(order_id, shipper_id, order_date, region, amount, status, ...)
--   shipments(shipment_id, order_id, warehouse_id, driver_id, status, ...)
--   warehouses(warehouse_id, name, region, opened_on)

-- TODO 1: 화주별로 등급이 몇 종류인지 확인하세요. (정상이면 모두 1)
--         열: shipper_name, tier_count   정렬: shipper_name
SELECT 'TODO 1' AS todo;

-- TODO 2: wms_dump 와 정규화된 테이블이 어긋난 건수를 요약하세요.
--         - order_fields: 주문일·지역·상태·화주 이름이 orders/shippers 와 다른 주문 수
--         - shipper_tier: wms_dump 의 등급이 shippers.tier 와 다른 화주 수
--         열: check_name, mismatches   정렬: check_name
--         (힌트: 각각 서브쿼리로 COUNT 하고 UNION ALL)
SELECT 'TODO 2' AS todo;

-- TODO 3: 배송 조회에 쓸 복합 인덱스를 만들고, 실제로 타는지 확인하세요.
--         1) shipments(driver_id, status) 에 idx_shipments_driver_status 인덱스 생성
--         2) sqlite_master 에서 name, sql 조회
--         3) EXPLAIN QUERY PLAN 으로 아래 쿼리의 계획을 출력
--            SELECT shipment_id FROM shipments
--            WHERE driver_id = 'D11' AND status = 'FAILED';
--         열: name, sql  그리고 계획 표(id, parent, notused, detail)
SELECT 'TODO 3' AS todo;

-- TODO 4: 스타 스키마 사실 테이블을 만들고 화주 등급·창고별 성공/실패를 집계하세요.
--         1) fact_shipments 생성
--            - shipment_id, date_key(배송 완료일 또는 출고일의 YYYY-MM-DD),
--              shipper_id, driver_id, warehouse_id, region,
--              delivered_cnt(배송 완료면 1), failed_cnt(FAILED/RETURNED 면 1)
--         2) shippers, warehouses 와 조인해 등급·창고별 합계
--         열: tier, warehouse, delivered, failed   정렬: tier, warehouse
SELECT 'TODO 4' AS todo;
