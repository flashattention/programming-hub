"""과제: BoundedInt 디스크립터와 Product 속성을 완성하세요.

1) BoundedInt(min_value, max_value)
   - __set_name__: 필드 이름 저장
   - __get__: 클래스 접근(obj is None)이면 self, 인스턴스면 저장된 값
   - __set__: int가 아니거나 범위를 벗어나면 ValueError
   - 값은 obj.__dict__[name]에 저장

2) Product
   - price = BoundedInt(1, 1_000_000)
   - stock = BoundedInt(0, 1000)
   - discounted_price(rate): rate가 0~1이 아니면 ValueError,
     int(price * (1 - rate)) 반환 (property 아님, 메서드)

3) Config
   - __init__(data: dict), 내부 _data에 저장
   - __getattr__: _data에 있으면 값, 없으면 AttributeError

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations


class BoundedInt:
    def __init__(self, min_value: int, max_value: int):
        self.min_value = min_value
        self.max_value = max_value

    def __set_name__(self, owner, name: str) -> None:
        # TODO
        pass

    def __get__(self, obj, objtype=None):
        # TODO
        raise NotImplementedError("__get__을 구현하세요")

    def __set__(self, obj, value: int) -> None:
        # TODO
        raise NotImplementedError("__set__을 구현하세요")


class Product:
    price = BoundedInt(1, 1_000_000)
    stock = BoundedInt(0, 1000)

    def __init__(self, price: int, stock: int):
        self.price = price
        self.stock = stock

    def discounted_price(self, rate: float) -> int:
        # TODO
        return 0


class Config:
    def __init__(self, data: dict):
        object.__setattr__(self, "_data", data)

    def __getattr__(self, name: str):
        # TODO
        raise AttributeError(name)


if __name__ == "__main__":
    try:
        p = Product(10000, 5)
        assert p.price == 10000
        assert p.stock == 5
        assert p.discounted_price(0.1) == 9000, p.discounted_price(0.1)

        assert isinstance(Product.price, BoundedInt), "클래스 접근은 디스크립터여야 합니다"

        invalid = [
            lambda: Product(0, 1),
            lambda: Product(10001, 1),
            lambda: setattr(p, "stock", -1),
            lambda: setattr(p, "stock", 1001),
            lambda: setattr(p, "price", "1000"),
        ]
        for fn in invalid:
            try:
                fn()
            except ValueError:
                pass
            else:
                raise AssertionError("범위·타입 위반은 ValueError여야 합니다")

        for rate in (-0.1, 1.1):
            try:
                p.discounted_price(rate)
            except ValueError:
                pass
            else:
                raise AssertionError("rate 범위 위반은 ValueError여야 합니다")

        q = Product(500, 1)
        assert q.price == 500 and p.price == 10000, "인스턴스별로 독립이어야 합니다"

        cfg = Config({"host": "localhost"})
        assert cfg.host == "localhost"
        try:
            cfg.missing
        except AttributeError:
            pass
        else:
            raise AssertionError("없는 키는 AttributeError여야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
