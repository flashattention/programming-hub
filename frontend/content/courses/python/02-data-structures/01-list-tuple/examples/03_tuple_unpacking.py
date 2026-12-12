# 튜플과 언패킹

print("== 튜플은 불변 시퀀스 ==")
order = ("ORD-417", "김민지", 77000)
print("order[1] =", order[1], "/ len =", len(order), "/ 77000 in order =", 77000 in order)
# order[2] = 80000  # TypeError — 주석을 풀어 확인해 보세요

print()
print("== 튜플을 만드는 것은 쉼표입니다 ==")
single = ("키보드",)
not_tuple = ("키보드")
trailing = 77000,  # 줄 끝의 쉼표 하나가 튜플을 만듭니다
print(type(single), type(not_tuple), type(trailing), trailing)

print()
print("== 언패킹: 여러 이름에 한 번에 ==")
order_id, customer, amount = order
print(f"{order_id} / {customer} / {amount:,}원")
_, _, only_amount = order  # 필요 없는 자리는 _ 로
print("금액만:", only_amount)

print()
print("== 레코드의 리스트를 for 로 돌며 언패킹 ==")
cart = [("키보드", 59000, 1), ("마우스", 25000, 2), ("케이블", 4500, 3)]
total = 0
for name, unit_price, quantity in cart:
    line_total = unit_price * quantity
    total += line_total
    print(f"  {name:<5}{unit_price:>8,} x {quantity} = {line_total:>8,}")
print(f"  합계 {total:,}원")

print()
print("== 가장 비싼 상품 찾기 (이름과 가격을 튜플로 기억) ==")
top = None
for name, unit_price, _ in cart:
    if top is None or unit_price > top[1]:
        top = (name, unit_price)
print("최고가:", top)

print()
print("== 값 교환 ==")
low, high = 80000, 30000
if low > high:
    low, high = high, low  # 오른쪽을 먼저 다 계산한 뒤 대입하므로 임시 변수가 필요 없습니다
print("low:", low, "/ high:", high)

print()
print("== 개수가 맞지 않으면 ValueError ==")
try:
    a, b = order  # 항목은 3개인데 이름은 2개
except ValueError as error:  # try/except 는 '예외와 컨텍스트 매니저' 강의에서 배웁니다
    print("ValueError:", error)

print()
print("== 튜플 안의 리스트는 여전히 고칠 수 있습니다 ==")
record = ("ORD-417", ["키보드"])
record[1].append("마우스")
print(record)

print()
print("== 리스트 ↔ 튜플 변환 ==")
print(tuple([1, 2, 3]), list((1, 2, 3)))
