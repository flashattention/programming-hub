"""과제: dataclass와 StrEnum으로 주문 값 객체를 완성하세요.

1) Status(StrEnum): PENDING="pending", PAID="paid", CANCELLED="cancelled"

2) LineItem (frozen=True, slots=True)
   - sku: str, qty: int, unit_price_cents: int
   - __post_init__: qty <= 0 이면 ValueError, unit_price_cents < 0 이면 ValueError
   - total_cents 프로퍼티: qty * unit_price_cents

3) Order (dataclass)
   - order_id: str, status: Status = Status.PENDING
   - items: list[LineItem] = field(default_factory=list)
   - __post_init__: order_id가 "HB-"로 시작하지 않으면 ValueError
   - add_item(item): items에 추가
   - total_cents 프로퍼티: 모든 항목 합
   - __len__: 항목 수

실행: python exercise.py
정답: solution.py
"""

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
        # TODO: 검증
        pass

    @property
    def total_cents(self) -> int:
        # TODO
        return 0


@dataclass
class Order:
    order_id: str
    status: Status = Status.PENDING
    items: list[LineItem] = field(default_factory=list)

    def __post_init__(self) -> None:
        # TODO: order_id 검증
        pass

    def add_item(self, item: LineItem) -> None:
        # TODO
        pass

    @property
    def total_cents(self) -> int:
        # TODO
        return 0

    def __len__(self) -> int:
        # TODO
        return 0


if __name__ == "__main__":
    try:
        from dataclasses import FrozenInstanceError

        item = LineItem("P-100", 2, 8500)
        assert item.total_cents == 17000, item.total_cents
        assert isinstance(hash(item), int), "frozen dataclass는 해시 가능해야 합니다"

        try:
            item.qty = 3
        except FrozenInstanceError:
            pass
        else:
            raise AssertionError("frozen 필드 대입은 FrozenInstanceError여야 합니다")

        for args in (("P-100", 0, 100), ("P-100", 1, -1)):
            try:
                LineItem(*args)
            except ValueError:
                pass
            else:
                raise AssertionError(f"{args} 는 ValueError여야 합니다")

        order = Order("HB-8001")
        assert order.status is Status.PENDING
        assert order.status == "pending", "StrEnum은 문자열과 호환되어야 합니다"
        assert len(order) == 0
        assert order.total_cents == 0

        order.add_item(item)
        order.add_item(LineItem("P-200", 1, 25000))
        assert len(order) == 2, len(order)
        assert order.total_cents == 42000, order.total_cents

        other = Order("HB-8002")
        assert other.items == [], "가변 기본값은 인스턴스마다 독립이어야 합니다"
        other.items.append(LineItem("P-300", 1, 100))
        assert len(order) == 2, "다른 주문의 항목이 섞이면 안 됩니다"

        try:
            Order("XX-1")
        except ValueError:
            pass
        else:
            raise AssertionError("잘못된 주문 ID는 ValueError여야 합니다")

        assert Order("HB-8001", items=[item]) == Order("HB-8001", items=[item])

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
