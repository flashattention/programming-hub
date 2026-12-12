---
title: "데이터 모델: 던더 메서드로 파이썬답게 만들기"
summary: "`__repr__`·`__eq__`·`__hash__`·`__len__`·`__getitem__`·`__iter__`·`__call__`과 연산자 오버로딩을 통해 내 객체가 파이썬의 기본 타입처럼 동작하게 만드는 법을 배웁니다. 동등성과 해시의 계약, NotImplemented, 컨테이너 프로토콜, dataclass와의 관계, 흔한 함정을 주문·금액 예제로 익힙니다."
duration: 55
level: 중급
tags: [python, dunder, data-model, operator-overloading, hash, iterable, protocol]
requiresKey: false
objectives:
  - __repr__과 __str__의 역할 차이를 이해하고 유용한 표현을 구현할 수 있다
  - __eq__와 __hash__의 계약을 지켜 딕셔너리·집합에서 안전하게 쓸 수 있다
  - __len__·__getitem__·__iter__·__contains__로 컨테이너 프로토콜을 구현할 수 있다
  - 연산자 오버로딩에서 NotImplemented를 올바르게 사용할 수 있다
  - 던더 메서드 남용을 피하고 dataclass·표준 타입을 우선할 판단을 할 수 있다
---

## 왜 필요한가요?

파이썬의 `list`, `dict`, `str`, `int`는 `len()`, `for`, `==`, `+`, `[]` 같은 문법과 자연스럽게 어울립니다. 이들이 특별한 문법 설탕을 가진 것이 아니라, **데이터 모델(data model)** 이라는 약속을 구현했기 때문입니다. `len(x)`는 내부적으로 `x.__len__()`을 호출하고, `a == b`는 `a.__eq__(b)`를 호출합니다.

우리가 만든 `Order`, `Money`, `Playlist` 같은 객체도 같은 약속을 구현하면 기본 타입처럼 동작합니다. `for order in orders`, `order["items"]`, `money1 + money2`, `if order in collection`이 자연스러워집니다. 반대로 아무 생각 없이 `__eq__`만 정의하면 해시가 깨져 딕셔너리에서 객체를 잃어버리는 사고가 납니다.

이 강의는 던더 메서드(dunder method, double underscore)를 **필요한 만큼만, 계약을 지켜** 구현하는 방법을 다룹니다.

## 핵심 개념 1: 던더 메서드와 프로토콜

던더 메서드는 이름 앞뒤에 밑줄 두 개가 붙은 메서드입니다. 파이썬 인터프리터가 특정 문법·내장 함수를 만나면 이 메서드를 찾아 호출합니다.

| 문법/함수 | 호출되는 메서드 |
|---|---|
| `repr(x)` | `x.__repr__()` |
| `str(x)` | `x.__str__()` (없으면 `__repr__`) |
| `x == y` | `x.__eq__(y)` |
| `hash(x)` | `x.__hash__()` |
| `len(x)` | `x.__len__()` |
| `x[k]` | `x.__getitem__(k)` |
| `x[k] = v` | `x.__setitem__(k, v)` |
| `for v in x` | `x.__iter__()` |
| `k in x` | `x.__contains__(k)` |
| `x()` | `x.__call__()` |
| `x + y` | `x.__add__(y)` |
| `x < y` | `x.__lt__(y)` |
| `with x:` | `x.__enter__()` / `x.__exit__()` |

이 메서드들을 직접 `x.__len__()`처럼 호출하기보다 내장 함수·문법을 통해 쓰는 것이 관례입니다. 인터프리터가 타입별 최적화와 폴백을 처리해 주기 때문입니다.

```mermaid
flowchart LR
    A["사용자 코드<br/>len(order), for item in order"] --> B["인터프리터"]
    B --> C["order.__len__()"]
    B --> D["order.__iter__()"]
    C --> E["내 객체의 동작"]
    D --> E
```

던더 메서드는 **프로토콜**을 구성합니다. `__iter__`가 있으면 iterable, `__len__`과 `__getitem__`이 있으면 sized/indexable, `__enter__`/`__exit__`이 있으면 컨텍스트 관리자입니다. 상속 없이도 프로토콜만 맞추면 동작하는 것이 파이썬의 덕 타이핑입니다.

