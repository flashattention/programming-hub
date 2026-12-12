# 실습: 클로저로 '설정이 들어간 함수' 만들기
#
# 아래 네 가지를 완성하세요. 채점 구역이 여러 입력(경계값 포함)으로 호출해 검증합니다.
#
# [A] make_sequence(prefix, *, start=1, width=4)
#       호출할 때마다 다음 번호를 돌려주는 함수 next_id() 를 만들어 돌려줍니다.
#         seq = make_sequence("ORD")  →  seq() == "ORD-0001", seq() == "ORD-0002", ...
#         make_sequence("RF", start=99, width=2) → "RF-99", "RF-100", ...
#       make_sequence 를 두 번 부르면 서로 독립된 발급기여야 합니다. (nonlocal 을 쓰세요. global 금지)
#
# [B] make_discount(rate, *, cap=None)
#       price 를 받아 할인된 가격을 돌려주는 함수를 만들어 돌려줍니다.
#         할인액 = price * rate // 100, 단 cap 이 None 이 아니면 할인액은 cap 을 넘지 않습니다
#         결과 = price - 할인액
#       rate 가 0~100 범위를 벗어나면 make_discount 를 "부르는 순간" ValueError 를 냅니다.
#
# [C] make_limit_checkers(limits)   ← 지금 버전에는 늦은 바인딩 버그가 있습니다
#       limits 의 각 한도마다 "amount <= 한도" 를 검사하는 함수를 만들어 리스트로 돌려줍니다.
#
# [D] partial
#       jeju_member_fee : shipping_fee 에 region="jeju", member=True 를 고정한 함수 (functools.partial 로)

from functools import partial


def shipping_fee(total, *, region="domestic", member=False):
    """지난 강의의 배송비 함수 (완성본, 수정하지 마세요)."""
    if total <= 0:
        raise ValueError(f"주문 금액은 0보다 커야 합니다: {total}")
    threshold = 30000 if member else 50000
    fee = 0 if total >= threshold else 3000
    if region == "jeju":
        fee += 3000
    return fee


def make_sequence(prefix, *, start=1, width=4):
    # TODO A
    def next_id():
        return None

    return next_id


def make_discount(rate, *, cap=None):
    # TODO B
    def apply(price):
        return price

    return apply


def make_limit_checkers(limits):
    # TODO C: 모든 검사 함수가 마지막 한도만 봅니다. 고치세요.
    checkers = []
    for limit in limits:
        checkers.append(lambda amount: amount <= limit)
    return checkers


# TODO D
jeju_member_fee = None


seq = make_sequence("ORD")
print("발급:", seq(), seq())
print("10% 할인, 상한 5000:", make_discount(10, cap=5000)(80000))
print("한도 검사:", [check(15000) for check in make_limit_checkers([10000, 20000, 30000])])

# ---- 자가 채점 (이 아래는 수정하지 마세요)
import functools


def raises(exc_type, func, *args, **kwargs):
    try:
        func(*args, **kwargs)
    except exc_type:
        return True
    return False


# [A]
web = make_sequence("WEB")
app = make_sequence("APP")
got = [web(), web(), app(), web(), app()]
assert got == ["WEB-0001", "WEB-0002", "APP-0001", "WEB-0003", "APP-0002"], f"A: 두 발급기는 서로 독립이어야 합니다: {got}"
refund = make_sequence("RF", start=99, width=2)
got = [refund(), refund(), refund()]
assert got == ["RF-99", "RF-100", "RF-101"], f"A: start=99, width=2 결과가 다릅니다: {got}"
zero = make_sequence("T", start=0, width=3)
assert zero() == "T-000" and zero() == "T-001", "A: start=0 이면 첫 번호는 0 입니다 (경계값)"
assert make_sequence("WEB")() == "WEB-0001", "A: 새로 만든 발급기는 처음부터 시작해야 합니다 (global 을 쓰지 않았는지 확인하세요)"
assert web.__closure__, "A: next_id 는 바깥 변수를 기억하는 클로저여야 합니다"

# [B]
d10 = make_discount(10)
assert [d10(p) for p in (20000, 59000, 0, 9)] == [18000, 53100, 0, 9], "B: 10% 할인 결과가 다릅니다 (price * rate // 100 을 뺍니다)"
capped = make_discount(10, cap=5000)
assert [capped(p) for p in (30000, 50000, 50010, 80000)] == [27000, 45000, 45010, 75000], "B: 할인액은 cap(5000) 을 넘지 않아야 합니다 (경계값 50000 포함)"
assert make_discount(30, cap=0)(10000) == 10000, "B: cap=0 이면 할인이 없습니다 (cap 이 0 일 때 'if cap:' 은 거짓이라는 점을 주의하세요)"
assert make_discount(0)(12345) == 12345 and make_discount(100)(12345) == 0, "B: rate 0 과 100 도 허용합니다 (경계값)"
assert raises(ValueError, make_discount, 101), "B: rate 가 100 보다 크면 make_discount 를 부를 때 ValueError"
assert raises(ValueError, make_discount, -1), "B: rate 가 음수이면 make_discount 를 부를 때 ValueError"
assert d10(20000) == 18000 and capped(80000) == 75000, "B: 여러 할인 함수가 서로 설정을 공유하면 안 됩니다"

# [C]
checks = make_limit_checkers([10000, 20000, 30000])
assert len(checks) == 3, "C: 한도 개수만큼 함수를 만들어야 합니다"
got = [check(15000) for check in checks]
assert got == [False, True, True], f"C: 15000 은 한도 10000 을 넘고 20000·30000 이하입니다. 결과: {got} — 늦은 바인딩을 고치세요"
assert [check(10000) for check in checks] == [True, True, True], "C: 한도와 같은 금액은 통과입니다 (경계값)"
assert [check(30001) for check in checks] == [False, False, False], "C: 모든 한도를 넘는 경우"
assert make_limit_checkers([]) == [], "C: 빈 목록이면 빈 리스트"

# [D]
assert isinstance(jeju_member_fee, functools.partial), "D: jeju_member_fee 는 functools.partial 로 만드세요"
assert [jeju_member_fee(t) for t in (29999, 30000, 120000)] == [6000, 3000, 3000], "D: region='jeju', member=True 를 고정해야 합니다"
assert jeju_member_fee.func is shipping_fee, "D: shipping_fee 를 감싸야 합니다"
print("✅ 모든 테스트 통과!")
