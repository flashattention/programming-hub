# 변수는 객체에 붙인 '이름표'입니다.

# 1) 대입: 오른쪽을 먼저 계산하고, 그 결과에 왼쪽 이름을 붙입니다.
unit_price = 59000
quantity = 2
subtotal = unit_price * quantity
print("소계:", subtotal)

# 2) 다른 이름으로 같은 객체를 가리키기
price = 59000
sale_price = price  # 값을 복사한 것이 아니라 같은 객체에 이름표를 하나 더 붙였습니다
print("같은 객체인가?", sale_price is price)  # True

# 3) 재대입: 객체를 고치는 것이 아니라 이름표를 다른 객체로 옮깁니다.
price = 49000
print("price:", price)  # 49000
print("sale_price:", sale_price)  # 59000 — 영향을 받지 않습니다
print("같은 객체인가?", sale_price is price)  # False

# 4) 타입은 이름이 아니라 객체에 속합니다. type() 으로 확인합니다.
print()
print(type(59000))  # <class 'int'>
print(type(2.5))  # <class 'float'>
print(type("키보드"))  # <class 'str'>
print(type(True))  # <class 'bool'>
print(type(None))  # <class 'NoneType'>

# 5) 같은 이름에 다른 타입을 붙일 수도 있습니다 (가능하지만 권하지 않습니다).
value = 3
print(value, type(value))
value = "세 개"
print(value, type(value))

# 6) 자기 자신을 갱신하는 대입과 복합 대입 연산자
print()
total = 0
total = total + 59000  # 오른쪽(0 + 59000)을 먼저 계산한 뒤 total 에 다시 붙입니다
total += 25000  # total = total + 25000 과 같습니다
total -= 4000  # 쿠폰 할인
print("누적 합계:", total)

# 7) 상수는 대문자로 쓰는 것이 관례입니다 (문법으로 막아 주지는 않습니다).
FREE_SHIPPING_MIN = 50000
print("무료 배송 대상:", total >= FREE_SHIPPING_MIN)
