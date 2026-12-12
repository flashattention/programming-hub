-- 예제 2: WHERE 로 고르고, ORDER BY 로 줄 세우고, LIMIT 로 자르기
-- 운영팀장이 묻는 질문을 하나씩 SQL 로 바꿔 봅니다.

-- Q1) 부산으로 가는 주문은? (문자열은 작은따옴표)
SELECT order_id, region, amount FROM orders WHERE region = '부산';

-- Q2) 50만 원 이상 큰 주문은? 금액 큰 순서로
SELECT order_id, amount FROM orders WHERE amount >= 500000 ORDER BY amount DESC;

-- Q3) 4/14 ~ 4/15 주문 (BETWEEN 은 양 끝을 포함). ISO 날짜 문자열은 글자 순서 = 날짜 순서
SELECT order_id, order_date FROM orders
WHERE order_date BETWEEN '2026-04-14' AND '2026-04-15'
ORDER BY order_date, order_id;

-- Q4) 제주·대구로 가는 주문 (IN 은 OR 를 여러 개 쓴 것과 같다)
SELECT order_id, region FROM orders WHERE region IN ('제주', '대구') ORDER BY region, order_id;

-- Q5) 메모에 '경비실'이 들어간 주문 (LIKE: % 는 '아무 글자 0개 이상')
SELECT order_id, memo FROM orders WHERE memo LIKE '%경비실%';

-- Q6) AND 가 OR 보다 먼저 묶인다: 괄호가 없으면 "서울 전체 OR (경기이면서 10만 이상)" 이 된다
SELECT 'without ()' AS version, COUNT(*) AS n FROM orders
WHERE region = '서울' OR region = '경기' AND amount >= 100000;
SELECT 'with ()' AS version, COUNT(*) AS n FROM orders
WHERE (region = '서울' OR region = '경기') AND amount >= 100000;

-- Q7) 여러 기준 정렬: 날짜 최신순, 같은 날이면 금액 큰 순
SELECT order_id, order_date, amount FROM orders
ORDER BY order_date DESC, amount DESC
LIMIT 6;

-- Q8) 페이지 나누기: 금액 순위 4~6위 = 앞의 3개를 건너뛰고(OFFSET 3) 3개(LIMIT 3)
SELECT order_id, amount FROM orders
WHERE status = 'CONFIRMED'
ORDER BY amount DESC
LIMIT 3 OFFSET 3;

-- Q9) CASE 로 구간 나누기: 금액대 라벨 붙이기
SELECT order_id, amount,
       CASE WHEN amount >= 500000 THEN '대형'
            WHEN amount >= 100000 THEN '중형'
            ELSE '소형' END AS size_band
FROM orders
ORDER BY amount DESC
LIMIT 8;
