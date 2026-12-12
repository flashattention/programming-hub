# 실습: 주문 한 건의 결제 금액 계산하기
#
# 주문 폼에서 넘어온 값으로 결제 금액을 '원 단위까지 정확하게' 계산합니다.
# 아래 TODO 의 None 을 알맞은 식으로 바꾸세요. 숫자를 직접 써넣지 말고
# 위에서 만든 변수로 계산합니다.
#
#   1. subtotal          소계 = 단가 × 수량
#   2. discount_percent  할인율 문자열("15")을 정수로 변환
#   3. discount          할인액 = 소계의 discount_percent %. 원 단위 미만은 버림 → int
#   4. total             결제 금액 = 소계 - 할인액
#   5. full_boxes        꽉 찬 상자 수 (box_size 개씩 포장)
#      leftover          상자를 채우고 남는 상품 수
#   6. average_price     상품 1개당 결제 금액(float), 소수 둘째 자리까지 반올림
#   7. change            거스름돈 = 받은 돈(paid_text) - 결제 금액
#   8. is_free_shipping  결제 금액이 FREE_SHIPPING_MIN 이상인가 → bool
#   9. has_memo          배송 메모가 있는가(None 이 아닌가) → bool
#  10. ships_today       무료 배송 대상이면서 메모가 없는 주문인가 → bool
#
# 금액(discount, total, change)은 반드시 int 여야 합니다. float 가 되면 채점에서 걸립니다.

FREE_SHIPPING_MIN = 50000

# 입력값 (바깥에서 들어온 값은 문자열입니다)
unit_price = 12950
quantity = 7
discount_percent_text = "15"
box_size = 4
paid_text = "100000"
delivery_memo = None

# TODO 1
subtotal = None

# TODO 2
discount_percent = None

# TODO 3 — 힌트: 곱한 뒤 // 로 나눕니다
discount = None

# TODO 4
total = None

# TODO 5
full_boxes = None
leftover = None

# TODO 6 — 힌트: round(값, 2)
average_price = None

# TODO 7
change = None

# TODO 8
is_free_shipping = None

# TODO 9 — 힌트: is not
has_memo = None

# TODO 10 — 힌트: and, not
ships_today = None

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
