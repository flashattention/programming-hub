-- 과제: 배송 이력으로 운영 리포트 쿼리 만들기
--
-- 운영팀장이 매주 월요일 아침에 보는 리포트를 SQL 로 옮깁니다.
-- 각 TODO 아래의 "SELECT 'TODO n' AS todo;" 를 지우고 답 쿼리를 쓰세요.
-- 채점은 결과 표의 열 이름으로 답을 찾습니다. 열 이름과 순서, 정렬을 지켜 주세요.
--
-- 테이블
--   shippers(shipper_id, name, ...)
--   orders(order_id, shipper_id, order_date, region, amount, status, ...)   status: CONFIRMED / CANCELLED
--   shipments(shipment_id, order_id, ..., status, ...)
--   shipment_events(event_id, shipment_id, status, event_at, driver_id, note)
--     event_at 은 '2026-04-14T08:15:54+09:00' 같은 ISO 8601 문자열 (같은 배송 건 안에서 시각이 겹치지 않음)

-- TODO 1: 배송 건마다 "가장 최근 이벤트"의 상태와 시각. (shipment_events 만으로 구하세요)
--         열: shipment_id, last_status, last_event_at   정렬: shipment_id
--         (힌트: ROW_NUMBER() OVER (PARTITION BY … ORDER BY … DESC) 를 CTE 에 넣고 바깥에서 rn = 1)
SELECT 'TODO 1' AS todo;

-- TODO 2: 화주별로 확정 주문을 금액 큰 순으로 순위를 매겨 상위 2건만.
--         열: shipper, order_id, amount, rnk   (shipper 는 화주 이름, rnk 는 1 또는 2)
--         정렬: shipper, rnk
SELECT 'TODO 2' AS todo;

-- TODO 3: 주문일별 확정 주문 금액과 그날까지의 누적 금액.
--         열: order_date, daily_amount, running_amount   정렬: order_date
SELECT 'TODO 3' AS todo;

-- TODO 4: 2026-04-13 ~ 2026-04-19 의 "모든 날"에 대해 확정 주문 건수와 금액. 주문이 없는 날은 0 건, 0 원.
--         열: day, orders, amount   정렬: day   (7행이어야 합니다)
--         (힌트: WITH RECURSIVE 로 달력을 만들고 LEFT JOIN)
SELECT 'TODO 4' AS todo;

-- TODO 5: 배송 실패(status = 'FAILED') 이벤트마다, 같은 배송 건의 "바로 다음 이벤트" 상태와 걸린 시간(분).
--         다음 이벤트가 없으면 둘 다 NULL.
--         열: shipment_id, failed_at, next_status, minutes_to_next   정렬: shipment_id
--         failed_at 은 실패 이벤트의 event_at, minutes_to_next 는 정수(반올림)
--         (힌트: 실패 이벤트만 먼저 거르면 "다음 이벤트"가 사라집니다. LEAD 를 먼저 계산하고 바깥에서 거르세요.
--          분 = ROUND((julianday(다음) - julianday(지금)) * 24 * 60))
SELECT 'TODO 5' AS todo;
