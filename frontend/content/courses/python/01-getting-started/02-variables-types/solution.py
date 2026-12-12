# 정답: 주문 한 건의 결제 금액 계산하기
#
# 핵심: 바깥에서 온 문자열은 int() 로 변환하고, 금액은 끝까지 정수로 계산합니다.

FREE_SHIPPING_MIN = 50000

# 입력값 (바깥에서 들어온 값은 문자열입니다)
unit_price = 12950
quantity = 7
discount_percent_text = "15"
box_size = 4
paid_text = "100000"
delivery_memo = None

# 1. 소계
subtotal = unit_price * quantity

# 2. 문자열 → 정수
discount_percent = int(discount_percent_text)

# 3. 곱한 뒤 // 로 나누면 원 단위 미만이 버려지고 결과는 int 입니다.
#    subtotal * 0.15 는 float 가 되고, subtotal // 100 * 15 는 버려지는 금액이 커집니다.
discount = subtotal * discount_percent // 100

# 4. 결제 금액
total = subtotal - discount

# 5. 몫과 나머지는 짝을 이룹니다.
full_boxes = quantity // box_size
leftover = quantity % box_size

# 6. / 의 결과는 항상 float. 표시용 값이므로 반올림해도 됩니다.
average_price = round(total / quantity, 2)

# 7. 받은 돈도 문자열이므로 변환이 먼저입니다.
change = int(paid_text) - total

# 8. 비교의 결과는 bool
is_free_shipping = total >= FREE_SHIPPING_MIN

# 9. None 확인은 is / is not
has_memo = delivery_memo is not None

# 10. 논리 연산자로 조건 조합
ships_today = is_free_shipping and not has_memo

print("소계:", subtotal)
print("할인:", discount_percent, "% →", discount)
print("결제 금액:", total)
print("포장:", full_boxes, "상자 +", leftover, "개")
print("개당 금액:", average_price)
print("거스름돈:", change)
print("무료 배송:", is_free_shipping, "/ 메모 있음:", has_memo, "/ 오늘 출고:", ships_today)

# ---- 자가 채점 (이 아래는 수정하지 마세요)
assert subtotal == 90650, "subtotal: 단가(unit_price) × 수량(quantity)으로 계산하세요"
assert type(discount_percent) is int and discount_percent == 15, "discount_percent: int() 로 문자열을 정수로 변환하세요"
assert type(discount) is int, "discount: 금액은 int 여야 합니다. / 나 0.15 를 쓰면 float 가 됩니다. * 와 // 를 쓰세요"
assert discount == 13597, "discount: 소계 × 할인율 // 100 으로 원 단위 미만을 버리세요 (먼저 곱하고 나중에 나눕니다)"
assert type(total) is int and total == 77053, "total: 소계에서 할인액을 뺀 정수여야 합니다"
assert full_boxes == 1 and leftover == 3, "full_boxes 는 // 로, leftover 는 % 로 구합니다"
assert type(average_price) is float, "average_price: / 로 나눈 float 여야 합니다"
assert average_price == 11007.57, "average_price: total / quantity 를 round(…, 2) 로 반올림하세요"
assert type(change) is int and change == 22947, "change: paid_text 를 int() 로 변환한 뒤 total 을 빼세요"
assert is_free_shipping is True, "is_free_shipping: total >= FREE_SHIPPING_MIN 의 결과(bool)여야 합니다"
assert has_memo is False, "has_memo: delivery_memo is not None 의 결과(bool)여야 합니다"
assert ships_today is True, "ships_today: is_free_shipping and not has_memo 형태로 조합하세요"
print("✅ 모든 테스트 통과!")
