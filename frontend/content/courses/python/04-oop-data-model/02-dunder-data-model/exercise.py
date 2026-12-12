"""과제: Money 값 객체와 Cart 컨테이너를 데이터 모델에 맞게 구현하세요.

Money
- __repr__: Money(1000, 'KRW')
- __eq__: amount와 currency가 같으면 True, 다른 타입이면 NotImplemented
- __hash__: (amount, currency) 기반
- __add__: 같은 통화끼리 더한 새 Money, 통화가 다르면 ValueError, 다른 타입이면 NotImplemented

Cart
- add(money): 항목 추가
- total(): 모든 금액의 합을 Money로 반환 (비어 있으면 Money(0))
- __len__, __iter__, __getitem__, __contains__

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations


class Money:
    def __init__(self, amount: int, currency: str = "KRW"):
        self.amount = amount
        self.currency = currency

    def __repr__(self) -> str:
        raise NotImplementedError("__repr__을 구현하세요")

    def __eq__(self, other: object) -> bool:
        raise NotImplementedError("__eq__를 구현하세요")

    def __hash__(self) -> int:
        raise NotImplementedError("__hash__를 구현하세요")

    def __add__(self, other: object):
        raise NotImplementedError("__add__를 구현하세요")


class Cart:
    def __init__(self) -> None:
        self._items: list[Money] = []

    def add(self, money: Money) -> None:
        # TODO
        pass

    def total(self) -> Money:
        # TODO
        raise NotImplementedError("total을 구현하세요")

    def __len__(self) -> int:
        # TODO
        return 0

    def __iter__(self):
        # TODO
        return iter([])

    def __getitem__(self, index):
        # TODO
        raise NotImplementedError("__getitem__을 구현하세요")

    def __contains__(self, item: object) -> bool:
        # TODO
        return False


if __name__ == "__main__":
    try:
        a = Money(1000)
        b = Money(1000)
        usd = Money(1000, "USD")

        assert repr(a) == "Money(1000, 'KRW')", repr(a)
        assert a == b, "같은 금액·통화는 같아야 합니다"
        assert not (a == usd), "통화가 다르면 다릅니다"
        assert (a == 1000) is False, "다른 타입 비교는 False로 귀결되어야 합니다"
        assert hash(a) == hash(b), "같은 값은 같은 해시여야 합니다"

        total = a + Money(500)
        assert total == Money(1500), total
        assert a == Money(1000), "덧셈은 원본을 바꾸지 않아야 합니다"

        try:
            a + usd
        except ValueError:
            pass
        else:
            raise AssertionError("통화가 다르면 ValueError여야 합니다")

        try:
            a + 3
        except TypeError:
            pass
        else:
            raise AssertionError("지원하지 않는 타입과의 덧셈은 TypeError여야 합니다")

        prices = {a: "커피"}
        assert prices[Money(1000)] == "커피", "dict 키로 조회되어야 합니다"

        cart = Cart()
        assert len(cart) == 0
        assert cart.total() == Money(0)
        cart.add(Money(1000))
        cart.add(Money(2500))
        assert len(cart) == 2, len(cart)
        assert cart.total() == Money(3500), cart.total()
        assert Money(1000) in cart
        assert Money(999) not in cart
        assert cart[1] == Money(2500), cart[1]
        assert list(cart) == [Money(1000), Money(2500)], list(cart)

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
