"""과제: 재고(Inventory) 클래스를 완성하세요.

- add(sku, qty): qty > 0 검증, 재고 증가
- remove(sku, qty): 부족하면 ValueError, 0이 되면 키 제거
- qty(sku): 현재 수량 (없으면 0)
- total_units(): 모든 상품 수량 합
- __len__(): 상품 종류 수

실행: python exercise.py
정답: solution.py
"""


class Inventory:
    def __init__(self) -> None:
        self._qty: dict[str, int] = {}

    def add(self, sku: str, qty: int) -> None:
        # TODO
        pass

    def remove(self, sku: str, qty: int) -> None:
        # TODO
        pass

    def qty(self, sku: str) -> int:
        # TODO
        return 0

    def total_units(self) -> int:
        # TODO
        return 0

    def __len__(self) -> int:
        # TODO
        return 0


if __name__ == "__main__":
    try:
        inv = Inventory()
        inv.add("P-100", 5)
        inv.add("P-100", 2)
        inv.add("P-200", 3)
        assert inv.qty("P-100") == 7, inv.qty("P-100")
        assert inv.qty("P-999") == 0
        assert inv.total_units() == 10, inv.total_units()
        assert len(inv) == 2, len(inv)

        inv.remove("P-100", 4)
        assert inv.qty("P-100") == 3
        assert inv.total_units() == 6

        for fn in (lambda: inv.add("P-100", 0), lambda: inv.remove("P-200", 4)):
            try:
                fn()
            except ValueError:
                pass
            else:
                raise AssertionError("잘못된 수량은 ValueError 여야 합니다")

        inv.remove("P-100", 3)
        assert "P-100" not in inv._qty, "0이 된 상품은 제거되어야 합니다"
        assert len(inv) == 1

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
