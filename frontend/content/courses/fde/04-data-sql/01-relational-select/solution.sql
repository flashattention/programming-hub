-- 정답: 운영팀장의 질문 5개에 SELECT 로 답하기

-- TODO 1: 부산 + 확정, 금액 큰 순 (동액이면 order_id)
SELECT order_id, amount
FROM orders
WHERE region = '부산' AND status = 'CONFIRMED'
ORDER BY amount DESC, order_id;

-- TODO 2: OR 를 괄호로 묶어야 AND 가 두 지역 모두에 걸린다 (IN 을 써도 된다)
SELECT order_id, region, amount
FROM orders
WHERE (region = '서울' OR region = '경기') AND amount >= 100000
ORDER BY amount DESC;

-- TODO 3: memo 가 NULL 인 행은 <> 비교에서 빠지므로 IS NULL 을 따로 챙긴다
SELECT COUNT(*) AS not_fragile
FROM orders
WHERE status = 'CONFIRMED'
  AND (memo IS NULL OR memo <> '파손주의');

-- TODO 4: COALESCE 로 NULL 을 '미정' 으로
SELECT order_id, COALESCE(promised_date, '미정') AS promised
FROM orders
WHERE order_date = '2026-04-18' AND status = 'CONFIRMED'
ORDER BY order_id;

-- TODO 5: 앞의 3개를 건너뛰고 3개
SELECT order_id, shipper_id, amount
FROM orders
WHERE status = 'CONFIRMED'
ORDER BY amount DESC
LIMIT 3 OFFSET 3;
