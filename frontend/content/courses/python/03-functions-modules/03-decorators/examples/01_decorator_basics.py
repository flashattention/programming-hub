# 데코레이터의 정체: 함수를 받아 함수를 돌려주는 함수
import functools

print("== @ 없이 손으로 감싸기 ==")


def log_calls_simple(func):
    print(f"  [정의 시점] log_calls_simple 이 {func.__name__} 를 감쌉니다")  # def 실행 때 한 번

    def wrapper(order_id):
        print(f"  → {func.__name__}({order_id!r}) 호출")  # 호출할 때마다
        result = func(order_id)
        print(f"  ← 결과 {result!r}")
        return result

    return wrapper


def fetch_order(order_id):
    return {"id": order_id, "status": "paid"}


original = fetch_order
fetch_order = log_calls_simple(fetch_order)
fetch_order("A1")
print("  이름이 가리키는 것이 바뀌었나:", fetch_order is not original)

print()
print("== @ 문법은 같은 대입의 줄임입니다 ==")


@log_calls_simple
def fetch_stock(sku):
    return {"sku": sku, "qty": 7}


print("  (아직 호출 전)")
fetch_stock("KB-01")
fetch_stock("MS-02")

print()
print("== wraps 가 없으면 이름과 docstring 이 사라집니다 ==")


def log_calls_no_wraps(func):
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)

    return wrapper


def log_calls(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        print(f"  → {func.__name__} args={args} kwargs={kwargs}")
        result = func(*args, **kwargs)
        print(f"  ← {func.__name__} = {result!r}")
        return result

    return wrapper


@log_calls_no_wraps
def refund(order_id, amount, *, reason="단순 변심"):
    """주문 금액을 환불한다."""
    return f"{order_id} {amount:,}원 환불({reason})"


@log_calls
def cancel(order_id, *, restock=True):
    """주문을 취소하고 필요하면 재고를 되돌린다."""
    return f"{order_id} 취소, 재고 복구={restock}"


print("  wraps 없음:", refund.__name__, "/", refund.__doc__)
print("  wraps 있음:", cancel.__name__, "/", cancel.__doc__)
print("  원래 함수 :", cancel.__wrapped__)

print()
print("== *args/**kwargs 덕분에 어떤 시그니처에도 붙습니다 ==")
cancel("A2")
cancel("A3", restock=False)

print()
print("== 흔한 실수: return 을 빠뜨린 wrapper ==")


def forgot_return(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        func(*args, **kwargs)  # 실행은 하지만 결과를 버립니다

    return wrapper


@forgot_return
def order_total(*prices):
    return sum(prices)


print("  order_total(1000, 2000) =", order_total(1000, 2000), "← 항상 None")
