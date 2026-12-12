# 리스트 기본: 만들기, 꺼내기, 고치기

cart = ["키보드", "마우스", "모니터"]
print("처음:", cart, "/ 길이:", len(cart))

print()
print("== 인덱싱과 슬라이싱은 문자열과 같습니다 ==")
print("cart[0] =", cart[0], "/ cart[-1] =", cart[-1])
print("cart[:2] =", cart[:2])
print("'마우스' in cart =", "마우스" in cart)

print()
print("== 리스트는 가변: 제자리에서 고칩니다 ==")
cart[1] = "무선 마우스"
print("항목 교체:", cart)
cart.append("케이블")
print("append:", cart)
cart.insert(0, "노트북")
print("insert(0, …):", cart)

print()
print("== append 와 extend ==")
a = ["키보드"]
a.append(["마우스", "케이블"])  # 리스트가 통째로 한 항목
print("append([…]):", a, "/ 길이:", len(a))
b = ["키보드"]
b.extend(["마우스", "케이블"])  # 풀어서 추가
print("extend([…]):", b, "/ 길이:", len(b))
c = ["키보드"]
c.extend("케이블")  # 문자열도 '묶음'이라 글자 단위로 풀립니다
print("extend('케이블'):", c)

print()
print("== 꺼내며 삭제: pop / 값으로 삭제: remove ==")
last = cart.pop()
print("pop() 이 돌려준 값:", last, "/ 남은 것:", cart)
first = cart.pop(0)
print("pop(0) 이 돌려준 값:", first, "/ 남은 것:", cart)
cart.remove("모니터")
print("remove('모니터'):", cart)
if "태블릿" in cart:  # 없는 값을 remove 하면 ValueError 이므로 먼저 확인
    cart.remove("태블릿")

print()
print("== 변경 메서드는 None 을 돌려줍니다 ==")
prices = [58000, 12000, 36000]
result = prices.sort()
print("sort() 가 돌려준 값:", result)  # None
print("원본이 정렬됨:", prices)
prices.reverse()
print("reverse() 후:", prices)

print()
print("== 누적 패턴: 빈 리스트에서 시작해 append ==")
all_prices = [36000, 12000, 58000, 9000, 74000]
big_orders = []
for price in all_prices:
    if price >= 50000:
        big_orders.append(price)
print("5만 원 이상:", big_orders)

print()
print("== 기타 ==")
print("count:", [1, 2, 2, 3, 2].count(2), "/ index:", ["a", "b", "c"].index("b"))
print("합치기(+):", [1, 2] + [3], "/ 반복(*):", [0] * 5)
print("빈 리스트는 falsy:", bool([]), "/ 내용이 있으면 truthy:", bool([0]))
