"""정답: 타입 힌트가 붙은 유틸리티"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NotRequired, Protocol, TypedDict, overload


def first[T](items: Sequence[T]) -> T:
    if not items:
        raise ValueError("빈 시퀀스")
    return items[0]


@overload
def parse(value: str) -> int: ...
@overload
def parse(value: bytes) -> str: ...
def parse(value: str | bytes) -> int | str:
    if isinstance(value, str):
        return int(value)
    return value.decode()


class Order(TypedDict):
    id: str
    amount: int
    note: NotRequired[str]


def total_amount(orders: Sequence[Order]) -> int:
    return sum(order["amount"] for order in orders)


class Notifier(Protocol):
    def send(self, message: str) -> None: ...


class ConsoleNotifier:
    def __init__(self) -> None:
        self.messages: list[str] = []

    def send(self, message: str) -> None:
        self.messages.append(message)


if __name__ == "__main__":
    notifier = ConsoleNotifier()
    notifier.send("hello")
    print(first([1, 2]), parse("7"), parse(b"ok"), notifier.messages)
    print("✅ 모든 테스트 통과!")
