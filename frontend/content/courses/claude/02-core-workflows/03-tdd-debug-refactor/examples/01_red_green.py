"""빨강 → 초록: 실패하는 테스트가 먼저, 수정은 그다음.

Claude 에게 "재현 테스트를 먼저 쓰고, 실패를 확인한 뒤 고쳐 줘"라고 할 때 세션 안에서 일어나는 일을
작은 테스트 러너로 흉내 냅니다. 눈여겨볼 점은 '고치기 전에 실패를 본다'는 순서입니다.
"""


def run(test, impl) -> bool:
    """테스트 하나를 구현 impl 에 대해 실행하고 결과를 출력한다."""
    try:
        test(impl)
    except AssertionError as e:
        print(f"  FAILED {test.__name__}: {e}")
        return False
    print(f"  passed {test.__name__}")
    return True


# 고객 신고: 12,000원 상품에 15,000원 쿠폰을 쓰면 결제 금액이 -3,000원으로 나온다
def apply_coupon_v1(price: int, discount: int) -> int:
    return price - discount  # 버그: 0 아래로 내려간다


def apply_coupon_v2(price: int, discount: int) -> int:
    return max(price - discount, 0)


# 1) 재현 테스트: 신고된 사례를 그대로 옮긴다
def test_coupon_larger_than_price(apply_coupon):
    got = apply_coupon(12_000, 15_000)
    assert got == 0, f"12,000원에 15,000원 쿠폰이면 0원이어야 하는데 {got}원"


# 2) 기존 동작을 지키는 테스트: 고치다가 정상 경로를 깨지 않게
def test_normal_discount(apply_coupon):
    got = apply_coupon(12_000, 2_000)
    assert got == 10_000, f"12,000원에 2,000원 쿠폰이면 10,000원이어야 하는데 {got}원"


tests = [test_coupon_larger_than_price, test_normal_discount]

print("① 고치기 전 (빨강): 재현 테스트가 '예상한 이유로' 실패하는지 본다")
red = [run(t, apply_coupon_v1) for t in tests]
assert red == [False, True], "재현 테스트는 실패하고 기존 테스트는 통과해야 합니다"

print("\n② 고친 뒤 (초록): 같은 테스트를 그대로 다시 돌린다")
green = [run(t, apply_coupon_v2) for t in tests]
assert all(green)

print("\n실패를 먼저 봤기 때문에, 초록이 '테스트가 원래 통과하던 것'이 아니라 '수정 덕분'임을 압니다.")
