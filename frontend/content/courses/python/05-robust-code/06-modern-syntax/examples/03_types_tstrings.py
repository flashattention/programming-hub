"""예제 3: type 문, t-string, replace, 괄호 없는 except"""

from dataclasses import dataclass, replace
from string.templatelib import Template

type Cents = int
type Pair[T] = tuple[T, T]


def amount_label(cents: Cents) -> str:
    return f"{cents / 100:,.0f}원"


@dataclass(frozen=True)
class Point:
    x: int
    y: int


def greet(name: str) -> Template:
    return t"안녕하세요, {name}님"


print(amount_label(42500))
pair: Pair[int] = (1, 2)
print(pair)

p = Point(1, 2)
print(replace(p, x=10))

template = greet("한빛")
print(type(template).__name__)
print(template.strings)
print(template.values)
print(template.interpolations[0].expression)

try:
    int("x")
except ValueError, TypeError:
    print("여러 예외를 괄호 없이 처리")
