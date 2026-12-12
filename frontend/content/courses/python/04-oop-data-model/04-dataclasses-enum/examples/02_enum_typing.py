"""예제 2: Enum·StrEnum·NamedTuple·TypedDict"""

from enum import Enum, IntEnum, StrEnum
from typing import NamedTuple, TypedDict


class Status(Enum):
    PENDING = "pending"
    PAID = "paid"
    SHIPPED = "shipped"


class Priority(IntEnum):
    LOW = 1
    NORMAL = 5
    HIGH = 9


class Channel(StrEnum):
    EMAIL = "email"
    SLACK = "slack"


class Point(NamedTuple):
    x: int
    y: int


class OrderDict(TypedDict):
    id: str
    amount: int


print(Status.PAID.value, Status("paid"), Status.PAID.name)
print("Enum == str:", Status.PAID == "paid")
print("StrEnum == str:", Channel.EMAIL == "email")
print("IntEnum 정렬:", Priority.LOW < Priority.HIGH)

try:
    Status("unknown")
except ValueError as e:
    print("잘못된 값:", e)

p = Point(1, 2)
print(p, p.x, p[0], p._replace(x=10))

order: OrderDict = {"id": "HB-8001", "amount": 1000}
print(order["id"], order)
