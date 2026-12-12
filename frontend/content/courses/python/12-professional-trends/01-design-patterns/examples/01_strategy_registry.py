"""예제 1: 전략 함수와 레지스트리 팩토리"""

from collections.abc import Callable

PriceStrategy = Callable[[int], int]


def no_discount(amount: int) -> int:
    return amount


def percent_discount(rate: float) -> PriceStrategy:
    def apply(amount: int) -> int:
        return int(amount * (1 - rate))
    return apply


def final_price(amount: int, strategy: PriceStrategy) -> int:
    return strategy(amount)


print(final_price(10_000, no_discount))
print(final_price(10_000, percent_discount(0.1)))


Handler = Callable[[dict], str]
registry: dict[str, Handler] = {}


def register(kind: str):
    def decorator(fn: Handler) -> Handler:
        registry[kind] = fn
        return fn
    return decorator


@register("order")
def handle_order(event: dict) -> str:
    return f"주문 {event['id']}"


@register("refund")
def handle_refund(event: dict) -> str:
    return f"환불 {event['id']}"


def dispatch(event: dict) -> str:
    handler = registry.get(event["type"])
    if handler is None:
        raise ValueError(f"알 수 없는 이벤트: {event['type']}")
    return handler(event)


print(dispatch({"type": "order", "id": "HB-1"}))
print(dispatch({"type": "refund", "id": "HB-2"}))
try:
    dispatch({"type": "unknown"})
except ValueError as e:
    print("거부:", e)
