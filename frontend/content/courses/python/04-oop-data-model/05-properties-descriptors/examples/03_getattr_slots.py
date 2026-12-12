"""예제 3: __getattr__ 폴백, cached_property, __slots__"""

from functools import cached_property


class Config:
    def __init__(self, data: dict):
        object.__setattr__(self, "_data", data)

    def __getattr__(self, name: str):
        try:
            return self._data[name]
        except KeyError:
            raise AttributeError(name) from None


cfg = Config({"host": "localhost", "port": 8080})
print(cfg.host, cfg.port)
try:
    cfg.missing
except AttributeError as e:
    print("없는 속성:", e)


class Report:
    def __init__(self, rows: list[dict]):
        self.rows = rows

    @cached_property
    def summary(self) -> dict:
        print("summary 계산")
        return {"count": len(self.rows), "total": sum(r["amount"] for r in self.rows)}


r = Report([{"amount": 100}, {"amount": 250}])
print(r.summary)
print(r.summary)


class Point:
    __slots__ = ("x", "y")

    def __init__(self, x: int, y: int):
        self.x = x
        self.y = y

    def __repr__(self) -> str:
        return f"Point({self.x}, {self.y})"


pt = Point(1, 2)
print(pt, "has __dict__:", hasattr(pt, "__dict__"))
try:
    pt.z = 3
except AttributeError as e:
    print("slots 거부:", e)
