"""예제 2: __eq__ / __hash__ 계약 확인"""


class Money:
    def __init__(self, amount: int, currency: str = "KRW"):
        self.amount = amount
        self.currency = currency

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        return (self.amount, self.currency) == (other.amount, other.currency)

    def __hash__(self) -> int:
        return hash((self.amount, self.currency))

    def __repr__(self) -> str:
        return f"Money({self.amount}, {self.currency!r})"


a = Money(10000)
b = Money(10000)
c = Money(10000, "USD")

print("a == b:", a == b)
print("a == c:", a == c)
print("a == 10000:", a == 10000)
print("hash equal:", hash(a) == hash(b))

prices = {a: "커피", Money(5000): "차"}
print("dict lookup:", prices[Money(10000)])
print("set:", {a, b, c})

try:
    hash([1, 2, 3])
except TypeError as e:
    print("list unhashable:", e)
