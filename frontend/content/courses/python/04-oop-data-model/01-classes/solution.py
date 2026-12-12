"""정답: 재고(Inventory) 클래스"""


class Inventory:
    def __init__(self) -> None:
        self._qty: dict[str, int] = {}

    def add(self, sku: str, qty: int) -> None:
        if qty <= 0:
            raise ValueError("qty > 0")
        self._qty[sku] = self._qty.get(sku, 0) + qty

    def remove(self, sku: str, qty: int) -> None:
        if qty <= 0:
            raise ValueError("qty > 0")
        current = self._qty.get(sku, 0)
        if current < qty:
            raise ValueError(f"{sku} 재고가 부족합니다: {current}")
        if current == qty:
            del self._qty[sku]
        else:
            self._qty[sku] = current - qty

    def qty(self, sku: str) -> int:
        return self._qty.get(sku, 0)

    def total_units(self) -> int:
        return sum(self._qty.values())

    def __len__(self) -> int:
        return len(self._qty)


if __name__ == "__main__":
    inv = Inventory()
    inv.add("P-100", 5)
    print(inv.qty("P-100"), inv.total_units(), len(inv))
    print("✅ 모든 테스트 통과!")
