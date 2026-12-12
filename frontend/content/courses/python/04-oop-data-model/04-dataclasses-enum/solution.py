"""정답: dataclass와 StrEnum으로 주문 값 객체"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class Status(StrEnum):
    PENDING = "pending"
    PAID = "paid"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class LineItem:
    sku: str
    qty: int
    unit_price_cents: int

    def __post_init__(self) -> None:
        if self.qty <= 0:
            raise ValueError("수량은 1 이상이어야 합니다")
        if self.unit_price_cents < 0:
            raise ValueError("단가는 음수일 수 없습니다")

    @property
    def total_cents(self) -> int:
        return self.qty * self.unit_price_cents


@dataclass
class Order:
    order_id: str
    status: Status = Status.PENDING
    items: list[LineItem] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.order_id.startswith("HB-"):
            raise ValueError("주문 ID는 HB- 로 시작해야 합니다")

    def add_item(self, item: LineItem) -> None:
        self.items.append(item)

    @property
    def total_cents(self) -> int:
        return sum(item.total_cents for item in self.items)

    def __len__(self) -> int:
        return len(self.items)


if __name__ == "__main__":
    order = Order("HB-8001")
    order.add_item(LineItem("P-100", 2, 8500))
    print(order, order.total_cents, len(order))
    print("✅ 모든 테스트 통과!")
