"""예제 3: 합성(has-a)으로 주문과 품목 구성하기"""

class OrderItem:
    def __init__(self, sku: str, qty: int, price_cents: int):
        if qty <= 0:
            raise ValueError("qty > 0")
        self.sku = sku
        self.qty = qty
        self.price_cents = price_cents

    def total_cents(self) -> int:
        return self.qty * self.price_cents


class Order:
    def __init__(self, order_id: str):
        self.order_id = order_id
        self.items: list[OrderItem] = []

    def add(self, item: OrderItem) -> None:
        self.items.append(item)

    @property
    def total_cents(self) -> int:
        return sum(item.total_cents() for item in self.items)

    @property
    def item_count(self) -> int:
        return sum(item.qty for item in self.items)


order = Order("HB-8001")
order.add(OrderItem("P-100", 2, 8500))
order.add(OrderItem("P-200", 1, 25000))
print(order.order_id, order.item_count, order.total_cents)
