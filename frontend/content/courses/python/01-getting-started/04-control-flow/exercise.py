# 실습: 주문 목록 정산하기
#
# prices(주문 금액)와 statuses(주문 상태)는 같은 위치끼리 한 주문입니다.
# 조건문과 반복문으로 아래 값을 구하세요. 결과를 직접 써넣지 말고 반복문으로 계산합니다.
# (연습을 위해 sum, max 같은 내장 함수 대신 for / while 을 직접 씁니다.)
#
#   1. paid_total    상태가 "paid" 인 주문 금액의 합계
#      paid_count    상태가 "paid" 인 주문의 개수
#   2. grade         paid_total 기준 등급: 200000 이상 "VIP", 100000 이상 "GOLD", 그 밖은 "BASIC"
#   3. first_big     금액이 50000 이상인 '첫' 주문의 번호(1부터 셈). 없으면 0
#      first_pending 상태가 "pending" 인 '첫' 주문의 번호(1부터 셈). 없으면 0
#                    (힌트: enumerate(…, start=1), break, for-else)
#   4. report        "paid" 주문만 "번호번 금액원" 형식으로 한 줄씩 이어 붙인 문자열.
#                    금액에는 천 단위 쉼표, 줄마다 끝에 "\n"
#                    예) "1번 36,000원\n3번 58,000원\n..."
#                    (힌트: paid 가 아니면 continue)
#   5. months        잔액 balance 가 매달 3% 씩 늘어날 때(balance * 103 // 100),
#                    GOAL 이상이 되기까지 걸리는 개월 수 (while)
#   6. slots         9시부터 17시까지 2시간 간격의 배송 시간대 → "9시 11시 13시 15시 17시"
#                    (힌트: range(시작, 끝, 간격), 마지막에 strip())

prices = [36000, 12000, 58000, 9000, 74000, 21000]
statuses = ["paid", "cancelled", "paid", "paid", "refunded", "paid"]
GOAL = 1_200_000

# TODO 1 — zip 으로 금액과 상태를 나란히 돌며 누적하세요.
paid_total = 0
paid_count = 0

# TODO 2 — if / elif / else
grade = ""

# TODO 3
first_big = None
first_pending = None

# TODO 4
report = ""

# TODO 5
balance = 1_000_000
months = 0

# TODO 6
slots = ""

print("정산 합계:", paid_total, "/ 건수:", paid_count)
print("등급:", grade)
print("5만 원 이상 첫 주문:", first_big, "/ 첫 대기 주문:", first_pending)
print(report, end="")
print("목표 도달:", months, "개월")
print("배송 시간대:", slots)

# ---- 자가 채점 (이 아래는 수정하지 마세요)
assert paid_total == 124000, 'paid_total: 상태가 "paid" 인 주문의 금액만 더하세요 (cancelled, refunded 제외)'
assert paid_count == 4, 'paid_count: 상태가 "paid" 인 주문은 4건입니다'
assert grade == "GOLD", "grade: 좁은 조건(200000 이상)부터 검사하세요. 124,000원은 GOLD 입니다"
assert first_big == 3, "first_big: 50000 이상인 첫 주문은 3번입니다. 찾으면 break 로 멈추고, 번호는 1부터 셉니다"
assert first_pending == 0, 'first_pending: "pending" 주문은 없습니다. for-else 의 else 에서 0 을 대입하세요'
assert report == "1번 36,000원\n3번 58,000원\n4번 9,000원\n6번 21,000원\n", (
    'report: paid 주문만 f"{번호}번 {금액:,}원\\n" 형식으로 이어 붙이세요. 번호는 전체 주문 기준입니다'
)
assert months == 7, "months: while balance < GOAL 동안 balance 를 갱신하며 months 를 1씩 올리세요"
assert slots == "9시 11시 13시 15시 17시", "slots: range(9, 18, 2) 를 돌며 f\"{hour}시 \" 를 이어 붙이고 마지막에 strip() 하세요"
print("✅ 모든 테스트 통과!")
