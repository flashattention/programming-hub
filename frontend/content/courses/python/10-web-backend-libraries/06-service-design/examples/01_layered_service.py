"""예제 1: 도메인·포트·응용 서비스·인메모리 어댑터 분리"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol


class DomainError(Exception):
    code = "domain_error"


class UnknownSku(DomainError):
    code = "unknown_sku"


class OutOfStock(DomainError):
    code = "out_of_stock"


class InvalidQuantity(DomainError):
    code = "invalid_quantity"


@dataclass
class Product:
    sku: str
    name: str
    price_cents: int
    stock: int


@dataclass
class Order:
    customer_id: str
    lines: tuple[tuple[str, int, int], ...]
    total_cents: int
    created_at: datetime
    order_id: str = "ORD-1"


class CatalogPort(Protocol):
    def get(self, sku: str) -> Product | None: ...
    def reserve(self, sku: str, quantity: int) -> None: ...


class OrderStorePort(Protocol):
    def save(self, order: Order) -> None: ...


class CheckoutService:
    def __init__(self, catalog: CatalogPort, orders: OrderStorePort, clock) -> None:
        self.catalog = catalog
        self.orders = orders
        self.clock = clock

    def checkout(self, customer_id: str, items: dict[str, int]) -> Order:
        if not items:
            raise InvalidQuantity("주문 항목이 비어 있습니다")

        products: dict[str, Product] = {}
        for sku, quantity in items.items():
            if quantity <= 0:
                raise InvalidQuantity(f"수량은 1 이상이어야 합니다: {sku}")
            product = self.catalog.get(sku)
            if product is None:
                raise UnknownSku(f"상품을 찾을 수 없습니다: {sku}")
            if product.stock < quantity:
                raise OutOfStock(f"재고가 부족합니다: {sku}")
            products[sku] = product

        # 모든 검증이 끝난 뒤에만 재고를 변경한다.
        for sku, quantity in items.items():
            self.catalog.reserve(sku, quantity)

        lines = tuple(
            (sku, quantity, products[sku].price_cents * quantity)
            for sku, quantity in items.items()
        )
        order = Order(
            customer_id=customer_id,
            lines=lines,
            total_cents=sum(line[2] for line in lines),
            created_at=self.clock(),
        )
        self.orders.save(order)
        return order


class InMemoryCatalog:
    def __init__(self, products: dict[str, Product]) -> None:
        self.products = products

    def get(self, sku: str) -> Product | None:
        return self.products.get(sku)

    def reserve(self, sku: str, quantity: int) -> None:
        self.products[sku].stock -= quantity


@dataclass
class InMemoryOrderStore:
    orders: list[Order] = field(default_factory=list)

    def save(self, order: Order) -> None:
        self.orders.append(order)


def main() -> None:
    catalog = InMemoryCatalog(
        {
            "P-100": Product("P-100", "무선 키보드", 39000, stock=5),
            "P-200": Product("P-200", "USB-C 허브", 25500, stock=1),
        }
    )
    store = InMemoryOrderStore()
    service = CheckoutService(catalog, store, clock=lambda: datetime(2026, 12, 13, 9, 0))

    order = service.checkout("C-001", {"P-100": 2})
    print("주문:", order)
    print("남은 재고:", catalog.products["P-100"].stock, "저장된 주문:", len(store.orders))

    try:
        service.checkout("C-001", {"P-100": 5, "P-200": 2})
    except OutOfStock as exc:
        print("거부:", exc.code, exc)
    print("검증 실패 후 P-100 재고:", catalog.products["P-100"].stock)
    assert catalog.products["P-100"].stock == 3


if __name__ == "__main__":
    main()
