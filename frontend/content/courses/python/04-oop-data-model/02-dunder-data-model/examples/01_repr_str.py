"""예제 1: __repr__ / __str__ / __format__"""

from datetime import date


class Order:
    def __init__(self, order_id: str, status: str, total_cents: int):
        self.order_id = order_id
        self.status = status
        self.total_cents = total_cents

    def __repr__(self) -> str:
        return (
            f"Order(order_id={self.order_id!r}, "
            f"status={self.status!r}, total_cents={self.total_cents!r})"
        )

    def __str__(self) -> str:
        return f"주문 {self.order_id} · {self.status} · {self.total_cents / 100:,.0f}원"

    def __format__(self, spec: str) -> str:
        if spec == "short":
            return self.order_id
        return format(str(self), spec)


order = Order("HB-8001", "PAID", 42500)
print(repr(order))
print(str(order))
print(f"{order}")
print(f"{order:short}")
print([order])
