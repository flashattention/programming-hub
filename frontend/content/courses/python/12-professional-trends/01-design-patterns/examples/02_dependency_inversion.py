"""예제 2: 어댑터와 의존성 주입"""

from typing import Protocol


class Clock(Protocol):
    def now(self) -> str: ...


class PaymentGateway(Protocol):
    def charge(self, amount: int) -> str: ...


class SystemClock:
    def now(self) -> str:
        return "2026-12-13T00:00:00"


class FakeClock:
    def now(self) -> str:
        return "TEST-NOW"


class HttpGateway:
    def charge(self, amount: int) -> str:
        return f"http-tx-{amount}"


class FakeGateway:
    def charge(self, amount: int) -> str:
        return f"fake-tx-{amount}"


class OrderService:
    def __init__(self, clock: Clock, gateway: PaymentGateway):
        self._clock = clock
        self._gateway = gateway

    def place(self, order_id: str, amount: int) -> dict:
        tx = self._gateway.charge(amount)
        return {"id": order_id, "paid_at": self._clock.now(), "tx": tx}


print(OrderService(SystemClock(), HttpGateway()).place("HB-1", 1000))
print(OrderService(FakeClock(), FakeGateway()).place("HB-2", 2500))
