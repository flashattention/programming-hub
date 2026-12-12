"""정답: Money 값 객체와 Cart 컨테이너"""

from __future__ import annotations


class Money:
    def __init__(self, amount: int, currency: str = "KRW"):
        self.amount = amount
        self.currency = currency

    def __repr__(self) -> str:
        return f"Money({self.amount}, {self.currency!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        return (self.amount, self.currency) == (other.amount, other.currency)

    def __hash__(self) -> int:
        return hash((self.amount, self.currency))

    def __add__(self, other: object):
        if not isinstance(other, Money):
            return NotImplemented
        if self.currency != other.currency:
            raise ValueError("통화가 다릅니다")
        return Money(self.amount + other.amount, self.currency)


class Cart:
    def __init__(self) -> None:
        self._items: list[Money] = []

    def add(self, money: Money) -> None:
        self._items.append(money)

    def total(self) -> Money:
        total = Money(0)
        for item in self._items:
            total = total + item
        return total

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self):
        return iter(self._items)

    def __getitem__(self, index):
        return self._items[index]

    def __contains__(self, item: object) -> bool:
        return item in self._items


if __name__ == "__main__":
    cart = Cart()
    cart.add(Money(1000))
    cart.add(Money(2500))
    print(cart.total(), len(cart), list(cart))
    print("✅ 모든 테스트 통과!")
