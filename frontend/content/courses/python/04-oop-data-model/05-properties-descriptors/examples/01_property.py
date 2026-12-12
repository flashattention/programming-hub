"""예제 1: property 검증·계산·읽기 전용"""


class Inventory:
    def __init__(self) -> None:
        self._qty: dict[str, int] = {}

    @property
    def total_units(self) -> int:
        return sum(self._qty.values())

    @property
    def skus(self) -> list[str]:
        return sorted(self._qty)

    def add(self, sku: str, qty: int) -> None:
        self._qty[sku] = self._qty.get(sku, 0) + qty

    def __repr__(self) -> str:
        return f"Inventory({self._qty!r})"


class Account:
    def __init__(self) -> None:
        self._balance = 0

    @property
    def balance(self) -> int:
        return self._balance

    @balance.setter
    def balance(self, value: int) -> None:
        if not isinstance(value, int) or value < 0:
            raise ValueError("잔액은 0 이상의 정수여야 합니다")
        self._balance = value

    @balance.deleter
    def balance(self) -> None:
        self._balance = 0


inv = Inventory()
inv.add("P-100", 3)
inv.add("P-200", 2)
print(inv.total_units, inv.skus)
try:
    inv.total_units = 10
except AttributeError as e:
    print("읽기 전용:", e)

acc = Account()
acc.balance = 5000
print("잔액:", acc.balance)
try:
    acc.balance = -1
except ValueError as e:
    print("거부:", e)
del acc.balance
print("삭제 후:", acc.balance)
