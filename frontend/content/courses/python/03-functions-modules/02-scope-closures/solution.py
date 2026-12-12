# 정답: 클로저로 '설정이 들어간 함수' 만들기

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
    """호출할 때마다 prefix-번호 를 차례로 돌려주는 함수를 만든다."""
    current = start - 1

    def next_id():
        nonlocal current  # 바깥 함수의 current 에 대입하므로 nonlocal 이 필요합니다
        current += 1
        return f"{prefix}-{current:0{width}d}"

    return next_id


def make_discount(rate, *, cap=None):
    """rate(%) 할인을, 할인액이 cap 을 넘지 않게 적용하는 함수를 만든다."""
    if not 0 <= rate <= 100:
        raise ValueError(f"할인율은 0~100 이어야 합니다: {rate}")

    def apply(price):
        amount_off = price * rate // 100
        if cap is not None:
            amount_off = min(amount_off, cap)
        return price - amount_off

    return apply


def make_limit_checkers(limits):
    """한도마다 amount <= 한도 를 검사하는 함수 리스트를 만든다."""

    def make_checker(limit):  # 호출마다 새 지역 변수 limit 이 생겨 값이 고정됩니다
        return lambda amount: amount <= limit

    return [make_checker(limit) for limit in limits]


jeju_member_fee = partial(shipping_fee, region="jeju", member=True)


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
