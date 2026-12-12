-- 예제 3: NULL 의 함정
-- NULL 은 "값이 없다 / 모른다" 입니다. 0 도, 빈 문자열('')도 아닙니다.

-- 1) 메모 상태별 개수: NULL(메모 없음), ''(빈 문자열), 실제 메모
--    (GROUP BY 는 "같은 값끼리 묶어 세기"로, 다음 강의에서 자세히 배웁니다)
SELECT CASE WHEN memo IS NULL THEN '(NULL)'
            WHEN memo = '' THEN '(빈 문자열)'
            ELSE memo END AS memo_kind,
       COUNT(*) AS n
FROM orders
GROUP BY memo_kind
ORDER BY n DESC;

-- 2) 함정: "파손주의가 아닌 주문"을 <> 로 세면?  NULL 인 행은 비교 결과가 NULL → 걸러져 버린다
SELECT COUNT(*) AS not_fragile_wrong FROM orders WHERE memo <> '파손주의';

-- 3) 올바른 방법: NULL 을 따로 챙긴다
SELECT COUNT(*) AS not_fragile_right FROM orders WHERE memo IS NULL OR memo <> '파손주의';

-- 4) = NULL 은 아무것도 찾지 못한다. NULL 비교는 IS NULL / IS NOT NULL
SELECT 'memo = NULL' AS how, COUNT(*) AS n FROM orders WHERE memo = NULL;
SELECT 'memo IS NULL' AS how, COUNT(*) AS n FROM orders WHERE memo IS NULL;

-- 5) NULL 과 계산하면 결과도 NULL. 비교식 자체를 SELECT 해 보면 보인다 (1=참, 0=거짓)
SELECT NULL = NULL AS null_eq_null,
       NULL <> '파손주의' AS null_ne_text,
       1 + NULL AS one_plus_null,
       '부산' || NULL AS concat_null;

-- 6) COUNT(*) 는 행을, COUNT(열) 은 NULL 이 아닌 값을 센다
SELECT COUNT(*) AS all_rows,
       COUNT(promised_date) AS has_promise,
       COUNT(*) - COUNT(promised_date) AS no_promise
FROM orders;

-- 7) COALESCE(a, b): a 가 NULL 이면 b. 보고서에 '미정' 같은 표시를 넣을 때
SELECT order_id, COALESCE(promised_date, '미정') AS promised
FROM orders
WHERE order_date = '2026-04-18'
ORDER BY order_id;

-- 8) 화주 본사 지역이 NULL 인 경우: 정렬하면 NULL 은 SQLite 오름차순에서 맨 앞 (DB 마다 다르다)
SELECT name, region FROM shippers ORDER BY region;
SELECT name, region FROM shippers ORDER BY region NULLS LAST;

-- 9) NOT IN 과 NULL: 목록에 NULL 이 하나라도 있으면 NOT IN 은 아무 행도 돌려주지 않는다
SELECT COUNT(*) AS not_in_with_null FROM orders WHERE region NOT IN (SELECT region FROM shippers);
SELECT COUNT(*) AS not_in_without_null FROM orders
WHERE region NOT IN (SELECT region FROM shippers WHERE region IS NOT NULL);
