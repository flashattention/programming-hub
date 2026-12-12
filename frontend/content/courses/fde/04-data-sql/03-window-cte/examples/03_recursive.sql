-- 예제 3: 재귀 CTE — 달력 만들기와 계층 따라가기

-- 1) 1부터 5까지: 시작 행(앵커) + 자기 자신을 부르는 부분(재귀) + 멈출 조건
WITH RECURSIVE n(x) AS (
    SELECT 1                       -- 앵커: 첫 행
    UNION ALL
    SELECT x + 1 FROM n WHERE x < 5   -- 재귀: 앞 행에서 다음 행을 만든다. 조건이 거짓이면 멈춘다
)
SELECT x FROM n;

-- 2) 주간 달력: 4/13(월) ~ 4/19(일)
WITH RECURSIVE calendar(day) AS (
    SELECT '2026-04-13'
    UNION ALL
    SELECT date(day, '+1 day') FROM calendar WHERE day < '2026-04-19'
)
SELECT day FROM calendar;

-- 3) 주문이 없던 날이 사라지는 일별 리포트 (4/16 전산 장애, 4/19 일요일이 없다)
SELECT order_date, COUNT(*) AS orders
FROM orders
GROUP BY order_date
ORDER BY order_date;

-- 4) 달력을 왼쪽에 두고 LEFT JOIN → 빈 날도 0 으로 나온다
WITH RECURSIVE calendar(day) AS (
    SELECT '2026-04-13'
    UNION ALL
    SELECT date(day, '+1 day') FROM calendar WHERE day < '2026-04-19'
)
SELECT c.day,
       COUNT(o.order_id)          AS orders,
       COALESCE(SUM(o.amount), 0) AS amount
FROM calendar AS c
LEFT JOIN orders AS o
  ON o.order_date = c.day AND o.status = 'CONFIRMED'
GROUP BY c.day
ORDER BY c.day;

-- 5) 계층 구조: 창고 → 구역 → 랙. 부모를 가리키는 parent_id 를 따라 내려간다
--    (예제용 임시 테이블. CREATE 는 결과가 없으므로 OK 만 출력된다)
CREATE TABLE locations (loc_id TEXT PRIMARY KEY, parent_id TEXT, name TEXT);
INSERT INTO locations VALUES
  ('WH-BSN', NULL, '부산센터'),
  ('BSN-A', 'WH-BSN', 'A구역(냉동)'),
  ('BSN-B', 'WH-BSN', 'B구역(일반)'),
  ('BSN-A-01', 'BSN-A', 'A-01 랙'),
  ('BSN-A-02', 'BSN-A', 'A-02 랙'),
  ('BSN-B-01', 'BSN-B', 'B-01 랙');

WITH RECURSIVE tree(loc_id, name, depth, path) AS (
    SELECT loc_id, name, 0, name FROM locations WHERE parent_id IS NULL
    UNION ALL
    SELECT l.loc_id, l.name, t.depth + 1, t.path || ' > ' || l.name
    FROM locations AS l
    JOIN tree AS t ON l.parent_id = t.loc_id
)
SELECT loc_id, depth, path FROM tree ORDER BY path;
