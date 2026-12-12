"""예제 3: overload, Annotated, ParamSpec 데코레이터"""

from collections.abc import Callable
from typing import Annotated, ParamSpec, TypeVar, overload

P = ParamSpec("P")
R = TypeVar("R")


@overload
def parse(value: str) -> int: ...
@overload
def parse(value: bytes) -> str: ...
def parse(value: str | bytes) -> int | str:
    if isinstance(value, str):
        return int(value)
    return value.decode()


PositiveInt = Annotated[int, "gt=0"]


def withdraw(amount: PositiveInt) -> str:
    if amount <= 0:
        raise ValueError("양수여야 합니다")
    return f"출금 {amount}"


def logged(fn: Callable[P, R]) -> Callable[P, R]:
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        print("call", fn.__name__)
        return fn(*args, **kwargs)
    return wrapper


@logged
def add(a: int, b: int) -> int:
    return a + b


print(parse("42"), parse(b"hi"))
print(withdraw(1000))
try:
    withdraw(0)
except ValueError as e:
    print("거부:", e)
print(add(2, 3))
print("annotations:", add.__annotations__)
