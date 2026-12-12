# int 와 float, 그리고 부동소수점 오차
import math
from decimal import Decimal

print("== 나눗셈 세 가지 ==")
items = 7
box_size = 4
print("7 / 4  =", items / box_size)  # 1.75  (항상 float)
print("8 / 4  =", 8 / 4)  # 2.0   (나누어떨어져도 float)
print("7 // 4 =", items // box_size)  # 1     (꽉 찬 상자 수)
print("7 % 4  =", items % box_size)  # 3     (남는 상품 수)
print("-7 // 2 =", -7 // 2)  # -4    (0 쪽이 아니라 작은 쪽으로 내림)

print()
print("== 초를 분:초로 ==")
seconds = 754
print(seconds, "초 =", seconds // 60, "분", seconds % 60, "초")

print()
print("== int 는 크기 제한이 없습니다 ==")
print("2 ** 100 =", 2**100)
print("1_000_000 =", 1_000_000)  # 밑줄은 읽기 좋으라고 넣는 것

print()
print("== float 는 근삿값입니다 ==")
print("0.1 + 0.2 =", 0.1 + 0.2)
print("0.1 + 0.2 == 0.3 ?", 0.1 + 0.2 == 0.3)
print("math.isclose 로 비교:", math.isclose(0.1 + 0.2, 0.3))
print("0.1 의 실제 저장값:", Decimal(0.1))  # 0.1 보다 아주 조금 큽니다

print()
print("== round 는 '은행가 반올림' ==")
print("round(0.5), round(1.5), round(2.5) =", round(0.5), round(1.5), round(2.5))
print("round(2.675, 2) =", round(2.675, 2))  # 2.68 이 아닙니다

print()
print("== 금액은 정수로 ==")
subtotal = 90650
# 나쁜 예: float 로 15% 할인 계산 → 소수점이 붙고 타입이 float 가 됩니다
print("float 계산:", subtotal * 0.15)
# 좋은 예: 곱한 뒤 // 로 원 단위 미만을 버립니다 → 결과는 int
print("정수 계산:", subtotal * 15 // 100)
# 순서를 바꾸면(먼저 나누면) 버려지는 금액이 커집니다
print("먼저 나누면:", subtotal // 100 * 15)

print()
print("== int 와 float 를 섞으면 float ==")
print("3 + 0.5 =", 3 + 0.5, type(3 + 0.5))
