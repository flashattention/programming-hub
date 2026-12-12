"""예제 2: 디스크립터 — __set_name__, 데이터/비데이터 차이"""


class PositiveInt:
    def __set_name__(self, owner, name):
        self.name = name

    def __get__(self, obj, objtype=None):
        if obj is None:
            return self
        return obj.__dict__[self.name]

    def __set__(self, obj, value):
        if not isinstance(value, int) or value <= 0:
            raise ValueError(f"{self.name}은 양의 정수여야 합니다")
        obj.__dict__[self.name] = value


class Product:
    price = PositiveInt()
    stock = PositiveInt()

    def __init__(self, price: int, stock: int):
        self.price = price
        self.stock = stock


p = Product(1000, 5)
print(p.price, p.stock)
print("클래스 접근:", Product.price)

try:
    p.price = 0
except ValueError as e:
    print("거부:", e)


class NonData:
    def __get__(self, obj, objtype=None):
        return "descriptor"


class Data:
    def __get__(self, obj, objtype=None):
        return "descriptor-get"

    def __set__(self, obj, value):
        obj.__dict__["_data"] = value


class Demo:
    non_data = NonData()
    data = Data()


d = Demo()
d.__dict__["non_data"] = "instance"
d.data = "stored"
print("비데이터는 인스턴스 우선:", d.non_data)
print("데이터는 디스크립터 우선:", d.data, d.__dict__)
