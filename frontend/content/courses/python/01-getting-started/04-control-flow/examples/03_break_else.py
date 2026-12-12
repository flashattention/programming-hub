# break, continue, 그리고 반복문의 else

prices = [36000, 12000, 58000, 9000, 74000]
statuses = ["paid", "cancelled", "paid", "paid", "refunded"]

print("== continue: 처리하지 않을 것을 먼저 걸러 내기 ==")
paid_total = 0
for number, (price, status) in enumerate(zip(prices, statuses), start=1):
    if status != "paid":
        print(f"  {number}번 건너뜀 ({status})")
        continue  # 아래 줄을 실행하지 않고 다음 주문으로
    paid_total += price
    print(f"  {number}번 정산 {price:,}원")
print("정산 합계:", paid_total)

print()
print("== break: 찾으면 바로 멈추기 ==")
checked = 0
for number, price in enumerate(prices, start=1):
    checked += 1
    if price >= 50000:
        print(f"  5만 원 이상인 첫 주문: {number}번 ({price:,}원)")
        break
print(f"  {len(prices)}건 중 {checked}건만 확인했습니다")

print()
print("== for-else: break 없이 끝났을 때만 else 실행 ==")
for threshold in [50000, 100000]:
    for number, price in enumerate(prices, start=1):
        if price >= threshold:
            found = number
            break  # 안쪽 for 만 끝납니다. 바깥 for 는 계속됩니다
    else:
        found = 0  # 끝까지 찾았지만 없음
    print(f"  {threshold:,}원 이상인 첫 주문 번호: {found} (0 은 없음)")

print()
print("== else 없이 쓰면 깃발 변수가 필요합니다 ==")
found = False
for price in prices:
    if price >= 100000:
        found = True
        break
if not found:
    print("  10만 원 이상 주문 없음 (for-else 와 같은 결과, 코드는 더 깁니다)")

print()
print("== while 과 break: 재시도 횟수 제한 ==")
responses = ["timeout", "timeout", "ok"]  # 결제 서버의 응답이라고 생각하세요
attempt = 0
while attempt < 5:
    result = responses[attempt]
    attempt += 1
    print(f"  {attempt}번째 시도: {result}")
    if result == "ok":
        break
else:
    print("  5번 모두 실패 — 담당자에게 알림")
print(f"총 {attempt}번 시도했습니다")
