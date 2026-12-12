"""예제 1: dataclass 기본·frozen·slots·__post_init__"""

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class Money:
    amount: int
    currency: str = "KRW"

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise ValueError("금액은 음수일 수 없습니다")

    def __add__(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError("통화가 다릅니다")
        return Money(self.amount + other.amount, self.currency)


@dataclass
class Order:
    order_id: str
    items: list[str] = field(default_factory=list)
    tags: set[str] = field(default_factory=set)
    note: str = field(default="", repr=False, compare=False)

    def __post_init__(self) -> None:
        if not self.order_id.startswith("HB-"):
            raise ValueError("주문 ID는 HB- 로 시작해야 합니다")

    @property
    def item_count(self) -> int:
        return len(self.items)


print(Money(1000) + Money(500))
print(hash(Money(1000)) == hash(Money(1000)))

a = Order("HB-8001", ["P-100"])
b = Order("HB-8001", ["P-100"])
print(a == b, a)
a.items.append("P-200")
print("b는 독립:", b.items)

for bad in (lambda: Money(-1), lambda: Order("XX-1")):
    try:
        bad()
    except ValueError as e:
        print("거부:", e)
