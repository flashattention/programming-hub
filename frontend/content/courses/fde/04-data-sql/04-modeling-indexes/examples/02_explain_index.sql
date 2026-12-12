-- 예제 2: EXPLAIN QUERY PLAN 으로 인덱스를 타는지 확인하기
-- SCAN = 테이블(또는 인덱스) 전체를 처음부터 끝까지 훑는다
-- SEARCH = 인덱스로 필요한 범위만 찾아간다
-- USE TEMP B-TREE FOR ORDER BY = 정렬을 위해 임시 공간에서 따로 정렬한다

-- 1) 인덱스 없이: 기사 D11 의 실패 건 → 전체 스캔
EXPLAIN QUERY PLAN
SELECT shipment_id, status FROM shipments WHERE driver_id = 'D11' AND status = 'FAILED';

-- 2) 인덱스를 만들고 같은 쿼리를 다시 본다
CREATE INDEX idx_shipments_driver_status ON shipments (driver_id, status);
EXPLAIN QUERY PLAN
SELECT shipment_id, status FROM shipments WHERE driver_id = 'D11' AND status = 'FAILED';

-- 3) 복합 인덱스는 "왼쪽 열부터" 쓴다: driver_id 만 조건이어도 탄다
EXPLAIN QUERY PLAN
SELECT shipment_id FROM shipments WHERE driver_id = 'D11';

-- 4) 두 번째 열(status)만 조건이면 이 인덱스로 찾아갈 수 없다 → SCAN
EXPLAIN QUERY PLAN
SELECT shipment_id FROM shipments WHERE status = 'FAILED';

-- 5) 열을 함수로 감싸면 인덱스를 못 쓴다: 4/16(한국 날짜) 이벤트 찾기
--    setup.sql 에 idx_events_event_at (event_at) 인덱스가 있다
EXPLAIN QUERY PLAN
SELECT event_id, status FROM shipment_events WHERE substr(event_at, 1, 10) = '2026-04-16';

-- 6) 같은 뜻을 "열 그대로 + 범위"로 쓰면 SEARCH 가 된다 (ISO 문자열은 글자 순서 = 시간 순서)
EXPLAIN QUERY PLAN
SELECT event_id, status FROM shipment_events
WHERE event_at >= '2026-04-16' AND event_at < '2026-04-17';

-- 7) 두 쿼리의 결과는 같다 (건수 비교)
SELECT (SELECT COUNT(*) FROM shipment_events WHERE substr(event_at, 1, 10) = '2026-04-16') AS by_function,
       (SELECT COUNT(*) FROM shipment_events WHERE event_at >= '2026-04-16' AND event_at < '2026-04-17') AS by_range;

-- 8) 정렬까지 인덱스로: "배송 건의 최신 이벤트" 는 (shipment_id, event_at) 복합 인덱스가 정렬도 대신한다
EXPLAIN QUERY PLAN
SELECT status, event_at FROM shipment_events WHERE shipment_id = 7005 ORDER BY event_at DESC LIMIT 1;

CREATE INDEX idx_events_shipment_time ON shipment_events (shipment_id, event_at);

EXPLAIN QUERY PLAN
SELECT status, event_at FROM shipment_events WHERE shipment_id = 7005 ORDER BY event_at DESC LIMIT 1;

-- 9) 이 테이블에 어떤 인덱스가 있나?
SELECT name, tbl_name, sql FROM sqlite_master WHERE type = 'index' AND sql IS NOT NULL ORDER BY tbl_name, name;
