# 타입 변환과 bool, None

print("== 바깥에서 온 값은 문자열입니다 ==")
quantity_text = "3"  # 주문 폼에서 넘어온 값이라고 생각하세요
print('"3" * 2 =', quantity_text * 2)  # "33" — 문자열 반복!
print('int("3") * 2 =', int(quantity_text) * 2)  # 6

print()
print("== 변환 규칙 ==")
print('int(" 42 ") =', int(" 42 "))  # 앞뒤 공백은 허용
print("int(3.7) =", int(3.7))  # 3  — 반올림이 아니라 버림
print("int(-3.7) =", int(-3.7))  # -3 — 0 쪽으로 버림 (// 와 다릅니다)
print('float("0.15") =', float("0.15"))
print("str(77000) + '원' =", str(77000) + "원")
print('int(float("3.7")) =', int(float("3.7")))  # "3.7" 은 float 를 거쳐야 합니다

print()
print("== bool 변환: 0, 0.0, 빈 문자열, None 만 False ==")
print("bool(0) =", bool(0))
print("bool(0.0) =", bool(0.0))
print('bool("") =', bool(""))
print("bool(None) =", bool(None))
print("bool(-1) =", bool(-1))
print('bool("0") =', bool("0"))  # 비어 있지 않은 문자열 → True
print('bool("False") =', bool("False"))  # 이것도 True!

# 설정값 문자열은 직접 비교해야 합니다
flag_text = "false"
print("올바른 해석:", flag_text == "true")

print()
print("== 비교와 논리 연산 ==")
total = 77000
is_member = True
has_coupon = False
print("5만 원 이상:", total >= 50000)
print("3만 원 이상 10만 원 미만:", 30000 <= total < 100000)
print("회원이고 쿠폰도 있음:", is_member and has_coupon)
print("회원이거나 쿠폰이 있음:", is_member or has_coupon)
print("쿠폰 없음:", not has_coupon)
print("True + True =", True + True)  # bool 은 int 의 한 종류

print()
print("== None 은 0 이나 빈 문자열과 다릅니다 ==")
stock_counted = None  # 아직 재고를 세지 않음
stock_zero = 0  # 세어 보니 0개
print("stock_counted is None:", stock_counted is None)
print("stock_zero is None:", stock_zero is None)
print("None == 0 ?", stock_counted == 0)
