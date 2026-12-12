"""과제: 의존성 역전된 CheckoutService 를 완성하세요.

`CheckoutService.checkout(customer_id, items, coupon=None)` 은 다음 순서로 동작해야 합니다.

1) items 가 비었거나 수량이 1 미만이면 InvalidQuantity
2) 각 SKU 를 catalog.get 으로 조회하고, 없으면 UnknownSku
3) 재고가 부족하면 OutOfStock
   - 모든 항목을 먼저 검증하고, 하나라도 실패하면 재고를 하나도 줄이지 않습니다.
4) 소계 = sum(단가 * 수량)
5) coupon 이 None 이면 할인 0
   - "SAVE10": 소계가 20,000원 이상이면 소계의 10%를 내림 할인
   - 그 밖의 쿠폰이거나 최소 금액을 못 넘으면 InvalidCoupon
6) 검증이 끝난 뒤 catalog.reserve 로 재고를 줄이고, Order 를 만들어 orders.save 에 저장합니다.
7) Order(customer_id, lines, subtotal_cents, discount_cents, total_cents, created_at) 를 반환합니다.
   - lines 는 (sku, quantity, line_total) 튜플의 튜플입니다.
   - created_at 은 self.clock() 결과입니다.

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol


class DomainError(Exception):
    code = "domain_error"


class InvalidQuantity(DomainError):
    code = "invalid_quantity"


class UnknownSku(DomainError):
    code = "unknown_sku"


class OutOfStock(DomainError):
    code = "out_of_stock"


class InvalidCoupon(DomainError):
    code = "invalid_coupon"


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
    subtotal_cents: int
    discount_cents: int
    total_cents: int
    created_at: datetime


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

    def checkout(self, customer_id: str, items: dict[str, int], coupon: str | None = None) -> Order:
        # TODO: 검증 → 할인 계산 → 재고 예약 → 저장 순서로 구현하세요.
        return Order(customer_id, (), 0, 0, 0, self.clock())


class FakeCatalog:
    def __init__(self, products: dict[str, Product]) -> None:
        self.products = products

    def get(self, sku: str) -> Product | None:
        return self.products.get(sku)

    def reserve(self, sku: str, quantity: int) -> None:
        self.products[sku].stock -= quantity


@dataclass
class FakeOrderStore:
    orders: list[Order] = field(default_factory=list)

    def save(self, order: Order) -> None:
        self.orders.append(order)


def make_service():
    catalog = FakeCatalog(
        {
            "P-100": Product("P-100", "무선 키보드", 39000, stock=5),
            "P-200": Product("P-200", "USB-C 허브", 25500, stock=5),
            "P-300": Product("P-300", "케이블 타이", 5000, stock=5),
        }
    )
    store = FakeOrderStore()
    service = CheckoutService(catalog, store, clock=lambda: datetime(2026, 12, 13, 9, 0))
    return catalog, store, service


if __name__ == "__main__":
    try:
        catalog, store, service = make_service()
        order = service.checkout("C-001", {"P-100": 2, "P-200": 1}, coupon="SAVE10")
        assert order.subtotal_cents == 103500, f"소계가 다릅니다: {order.subtotal_cents}"
        assert order.discount_cents == 10350, f"할인이 다릅니다: {order.discount_cents}"
        assert order.total_cents == 93150, f"합계가 다릅니다: {order.total_cents}"
        assert order.created_at == datetime(2026, 12, 13, 9, 0), "clock 주입이 반영되지 않았습니다"
        assert order.lines == (("P-100", 2, 78000), ("P-200", 1, 25500)), order.lines
        assert len(store.orders) == 1 and store.orders[0] is order, "저장이 호출되지 않았습니다"
        assert catalog.products["P-100"].stock == 3, "재고가 예약되지 않았습니다"

        catalog, store, service = make_service()
        try:
            service.checkout("C-001", {"P-100": 1, "P-200": 9})
        except OutOfStock:
            pass
        else:
            raise AssertionError("재고 부족은 OutOfStock 이어야 합니다")
        assert catalog.products["P-100"].stock == 5, "실패한 주문이 재고를 줄였습니다"
        assert store.orders == [], "실패한 주문이 저장되었습니다"

        catalog, store, service = make_service()
        try:
            service.checkout("C-001", {"P-300": 1}, coupon="SAVE10")
        except InvalidCoupon:
            pass
        else:
            raise AssertionError("최소 금액 미만 SAVE10 은 InvalidCoupon 이어야 합니다")

        for bad in ({"P-999": 1}, {"P-100": 0}):
            catalog, store, service = make_service()
            expected = UnknownSku if "P-999" in bad else InvalidQuantity
            try:
                service.checkout("C-001", bad)
            except expected:
                pass
            else:
                raise AssertionError(f"{bad} 는 {expected.__name__} 여야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as exc:
        print(f"❌ 아직 통과하지 못했습니다: {exc}")
        raise SystemExit(1)
