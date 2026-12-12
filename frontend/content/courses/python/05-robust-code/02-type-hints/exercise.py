"""과제: 타입 힌트가 붙은 유틸리티를 완성하세요.

1) first[T](items: Sequence[T]) -> T
   - 비어 있으면 ValueError
2) parse: overload
   - parse(str) -> int
   - parse(bytes) -> str
   - 구현은 str이면 int(), bytes면 decode()
3) Order(TypedDict): id: str, amount: int, note: NotRequired[str]
4) total_amount(orders: Sequence[Order]) -> int
5) Notifier(Protocol): send(message: str) -> None
6) ConsoleNotifier: send를 구현해 리스트에 기록

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NotRequired, Protocol, TypedDict, overload


def first[T](items: Sequence[T]) -> T:
    # TODO
    raise NotImplementedError("first를 구현하세요")


@overload
def parse(value: str) -> int: ...
@overload
def parse(value: bytes) -> str: ...
def parse(value: str | bytes) -> int | str:
    # TODO
    raise NotImplementedError("parse를 구현하세요")


class Order(TypedDict):
    id: str
    amount: int
    note: NotRequired[str]


def total_amount(orders: Sequence[Order]) -> int:
    # TODO
    return 0


class Notifier(Protocol):
    def send(self, message: str) -> None: ...


class ConsoleNotifier:
    def __init__(self) -> None:
        self.messages: list[str] = []

    def send(self, message: str) -> None:
        # TODO
        pass


if __name__ == "__main__":
    try:
        assert first([10, 20]) == 10
        assert first(["a"]) == "a"
        try:
            first([])
        except ValueError:
            pass
        else:
            raise AssertionError("빈 시퀀스는 ValueError여야 합니다")

        assert parse("42") == 42
        assert parse(b"hello") == "hello"
        assert isinstance(parse("42"), int)
        assert isinstance(parse(b"hello"), str)

        orders: list[Order] = [
            {"id": "HB-1", "amount": 1000},
            {"id": "HB-2", "amount": 2500, "note": "급행"},
        ]
        assert total_amount(orders) == 3500, total_amount(orders)
        assert total_amount([]) == 0

        notifier: Notifier = ConsoleNotifier()
        notifier.send("주문 접수")
        notifier.send("결제 완료")
        assert notifier.messages == ["주문 접수", "결제 완료"]

        assert hasattr(first, "__type_params__"), "PEP 695 제네릭이어야 합니다"
        assert len(first.__type_params__) == 1

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
