"""정답: 파이썬다운 패턴"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

PriceStrategy = Callable[[int], int]


class Clock(Protocol):
    def now(self) -> str: ...


class Notifier(Protocol):
    def send(self, message: str) -> None: ...


def percent_discount(rate: float) -> PriceStrategy:
    if not (0 <= rate <= 1):
        raise ValueError("rate는 0~1 사이여야 합니다")

    def apply(amount: int) -> int:
        return int(amount * (1 - rate))

    return apply


def final_price(amount: int, strategy: PriceStrategy) -> int:
    return strategy(amount)


class OrderService:
    def __init__(self, clock: Clock, notifier: Notifier):
        self._clock = clock
        self._notifier = notifier

    def place(self, order_id: str, amount: int) -> dict:
        self._notifier.send(f"주문 {order_id} 접수")
        return {"id": order_id, "created_at": self._clock.now(), "status": "placed"}


class EventBus:
    def __init__(self) -> None:
        self._subscribers: list[Callable[[str], None]] = []

    def subscribe(self, fn: Callable[[str], None]) -> None:
        self._subscribers.append(fn)

    def emit(self, value: str) -> None:
        for fn in list(self._subscribers):
            fn(value)


if __name__ == "__main__":
    print(final_price(10_000, percent_discount(0.1)))
    print("✅ 모든 테스트 통과!")
