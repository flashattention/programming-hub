# 실습: 주문 처리 함수 세 개 완성하기
#
# 아래 세 함수를 완성하세요. 파일 맨 아래 채점 구역이 여러 입력(경계값 포함)으로 함수를 호출해 검증합니다.
#
# [A] shipping_fee(total, *, region="domestic", member=False)
#       - 기본 배송비 3,000원. 단, total 이 기준 금액 "이상"이면 0원
#         기준 금액: 회원(member=True) 30,000원, 비회원 50,000원
#       - region == "jeju" 이면 기본 배송비와 상관없이 3,000원을 더합니다
#       - total 이 0 이하이면 ValueError 를 냅니다
#       - region 과 member 는 키워드 전용 매개변수여야 합니다 (시그니처의 * 를 지우지 마세요)
#       - docstring 을 적습니다
#
# [B] order_total(*prices, discount=0)
#       - 넘겨받은 가격을 모두 더한 뒤 discount(%) 를 적용한 정수 금액: 합계 * (100 - discount) // 100
#       - 인자가 하나도 없으면 0
#       - discount 가 0~100 범위를 벗어나면 ValueError
#
# [C] tag_order(order_id, tags=[], **extra)   ← 지금 버전에는 버그가 있습니다
#       - {"id": order_id, "tags": [...], **extra} 딕셔너리를 돌려줍니다
#       - tags 뒤에 "new" 를 붙입니다. tags 를 넘기지 않으면 ["new"] 입니다
#       - 여러 번 호출해도 결과가 서로 섞이지 않아야 하고, 호출한 쪽이 넘긴 리스트(또는 튜플)를 바꾸면 안 됩니다
#       - extra 로 받은 키워드 인자는 결과 딕셔너리에 그대로 들어갑니다


def shipping_fee(total, *, region="domestic", member=False):
    # TODO A: docstring 을 적고 규칙대로 배송비를 돌려주세요.
    pass


def order_total(*prices, discount=0):
    # TODO B
    pass


def tag_order(order_id, tags=[], **extra):
    # TODO C: 가변 기본값 함정을 고치세요. (tags=None 으로 바꾸고, 본문에서 새 리스트를 만듭니다)
    tags.append("new")
    return {"id": order_id, "tags": tags, **extra}


print("shipping_fee(42000) =", shipping_fee(42000))
print("shipping_fee(30000, member=True) =", shipping_fee(30000, member=True))
print("order_total(12000, 3500, discount=10) =", order_total(12000, 3500, discount=10))
print("tag_order('A1') =", tag_order("A1"))

# ---- 자가 채점 (이 아래는 수정하지 마세요)
import inspect


def raises(exc_type, func, *args, **kwargs):
    """func(*args, **kwargs) 가 exc_type 예외를 내면 True."""
    try:
        func(*args, **kwargs)
    except exc_type:
        return True
    return False


# [A] shipping_fee
cases = [
    ((49999,), {}, 3000),
    ((50000,), {}, 0),
    ((50001,), {}, 0),
    ((1,), {}, 3000),
    ((29999,), {"member": True}, 3000),
    ((30000,), {"member": True}, 0),
    ((49999,), {"member": False}, 3000),
    ((42000,), {"region": "jeju"}, 6000),
    ((50000,), {"region": "jeju"}, 3000),
    ((30000,), {"region": "jeju", "member": True}, 3000),
    ((12000,), {"region": "domestic", "member": True}, 3000),
]
for args, kwargs, expected in cases:
    got = shipping_fee(*args, **kwargs)
    assert got == expected, f"A: shipping_fee({args[0]}, **{kwargs}) 는 {expected} 이어야 하는데 {got!r} 입니다"
assert raises(ValueError, shipping_fee, 0), "A: total 이 0 이면 ValueError 를 내야 합니다 (경계값)"
assert raises(ValueError, shipping_fee, -5000), "A: total 이 음수이면 ValueError 를 내야 합니다"
assert raises(TypeError, shipping_fee, 42000, "jeju"), "A: region 과 member 는 키워드 전용이어야 합니다 (시그니처에 * 를 넣으세요)"
assert raises(TypeError, shipping_fee, 42000, "jeju", True), "A: 위치 인자로 member 를 넘길 수 없어야 합니다"
assert shipping_fee.__doc__ and len(shipping_fee.__doc__.strip()) >= 10, "A: shipping_fee 에 docstring 을 적으세요"

# [B] order_total
assert order_total() == 0, "B: 인자가 없으면 0 입니다"
assert order_total(12000) == 12000, "B: 상품이 하나일 때"
assert order_total(12000, 3500, 8000) == 23500, "B: 여러 개의 위치 인자를 모두 더합니다 (*prices)"
assert order_total(12000, 3500, discount=10) == 13950, "B: discount=10 이면 합계 * 90 // 100 입니다"
assert order_total(9999, discount=100) == 0, "B: discount=100 이면 0 입니다 (경계값)"
assert order_total(9999, discount=0) == 9999, "B: discount=0 이면 그대로입니다 (경계값)"
assert order_total(*[1000] * 7, discount=15) == 5950, "B: 별표로 풀어 넘긴 인자도 처리해야 합니다"
assert raises(ValueError, order_total, 1000, discount=101), "B: discount 가 100 보다 크면 ValueError"
assert raises(ValueError, order_total, 1000, discount=-1), "B: discount 가 음수이면 ValueError"
assert inspect.signature(order_total).parameters["discount"].kind is inspect.Parameter.KEYWORD_ONLY, "B: discount 는 *prices 뒤의 키워드 전용 매개변수입니다"

# [C] tag_order
o1 = tag_order("A1")
o2 = tag_order("A2")
assert o1 == {"id": "A1", "tags": ["new"]}, f"C: tag_order('A1') 결과가 다릅니다: {o1}"
assert o2 == {"id": "A2", "tags": ["new"]}, f"C: 두 번째 호출에 태그가 쌓였습니다: {o2} — 가변 기본값 함정입니다"
assert o1["tags"] is not o2["tags"], "C: 호출마다 새 리스트를 만들어야 합니다"
vip = ["vip"]
o3 = tag_order("A3", vip)
assert o3["tags"] == ["vip", "new"], f"C: 넘겨받은 태그 뒤에 'new' 를 붙입니다: {o3}"
assert vip == ["vip"], "C: 호출한 쪽의 리스트를 바꾸면 안 됩니다 (list(tags) 로 복사하세요)"
o4 = tag_order("A4", ("gift",), channel="app", coupon="WELCOME")
assert o4 == {"id": "A4", "tags": ["gift", "new"], "channel": "app", "coupon": "WELCOME"}, f"C: 튜플 태그와 **extra 를 처리해야 합니다: {o4}"
assert tag_order("A5") == {"id": "A5", "tags": ["new"]}, "C: 여러 번 호출한 뒤에도 기본 태그는 ['new'] 하나여야 합니다"
assert tag_order.__defaults__ is None or all(d is None or isinstance(d, (str, int, tuple)) for d in tag_order.__defaults__), "C: 기본값으로 가변 객체를 쓰지 마세요"
print("✅ 모든 테스트 통과!")