## 핵심 개념 2: 표현 — __repr__과 __str__

```python
class Order:
    def __init__(self, order_id: str, status: str):
        self.order_id = order_id
        self.status = status

    def __repr__(self) -> str:
        return f"Order(order_id={self.order_id!r}, status={self.status!r})"

    def __str__(self) -> str:
        return f"주문 {self.order_id} ({self.status})"
```

- `__repr__`은 **개발자용** 표현입니다. 디버거, 로그, 리스트 안의 원소를 출력할 때 보입니다. 가능하면 `eval()`로 재생성 가능한 형태가 이상적입니다.
- `__str__`은 **사용자용** 표현입니다. `print()`와 `f"{obj}"`에 쓰입니다. 없으면 `__repr__`이 대신 쓰입니다.
- `!r`은 `repr()`을 적용해 문자열을 따옴표로 감쌉니다. `None`과 `"None"`을 구분할 수 있습니다.
- 비밀번호·토큰·주민번호는 `__repr__`에 넣지 않습니다. 로그로 유출됩니다.

`__format__`을 구현하면 `f"{obj:>10}"` 같은 서식을 지원할 수 있습니다. 대부분은 `__str__`/`__repr__`로 충분합니다.

> [!TIP]
> `__repr__`은 "이 객체를 어떻게 재현할까"를 보여주는 계약입니다. `Order(order_id='HB-8001', status='PAID')`처럼 필드 이름을 포함하면 디버깅이 훨씬 빨라집니다.

## 핵심 개념 3: 동등성 — __eq__

기본 `==`는 객체 아이덴티티(메모리 주소)를 비교합니다. 값이 같은 두 주문은 `==`가 False입니다.

```python
class Order:
    def __init__(self, order_id: str):
        self.order_id = order_id

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Order):
            return NotImplemented
        return self.order_id == other.order_id
```

- `NotImplemented`를 반환하면 파이썬이 상대 객체의 `__eq__`를 시도하고, 둘 다 실패하면 False가 됩니다. `False`를 반환하면 "다르다"고 단정해 상대의 구현 기회를 빼앗습니다.
- `isinstance` 검사로 다른 타입과의 비교를 안전하게 처리합니다.
- `__ne__`는 기본적으로 `__eq__`의 부정으로 동작하므로 보통 구현하지 않아도 됩니다.

### __hash__와의 계약

`__eq__`를 정의하면 파이썬은 `__hash__`를 `None`으로 만듭니다. 즉 **unhashable**이 되어 딕셔너리 키·집합 원소로 쓸 수 없습니다.

```python
class Order:
    def __init__(self, order_id: str):
        self.order_id = order_id

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Order):
            return NotImplemented
        return self.order_id == other.order_id

    def __hash__(self) -> int:
        return hash(self.order_id)
```

계약은 다음과 같습니다.

1. `a == b`이면 `hash(a) == hash(b)`여야 합니다.
2. `hash(a) == hash(b)`이어도 `a == b`일 필요는 없습니다(해시 충돌).
3. 객체가 살아 있는 동안 해시 값은 변하지 않아야 합니다.

따라서 해시에 쓰는 필드는 **불변**이어야 합니다. `order_id`는 바뀌지 않지만 `status`는 바뀔 수 있으므로 `status`를 해시에 넣으면 안 됩니다.

> [!WARNING]
> 가변 객체를 딕셔너리 키로 쓰고 나중에 해시에 포함된 필드를 바꾸면, 그 키를 다시 찾을 수 없습니다. `dict` 내부 버킷이 처음 해시 위치에 그대로 남아 있기 때문입니다.

## 핵심 개념 4: 컨테이너 프로토콜

`__len__`·`__getitem__`·`__iter__`·`__contains__`를 구현하면 내 객체가 시퀀스처럼 동작합니다.

```python
class Playlist:
    def __init__(self, songs: list[str]):
        self._songs = list(songs)

    def __len__(self) -> int:
        return len(self._songs)

    def __getitem__(self, index):
        return self._songs[index]

    def __iter__(self):
        return iter(self._songs)

    def __contains__(self, song: object) -> bool:
        return song in self._songs
```

