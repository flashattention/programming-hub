"""예제 1: 기본 타입 힌트와 런타임 introspection"""

from collections.abc import Callable, Sequence
from typing import get_type_hints


def total_cents(prices: Sequence[int], discount: float = 0.0) -> int:
    return int(sum(prices) * (1 - discount))


def find_order(order_id: str) -> dict[str, object] | None:
    if order_id == "HB-1":
        return {"id": order_id, "amount": 1000}
    return None


def apply(fn: Callable[[int], str], value: int) -> str:
    return fn(value)


print(total_cents([1000, 2500], 0.1))
print(find_order("HB-1"))
print(apply(str, 42))

hints = get_type_hints(total_cents)
print("hints:", hints)
print("annotations:", total_cents.__annotations__)

# 타입 힌트는 런타임 검증이 아니다
try:
    total_cents(["1000"], 0)
except TypeError as e:
    print("런타임 검증 없음 → TypeError:", e)
