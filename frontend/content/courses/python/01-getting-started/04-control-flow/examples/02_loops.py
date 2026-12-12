# for, while, range, enumerate, zip

prices = [36000, 12000, 58000, 9000]
statuses = ["paid", "cancelled", "paid", "paid"]

print("== for: 하나씩 꺼내며 누적 ==")
total = 0  # 누적 변수는 반복문 '앞'에서 초기화
for price in prices:
    total += price
    print(f"  {price:>6,} 더함 → 누계 {total:>7,}")
print("합계:", total)

print()
print("== 문자열도 한 글자씩 꺼낼 수 있습니다 ==")
digit_count = 0
for ch in "ORD-2026-000417":
    if ch.isdigit():
        digit_count += 1
print("숫자 문자 개수:", digit_count)

print()
print("== range: 끝은 포함하지 않습니다 ==")
print("range(5)         →", list(range(5)))
print("range(1, 6)      →", list(range(1, 6)))
print("range(9, 18, 2)  →", list(range(9, 18, 2)))
print("range(10, 0, -3) →", list(range(10, 0, -3)))

slots = ""
for hour in range(9, 18, 2):
    slots += f"{hour}시 "
print("배송 시간대:", slots.strip())

print()
print("== enumerate: 번호와 함께 ==")
for number, price in enumerate(prices, start=1):
    print(f"  {number}번 주문: {price:,}원")

print()
print("== zip: 여러 묶음을 나란히 ==")
for price, status in zip(prices, statuses):
    print(f"  {price:>6,}원  {status}")

print()
print("== enumerate + zip ==")
for number, (price, status) in enumerate(zip(prices, statuses), start=1):
    print(f"  {number}번: {price:,}원 ({status})")

print()
print("== zip 은 짧은 쪽에서 조용히 멈춥니다 ==")
short_statuses = ["paid", "cancelled"]  # 데이터가 2개 빠졌습니다
print("짝지어진 개수:", len(list(zip(prices, short_statuses))), "/ 원래 주문 수:", len(prices))
# zip(prices, short_statuses, strict=True) 로 쓰면 ValueError 로 알려 줍니다

print()
print("== while: 조건이 참인 동안 ==")
balance = 1_000_000
months = 0
while balance < 1_200_000:
    balance = balance * 103 // 100  # 이 줄이 없으면 무한 루프
    months += 1
    print(f"  {months}개월 뒤: {balance:,}원")
print(f"목표 도달까지 {months}개월")

print()
print("== 중첩 반복: 사이즈 × 색상 ==")
for size in ["S", "M"]:
    for color in ["black", "white", "navy"]:
        print(f"  {size}-{color}", end="")
    print()  # 안쪽 반복이 끝날 때마다 줄바꿈
