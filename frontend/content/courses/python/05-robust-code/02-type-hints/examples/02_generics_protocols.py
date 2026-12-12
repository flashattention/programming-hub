"""예제 2: PEP 695 제네릭, Protocol, TypedDict, Literal"""

from collections.abc import Sequence
from typing import Literal, NotRequired, Protocol, TypedDict


class Box[T]:
    def __init__(self, value: T):
        self.value = value

    def get(self) -> T:
        return self.value


def first[T](items: Sequence[T]) -> T:
    if not items:
        raise ValueError("빈 시퀀스")
    return items[0]


type Pair[T] = tuple[T, T]


class Notifier(Protocol):
    def send(self, message: str) -> None: ...


class EmailNotifier:
    def send(self, message: str) -> None:
        print("email:", message)


class Order(TypedDict):
    id: str
    amount: int
    note: NotRequired[str]


Status = Literal["pending", "paid", "cancelled"]


def alert(notifier: Notifier, message: str) -> None:
    notifier.send(message)


def transition(current: Status, nxt: Status) -> bool:
    return (current, nxt) in {("pending", "paid"), ("paid", "cancelled")}


box = Box(42)
print(box.get(), type(box).__name__)
print(first(["a", "b"]), first([1, 2]))
pair: Pair[int] = (1, 2)
print(pair)

alert(EmailNotifier(), "주문 접수")
order: Order = {"id": "HB-1", "amount": 1000}
print(order)
print(transition("pending", "paid"), transition("paid", "pending"))
