"""예제 1: assert 기반 테스트와 예외 검증"""

import pytest


class Order:
    def __init__(self, order_id: str):
        self.order_id = order_id
        self.items: list[tuple[str, int, int]] = []

    def add_item(self, sku: str, qty: int, price_cents: int) -> None:
        if qty <= 0:
            raise ValueError("수량은 1 이상이어야 합니다")
        self.items.append((sku, qty, price_cents))

    @property
    def total_cents(self) -> int:
        return sum(qty * price for _, qty, price in self.items)


def test_total_cents():
    order = Order("HB-1")
    order.add_item("P-100", 2, 8500)
    assert order.total_cents == 17000


def test_quantity_must_be_positive():
    with pytest.raises(ValueError, match="수량"):
        Order("HB-1").add_item("P-100", 0, 8500)


def test_empty_order_is_zero():
    assert Order("HB-1").total_cents == 0


if __name__ == "__main__":
    test_total_cents()
    test_quantity_must_be_positive()
    test_empty_order_is_zero()
    print("✅ 예제 테스트 통과")
