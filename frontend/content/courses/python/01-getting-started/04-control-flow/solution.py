# 정답: 주문 목록 정산하기

prices = [36000, 12000, 58000, 9000, 74000, 21000]
statuses = ["paid", "cancelled", "paid", "paid", "refunded", "paid"]
GOAL = 1_200_000

# 1. 누적 변수는 반복문 앞에서 초기화하고, zip 으로 같은 위치끼리 꺼냅니다.
paid_total = 0
paid_count = 0
for price, status in zip(prices, statuses):
    if status == "paid":
        paid_total += price
        paid_count += 1

# 2. 좁은 조건부터 검사합니다.
if paid_total >= 200000:
    grade = "VIP"
elif paid_total >= 100000:
    grade = "GOLD"
else:
    grade = "BASIC"

# 3. 찾으면 break, 끝까지 못 찾으면 else.
for number, price in enumerate(prices, start=1):
    if price >= 50000:
        first_big = number
        break
else:
    first_big = 0

for number, status in enumerate(statuses, start=1):
    if status == "pending":
        first_pending = number
        break
else:
    first_pending = 0

# 4. 처리하지 않을 주문을 continue 로 먼저 걸러 냅니다.
report = ""
for number, (price, status) in enumerate(zip(prices, statuses), start=1):
    if status != "paid":
        continue
    report += f"{number}번 {price:,}원\n"

# 5. 횟수를 미리 알 수 없으므로 while. 조건에 쓰인 balance 를 블록 안에서 갱신합니다.
balance = 1_000_000
months = 0
while balance < GOAL:
    balance = balance * 103 // 100
    months += 1

# 6. range 의 끝(18)은 포함되지 않으므로 17 까지 나옵니다.
slots = ""
for hour in range(9, 18, 2):
    slots += f"{hour}시 "
slots = slots.strip()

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
