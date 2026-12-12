# 함수 정의와 호출, print 와 return 의 차이
print("== 정의와 호출 ==")


def shipping_fee(total):
    """주문 금액에 대한 배송비(원)를 돌려준다. 5만 원 이상이면 무료."""
    if total >= 50000:
        return 0  # 조기 반환: 여기서 함수가 끝납니다
    return 3000


for total in [42000, 49999, 50000, 120000]:
    print(f"  주문 {total:>7,}원 → 배송비 {shipping_fee(total):,}원")

print()
print("== 같은 함수를 여러 곳에서 재사용 ==")
cart = [("키보드", 39000), ("마우스패드", 9000)]
subtotal = sum(price for _, price in cart)
fee = shipping_fee(subtotal)
print(f"  장바구니: 상품 {subtotal:,}원 + 배송비 {fee:,}원 = {subtotal + fee:,}원")
print(f"  영수증 메일: 배송비 {shipping_fee(subtotal):,}원  ← 같은 규칙, 같은 결과")

print()
print("== print 하는 함수 vs return 하는 함수 ==")


def fee_print(total):
    print("    (fee_print 가 화면에 출력:", 0 if total >= 50000 else 3000, ")")


returned = fee_print(42000)
print("  fee_print 가 돌려준 값:", returned)  # return 이 없으면 None
try:
    returned + 500
except TypeError as error:
    print("  None + 500 →", type(error).__name__, ":", error)
print("  shipping_fee 가 돌려준 값 + 500 =", shipping_fee(42000) + 500)

print()
print("== 여러 값 돌려주기 (튜플) ==")


def split_vat(price):
    """부가세 포함 가격을 (공급가액, 부가세) 로 나눈다."""
    supply = round(price / 1.1)
    return supply, price - supply


result = split_vat(11000)
print("  그대로 받으면 튜플:", result, type(result).__name__)
supply, vat = split_vat(59000)
print(f"  나눠 받기: 공급가액 {supply:,}원, 부가세 {vat:,}원")

print()
print("== 함수도 값입니다 ==")
print("  shipping_fee      →", shipping_fee)
print("  이름              →", shipping_fee.__name__)
print("  docstring         →", shipping_fee.__doc__)
print("  정의만 하고 호출하지 않으면 본문은 실행되지 않습니다. 괄호가 있어야 호출입니다.")
