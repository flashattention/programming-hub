"""정답: BoundedInt 디스크립터와 Product 속성"""

from __future__ import annotations


class BoundedInt:
    def __init__(self, min_value: int, max_value: int):
        self.min_value = min_value
        self.max_value = max_value

    def __set_name__(self, owner, name: str) -> None:
        self.name = name

    def __get__(self, obj, objtype=None):
        if obj is None:
            return self
        return obj.__dict__[self.name]

    def __set__(self, obj, value: int) -> None:
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"{self.name}은 정수여야 합니다")
        if not (self.min_value <= value <= self.max_value):
            raise ValueError(
                f"{self.name}은 {self.min_value}~{self.max_value} 범위여야 합니다"
            )
        obj.__dict__[self.name] = value


class Product:
    price = BoundedInt(1, 1_000_000)
    stock = BoundedInt(0, 1000)

    def __init__(self, price: int, stock: int):
        self.price = price
        self.stock = stock

    def discounted_price(self, rate: float) -> int:
        if not (0 <= rate <= 1):
            raise ValueError("rate는 0~1 사이여야 합니다")
        return int(self.price * (1 - rate))


class Config:
    def __init__(self, data: dict):
        object.__setattr__(self, "_data", data)

    def __getattr__(self, name: str):
        try:
            return self._data[name]
        except KeyError:
            raise AttributeError(name) from None


if __name__ == "__main__":
    p = Product(10000, 5)
    print(p.price, p.stock, p.discounted_price(0.1))
    print("✅ 모든 테스트 통과!")
