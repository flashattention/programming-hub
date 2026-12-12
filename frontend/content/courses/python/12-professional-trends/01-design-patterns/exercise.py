"""과제: 파이썬다운 패턴을 구현하세요.

1) percent_discount(rate) -> Callable[[int], int]
   - amount * (1 - rate)를 int로 반환
   - rate가 0~1 밖이면 ValueError
2) final_price(amount, strategy) -> int
3) OrderService(clock, notifier)
   - place(order_id, amount) -> dict: {"id", "created_at", "status"}
   - status는 "placed"
   - notifier.send(f"주문 {order_id} 접수") 호출
4) EventBus
   - subscribe(fn), emit(value): 등록 순서대로 호출

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

PriceStrategy = Callable[[int], int]


class Clock(Protocol):
    def now(self) -> str: ...


class Notifier(Protocol):
    def send(self, message: str) -> None: ...


def percent_discount(rate: float) -> PriceStrategy:
    # TODO
    raise NotImplementedError("percent_discount를 구현하세요")


def final_price(amount: int, strategy: PriceStrategy) -> int:
    # TODO
    return 0


class OrderService:
    def __init__(self, clock: Clock, notifier: Notifier):
        self._clock = clock
        self._notifier = notifier

    def place(self, order_id: str, amount: int) -> dict:
        # TODO
        return {}


class EventBus:
    def __init__(self) -> None:
        self._subscribers: list[Callable[[str], None]] = []

    def subscribe(self, fn: Callable[[str], None]) -> None:
        # TODO
        pass

    def emit(self, value: str) -> None:
        # TODO
        pass


if __name__ == "__main__":
    try:
        assert percent_discount(0.1)(10_000) == 9000
        assert percent_discount(0)(10_000) == 10_000
        assert percent_discount(1)(10_000) == 0
        for bad in (-0.1, 1.1):
            try:
                percent_discount(bad)
            except ValueError:
                pass
            else:
                raise AssertionError("rate 범위 위반은 ValueError여야 합니다")

        assert final_price(10_000, percent_discount(0.25)) == 7500
        assert final_price(10_000, lambda x: x + 500) == 10500

        class FakeClock:
            def now(self) -> str:
                return "TEST"

        class FakeNotifier:
            def __init__(self) -> None:
                self.messages: list[str] = []

            def send(self, message: str) -> None:
                self.messages.append(message)

        notifier = FakeNotifier()
        service = OrderService(FakeClock(), notifier)
        result = service.place("HB-1", 1000)
        assert result == {"id": "HB-1", "created_at": "TEST", "status": "placed"}, result
        assert notifier.messages == ["주문 HB-1 접수"], notifier.messages

        bus = EventBus()
        seen: list[str] = []
        bus.subscribe(seen.append)
        bus.subscribe(lambda v: seen.append(v.upper()))
        bus.emit("a")
        assert seen == ["a", "A"], seen

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