- `__len__`은 음수가 아닌 정수를 반환해야 합니다. `bool(obj)`는 `__len__`이 0이면 False가 됩니다.
- `__getitem__`은 정수 인덱스와 슬라이스를 모두 처리할 수 있습니다. 슬라이스는 `slice` 객체로 들어옵니다.
- `__iter__`는 iterator를 반환합니다. `iter(self._songs)`처럼 내부 컬렉션에 위임하면 간단합니다.
- `__contains__`가 없으면 `__iter__`로 순회하며 비교합니다. `in`을 자주 쓰면 직접 구현하는 편이 빠릅니다.
- `__setitem__`·`__delitem__`을 구현하면 가변 시퀀스가 됩니다.

`__getitem__`만 있고 `__iter__`가 없어도 파이썬은 0, 1, 2... 인덱스를 넣어 순회합니다(legacy iteration protocol). 하지만 명시적 `__iter__`가 더 명확하고 빠릅니다.

### 범위 검사와 오류

```python
def __getitem__(self, index):
    if isinstance(index, slice):
        return Playlist(self._songs[index])
    if not isinstance(index, int):
        raise TypeError("인덱스는 정수 또는 슬라이스여야 합니다")
    return self._songs[index]
```

인덱스가 범위를 벗어나면 내부 리스트가 `IndexError`를 냅니다. 이를 그대로 전파하는 것이 파이썬답습니다.

## 핵심 개념 5: 연산자 오버로딩

```python
class Money:
    def __init__(self, amount: int, currency: str = "KRW"):
        self.amount = amount
        self.currency = currency

    def __add__(self, other):
        if not isinstance(other, Money):
            return NotImplemented
        if self.currency != other.currency:
            raise ValueError("통화가 다릅니다")
        return Money(self.amount + other.amount, self.currency)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return NotImplemented
        return (self.amount, self.currency) == (other.amount, other.currency)

    def __hash__(self) -> int:
        return hash((self.amount, self.currency))

    def __repr__(self) -> str:
        return f"Money({self.amount}, {self.currency!r})"
```

- `__add__`는 새 객체를 반환합니다. 불변 값 객체라면 원본을 바꾸지 않습니다.
- 타입이 다르면 `NotImplemented`를 반환합니다. `TypeError`를 직접 내면 `money + 3` 같은 표현에서 파이썬의 폴백을 막습니다.
- `__radd__`는 `3 + money`처럼 왼쪽 피연산자가 처리하지 못할 때 호출됩니다.
- `__iadd__`는 `+=`를 구현합니다. 없으면 `__add__` 후 재바인딩됩니다.
- 비교 연산자는 `functools.total_ordering`으로 `__eq__`와 `__lt__`만 구현해 나머지를 채울 수 있습니다.

```python
from functools import total_ordering

@total_ordering
class Version:
    def __init__(self, parts: tuple[int, ...]):
        self.parts = parts

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Version):
            return NotImplemented
        return self.parts == other.parts

    def __lt__(self, other):
        if not isinstance(other, Version):
            return NotImplemented
        return self.parts < other.parts
```

## 핵심 개념 6: 호출 가능 객체와 컨텍스트 관리자

`__call__`을 구현하면 인스턴스를 함수처럼 호출할 수 있습니다. 상태를 가진 함수·전략 객체·캐시 래퍼에 유용합니다.

```python
class Multiplier:
    def __init__(self, factor: int):
        self.factor = factor

    def __call__(self, value: int) -> int:
        return value * self.factor

double = Multiplier(2)
print(double(21))  # 42
```

`__enter__`/`__exit__`은 `with` 문을 지원합니다. 파일·락·트랜잭션·타이머처럼 정리이 필요한 자원에 씁니다.

```python
class Timer:
    def __enter__(self):
        import time
        self.start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb):
        import time
        self.elapsed = time.perf_counter() - self.start
        return False  # 예외를 삼키지 않음

with Timer() as t:
    sum(range(1000))
print(t.elapsed)
```

`__exit__`이 True를 반환하면 예외를 삼킵니다. 명시적인 경우가 아니면 False를 반환해 예외를 전파합니다.

## 핵심 개념 7: dataclass와의 관계

값 객체를 직접 던더 메서드로 구현하면 반복이 많습니다. `@dataclass`는 `__init__`·`__repr__`·`__eq__`를 만들어 줍니다.

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Point:
    x: int
    y: int

