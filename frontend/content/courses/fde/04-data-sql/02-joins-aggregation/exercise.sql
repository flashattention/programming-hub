-- 과제: 화주·기사·지역별 주간 리포트 만들기
--
-- 운영팀장이 다음 주 화주 미팅에 가져갈 표 다섯 개를 부탁했습니다.
-- 각 TODO 아래의 "SELECT 'TODO n' AS todo;" 를 지우고 답 쿼리를 쓰세요.
-- 채점은 결과 표의 열 이름으로 답을 찾습니다. 열 이름과 순서, 정렬을 지켜 주세요.
--
-- 테이블
--   shippers(shipper_id, name, tier, region, contract_start)
--   orders(order_id, shipper_id, order_date, region, amount, status, promised_date, memo)   status: CONFIRMED / CANCELLED
--   order_items(item_id, order_id, sku, item_name, qty, unit_price)
--   shipments(shipment_id, order_id, warehouse_id, driver_id, status, shipped_at, delivered_at, fail_reason)
--   drivers(driver_id, warehouse_id, region, vehicle, phone)

-- TODO 1: 화주별 확정 주문 수와 금액 합계. 확정 주문이 하나도 없는 화주도 0건, 0원으로 나와야 합니다.
--         열: shipper, orders, total   (shipper 는 화주 이름)
--         정렬: total 큰 순, 같으면 shipper 오름차순
SELECT 'TODO 1' AS todo;

-- TODO 2: 현재 상태가 배송 실패(FAILED) 또는 반품(RETURNED)인 배송 건 목록.
--         열: shipment_id, shipper, region, driver_id, fail_reason
--         (shipper 는 화주 이름, region 은 주문의 배송지 지역)   정렬: shipment_id
SELECT 'TODO 2' AS todo;

-- TODO 3: 배송 완료(DELIVERED)가 5건 이상인 기사와 차량, 완료 건수.
--         열: driver_id, vehicle, delivered   정렬: delivered 큰 순, 같으면 driver_id
SELECT 'TODO 3' AS todo;

-- TODO 4: 배송지 지역별 확정 주문 금액 합계와 배송 건수.
--         주의: 주문 하나에 배송 건이 여러 개일 수 있습니다. 금액이 부풀지 않게 하세요.
--         열: region, total_amount, shipment_count   정렬: total_amount 큰 순
SELECT 'TODO 4' AS todo;

-- TODO 5: 품목이 3종류 이상인 확정 주문. 품목 금액 합계는 qty * unit_price 의 합입니다.
--         열: order_id, shipper, item_kinds, items_total   정렬: order_id
SELECT 'TODO 5' AS todo;
