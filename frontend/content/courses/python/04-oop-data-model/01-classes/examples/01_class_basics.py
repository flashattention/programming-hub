"""예제 1: class 와 __init__ 로 주문 객체 만들기"""

class Order:
    def __init__(self, order_id: str, status: str = "PENDING"):
        self.order_id = order_id
        self.status = status
        self.items: list[dict] = []

    def add_item(self, sku: str, qty: int, price_cents: int) -> None:
        if qty <= 0:
            raise ValueError("수량은 1 이상이어야 합니다")
        self.items.append({"sku": sku, "qty": qty, "price_cents": price_cents})

    def total_cents(self) -> int:
        return sum(i["qty"] * i["price_cents"] for i in self.items)

    def __repr__(self) -> str:
        return f"Order({self.order_id!r}, status={self.status!r}, items={len(self.items)})"


order = Order("HB-8001")
order.add_item("P-100", 2, 8500)
order.add_item("P-200", 1, 25000)
print(order)
print("total:", order.total_cents())

try:
    order.add_item("P-300", 0, 5000)
except ValueError as e:
    print("거부:", e)
