-- 과제: 운영팀장의 질문 5개에 SELECT 로 답하기
--
-- 한빛물류 운영팀장이 주간 회의 자료에 넣을 숫자를 부탁했습니다. 각 TODO 아래의
-- "SELECT 'TODO n' AS todo;" 를 지우고 답 쿼리를 쓰세요.
-- 채점(check.py)은 결과 표의 "열 이름"으로 답을 찾으므로, 열 이름과 순서를 정확히 지켜 주세요.
-- (확인용 쿼리를 중간에 더 써도 괜찮습니다. 열 이름만 겹치지 않게 하세요)
--
-- 테이블: orders(order_id, shipper_id, order_date, region, amount, status, promised_date, memo)
--         status 는 CONFIRMED(확정) / CANCELLED(취소)

-- TODO 1: 부산으로 가는 "확정" 주문의 주문 ID 와 금액.
--         열: order_id, amount   정렬: 금액 큰 순, 금액이 같으면 order_id 오름차순
SELECT 'TODO 1' AS todo;

-- TODO 2: 배송지가 서울 또는 경기이면서 금액이 100,000 원 이상인 주문 (취소 포함, 모든 주문 대상).
--         열: order_id, region, amount   정렬: 금액 큰 순
SELECT 'TODO 2' AS todo;

-- TODO 3: "파손주의" 메모가 붙지 않은 확정 주문은 모두 몇 건인가요?
--         메모가 아예 없는 주문도 "파손주의가 붙지 않은" 주문입니다.
--         열: not_fragile   (한 행, 한 열)
SELECT 'TODO 3' AS todo;

-- TODO 4: 4월 18일 확정 주문의 주문 ID 와 약속 납기일. 납기 약속이 없으면(NULL) '미정' 으로 표시.
--         열: order_id, promised   정렬: order_id 오름차순
SELECT 'TODO 4' AS todo;

-- TODO 5: 확정 주문을 금액 큰 순서로 세웠을 때 4위 ~ 6위.
--         열: order_id, shipper_id, amount
SELECT 'TODO 5' AS todo;
