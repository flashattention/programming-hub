# 인자를 넘기는 여러 방법과, 안 되는 호출이 내는 TypeError
def shipping_fee(total, *, region="domestic", member=False):
    """키워드 전용 옵션을 가진 배송비 함수."""
    threshold = 30000 if member else 50000
    fee = 0 if total >= threshold else 3000
    if region == "jeju":
        fee += 3000
    return fee


def try_call(label, func, *args, **kwargs):
    """호출을 시도하고 결과나 오류를 한 줄로 보여 준다. (*args/**kwargs 를 그대로 넘기는 예)"""
    try:
        print(f"  {label:<40} → {func(*args, **kwargs)}")
    except TypeError as error:
        print(f"  {label:<40} → TypeError: {error}")


print("== 키워드 전용(*) 매개변수 ==")
try_call("shipping_fee(42000)", shipping_fee, 42000)
try_call("shipping_fee(42000, member=True)", shipping_fee, 42000, member=True)
try_call("shipping_fee(42000, region='jeju')", shipping_fee, 42000, region="jeju")
try_call("shipping_fee(42000, 'jeju', True)", shipping_fee, 42000, "jeju", True)
try_call("shipping_fee()", shipping_fee)
try_call("shipping_fee(42000, membr=True)  # 오타", shipping_fee, 42000, membr=True)

print()
print("== *args: 개수가 정해지지 않은 위치 인자 ==")


def order_total(*prices, discount=0):
    print(f"    prices={prices!r}, discount={discount}")
    return sum(prices) * (100 - discount) // 100


try_call("order_total(12000, 3500, 8000)", order_total, 12000, 3500, 8000)
try_call("order_total(12000, 3500, discount=10)", order_total, 12000, 3500, discount=10)
try_call("order_total()", order_total)

print()
print("== **kwargs: 개수가 정해지지 않은 키워드 인자 ==")


def log_event(event, **fields):
    pairs = " ".join(f"{key}={value}" for key, value in fields.items())
    return f"[{event}] {pairs}"


print(" ", log_event("payment", order_id="A1", amount=59000, method="card"))
print(" ", log_event("login", user="kim"))

print()
print("== 호출할 때 별표로 풀어 넘기기 ==")
cart = [12000, 3500, 8000]
options = {"discount": 10}
print("  order_total(*cart, **options) =", order_total(*cart, **options))
record = {"order_id": "B7", "amount": 4500}
print(" ", log_event("refund", **record))

print()
print("== 위치 전용(/) — 내장 함수에서 자주 보입니다 ==")
try_call("len([1, 2, 3])", len, [1, 2, 3])
try_call("len(obj=[1, 2, 3])", len, obj=[1, 2, 3])


def mask(card_number, /, keep=4):
    return "*" * (len(card_number) - keep) + card_number[-keep:]


try_call("mask('1234567812345678')", mask, "1234567812345678")
try_call("mask(card_number='1234567812345678')", mask, card_number="1234567812345678")

print()
print("== 같은 매개변수를 두 번 채우면 ==")


def refund(order_id, amount):
    return f"{order_id}: {amount:,}원 환불"


try_call("refund('A1', 5000)", refund, "A1", 5000)
try_call("refund('A1', order_id='A2')", refund, "A1", order_id="A2")