p = Point(1, 2)
print(p)          # Point(x=1, y=2)
print(p == Point(1, 2))  # True
```

- `frozen=True`는 불변 필드와 `__hash__`를 제공합니다.
- `order=True`는 비교 메서드를 추가합니다.
- `slots=True`는 메모리를 줄입니다.
- `field(default_factory=list)`로 가변 기본값을 안전하게 만듭니다.

던더 메서드를 직접 구현할 때는 dataclass로 표현할 수 없는 동작(컨테이너·연산자·컨텍스트 관리자)에 집중합니다.

## 실무에서는

**표현부터 구현합니다.** `__repr__`은 거의 모든 도메인 객체에 유용합니다. 로그·디버거·테스트 실패 메시지의 품질을 결정합니다.

**동등성은 도메인 키로 정의합니다.** 주문은 `order_id`, 금액은 `(amount, currency)`, 좌표는 `(x, y)`처럼 식별에 쓰는 필드를 명확히 합니다. 모든 필드를 기계적으로 넣으면 상태 변경에 취약해집니다.

**해시 계약을 테스트합니다.** 같은 값의 두 객체가 같은 해시를 내고, 딕셔너리에서 같은 키로 조회되는지 확인합니다.

**연산자는 물리적 의미가 있을 때만.** `Money + Money`는 자연스럽지만 `Order + Order`는 의미가 없습니다. 남용하면 코드가 읽기 어려워집니다.

**컨테이너는 내부 컬렉션에 위임합니다.** `__iter__`는 `iter(self._items)`, `__len__`은 `len(self._items)`처럼 위임하면 버그가 줄어듭니다.

**흔한 실수**를 정리합니다.

- `__eq__`만 정의하고 `__hash__`를 잊어 unhashable로 만듭니다.
- `__eq__`에서 타입이 다를 때 `False`를 반환해 폴백을 막습니다.
- 가변 필드를 해시에 넣습니다.
- `__repr__`에 비밀번호·토큰을 넣습니다.
- `__len__`에서 음수를 반환합니다.
- `__getitem__`에서 슬라이스를 처리하지 않습니다.
- 모든 연산자를 오버로딩해 가독성을 해칩니다.

**성능을 확인합니다.** 던더 메서드는 호출 오버헤드가 있습니다. 뜨거운 루프에서 객체를 수백만 번 비교한다면 dataclass·튜플·원시 값이 더 빠를 수 있습니다. 프로파일링 후 결정합니다.

**직렬화와 표현을 분리합니다.** `__repr__`은 디버깅용이고, JSON 직렬화는 별도 `to_dict()`·`asdict()`로 처리합니다. `__repr__`을 직렬화에 쓰면 표현 변경이 API를 깨뜨립니다.

## 정리

- 던더 메서드는 `len()`, `==`, `for`, `+`, `with` 같은 문법을 내 객체에 연결하는 프로토콜입니다.
- `__repr__`은 개발자용, `__str__`은 사용자용 표현입니다.
- `__eq__`를 정의하면 `__hash__` 계약을 함께 지켜야 하며, 해시 필드는 불변이어야 합니다.
- `__len__`·`__getitem__`·`__iter__`·`__contains__`로 컨테이너처럼 동작하게 만들 수 있습니다.
- 연산자 오버로딩에서는 타입이 다를 때 `NotImplemented`를 반환하고, 의미 없는 연산은 만들지 않습니다.
- 값 객체는 dataclass를 우선하고, 던더 메서드는 dataclass로 표현할 수 없는 동작에 집중합니다.

## 다음 강의 예고

다음 강의 [상속·MRO·ABC·Protocol](/courses/python/04-oop-data-model/03-inheritance-protocols)에서는 `super()`와 다중 상속의 메서드 탐색 순서, 추상 기반 클래스, 구조적 서브타이핑과 `Protocol`로 결합도를 낮추는 법을 다룹니다.

## 더 읽을거리

- [Python — Data model](https://docs.python.org/3/reference/datamodel.html)
- [Python — Special method names](https://docs.python.org/3/reference/datamodel.html#special-method-names)
- [Python — dataclasses](https://docs.python.org/3/library/dataclasses.html)
