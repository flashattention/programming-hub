---
title: "프로퍼티와 디스크립터: 속성 접근을 설계하기"
summary: "`property`의 동작 원리와 getter·setter·deleter, `__getattr__`·`__getattribute__`·`__setattr__`의 차이, 디스크립터 프로토콜(`__get__`·`__set__`·`__set_name__`)과 데이터/비데이터 디스크립터, 함수·classmethod·staticmethod가 디스크립터인 이유, `cached_property`와 `__slots__`까지 속성 접근 제어를 깊이 다룹니다."
duration: 60
level: 고급
tags: [python, property, descriptor, getattr, setattr, slots, cached-property]
requiresKey: false
objectives:
  - property로 검증·계산 속성을 구현하고 동작 원리를 설명할 수 있다
  - __getattr__과 __getattribute__의 호출 시점 차이를 구분할 수 있다
  - 디스크립터 프로토콜을 구현해 재사용 가능한 속성 검증을 만들 수 있다
  - 데이터·비데이터 디스크립터와 조회 우선순위를 설명할 수 있다
  - cached_property와 __slots__의 용도와 제약을 설명할 수 있다
---

## 왜 필요한가요?

`order.total_cents`를 필드로 저장하면 주문 항목이 바뀔 때마다 다시 계산해 갱신해야 합니다. 갱신을 잊으면 합계가 틀어집니다. 반대로 메서드 `order.total_cents()`로 만들면 "값"처럼 읽히지 않고, 호출 여부를 기억해야 합니다.

`property`는 **속성처럼 읽히지만 실제로는 코드가 실행되는** 인터페이스를 제공합니다. 계산·검증·지연 로딩·캐싱을 필드 접근 문법 뒤에 숨길 수 있습니다. 더 나아가 **디스크립터(descriptor)** 는 이런 속성 동작을 재사용 가능한 객체로 분리합니다. `property`, 함수, `classmethod`, `staticmethod`, `cached_property`가 모두 디스크립터 프로토콜 위에서 동작합니다.

이 강의는 "property를 쓰는 법"을 넘어, 파이썬이 `obj.attr`을 처리하는 순서를 이해하고 **속성 접근 자체를 설계**하는 방법을 다룹니다.

## 핵심 개념 1: property

```python
class Order:
    def __init__(self):
        self._items: list[tuple[int, int]] = []

    def add_item(self, qty: int, price_cents: int) -> None:
        self._items.append((qty, price_cents))

    @property
    def total_cents(self) -> int:
        return sum(qty * price for qty, price in self._items)

    @property
    def item_count(self) -> int:
        return len(self._items)
```

- `@property`가 붙은 메서드는 속성처럼 읽힙니다. `order.total_cents`에 괄호를 붙이지 않습니다.
- 읽기 전용 속성입니다. 대입하려 하면 `AttributeError`가 납니다.
- 계산 비용이 크면 매 접근마다 재계산된다는 점을 기억합니다.

### setter와 deleter

```python
class Inventory:
    def __init__(self):
        self._qty = 0

    @property
    def qty(self) -> int:
        return self._qty

    @qty.setter
    def qty(self, value: int) -> None:
        if not isinstance(value, int) or value < 0:
            raise ValueError("수량은 0 이상의 정수여야 합니다")
        self._qty = value

    @qty.deleter
    def qty(self) -> None:
        self._qty = 0
```

- setter에서 검증·정규화를 수행합니다.
- deleter는 `del obj.qty`에 대응합니다.
- property 이름과 내부 저장 이름(`_qty`)을 구분해 무한 재귀를 피합니다.

> [!WARNING]
> setter 안에서 `self.qty = value`라고 쓰면 다시 setter가 호출되어 무한 재귀가 됩니다. 반드시 내부 필드(`self._qty`)에 대입합니다.

### 계산 속성 vs 저장 속성

| 기준 | property | 일반 필드 |
|---|---|---|
| 계산 | 매 접근 | 저장 시 1회 |
| 검증 | 가능 | 생성자·메서드 |
| 직렬화 | 자동 포함 안 됨 | 포함 |
| 디버깅 | 스택 필요 | 값 확인 쉬움 |
| 적합 | 파생 값·검증 | 단순 상태 |

## 핵심 개념 2: __getattr__과 __getattribute__

속성 접근은 두 단계로 나뉩니다.

- `__getattribute__`: **모든** 속성 접근에서 먼저 호출됩니다. 기본 구현이 인스턴스·클래스·디스크립터를 찾습니다.
- `__getattr__`: 기본 조회가 **실패했을 때만** 호출됩니다. 동적 속성·폴백에 씁니다.

```python
class Config:
    def __init__(self, data: dict):
        self._data = data

    def __getattr__(self, name: str):
        try:
            return self._data[name]
        except KeyError:
            raise AttributeError(name) from None
```

- `__getattr__`은 무한 재귀에 주의합니다. 내부에서 `self._data`를 찾다가 실패하면 다시 `__getattr__`이 호출될 수 있습니다.
- `__getattribute__`를 오버라이드하면 모든 접근이 느려지고 디버깅이 어려워집니다. 특별한 이유가 없으면 쓰지 않습니다.
- `__setattr__`은 모든 속성 대입을 가로챕니다. 검증·로깅·불변 객체 구현에 쓸 수 있지만, 역시 남용하면 예측이 어려워집니다.

```python
class Frozen:
    def __setattr__(self, name, value):
        raise AttributeError("불변 객체입니다")
```

`object.__setattr__`를 직접 호출하면 우회할 수 있습니다. `frozen dataclass`도 내부적으로 이 방식을 씁니다.

## 핵심 개념 3: 디스크립터 프로토콜

디스크립터는 `__get__`·`__set__`·`__delete__` 중 하나 이상을 구현한 객체입니다. 클래스 속성으로 두면 인스턴스 속성 접근을 가로챕니다.

```python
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

    def __init__(self, price: int):
        self.price = price
```

- `__set_name__`은 클래스 생성 시 필드 이름을 알려 줍니다.
- `__get__`은 인스턴스 접근(`obj.price`)과 클래스 접근(`Product.price`)을 모두 처리합니다. `obj is None`이면 클래스 접근입니다.
- `__set__`은 검증 후 실제 값을 어디에 저장할지 결정합니다.

### 데이터 vs 비데이터 디스크립터

- **데이터 디스크립터**: `__set__` 또는 `__delete__`가 있음. 인스턴스 `__dict__`보다 **우선**합니다.
- **비데이터 디스크립터**: `__get__`만 있음. 인스턴스 `__dict__`가 있으면 그 값이 우선합니다.

`property`는 setter가 없어도 `__set__`이 있어 데이터 디스크립터입니다. 함수는 `__get__`만 있는 비데이터 디스크립터입니다.

```mermaid
flowchart TB
    A["obj.attr 접근"] --> B["데이터 디스크립터?"]
    B -->|"예"| C["디스크립터 __get__"]
    B -->|"아니오"| D["인스턴스 __dict__"]
    D -->|"있음"| E["인스턴스 값"]
    D -->|"없음"| F["비데이터 디스크립터 __get__"]
    F --> G["클래스 속성"]
```

### 함수가 디스크립터인 이유

```python
class Greeter:
    def hello(self):
        return "hi"

g = Greeter()
print(g.hello)       # bound method
print(Greeter.hello) # function
```

함수는 `__get__`을 구현한 비데이터 디스크립터입니다. `g.hello`에 접근하면 `__get__`이 호출되어 `self`가 묶인 **바운드 메서드**가 만들어집니다. `classmethod`와 `staticmethod`도 각각 `__get__` 동작이 다른 디스크립터입니다.

## 핵심 개념 4: cached_property와 __slots__

### functools.cached_property

```python
from functools import cached_property

class Report:
    def __init__(self, rows: list[dict]):
        self.rows = rows

    @cached_property
    def summary(self) -> dict:
        print("계산 중...")
        return {"count": len(self.rows)}
```

- 첫 접근에서 계산하고, 결과를 인스턴스 `__dict__`에 저장합니다.
- 이후 접근은 저장된 값을 씁니다.
- 인스턴스가 가변이면 캐시 무효화를 직접 관리해야 합니다.
- `__slots__`와 함께 쓰려면 `__dict__`가 필요하므로 주의합니다.

### __slots__

```python
class Point:
    __slots__ = ("x", "y")

    def __init__(self, x: int, y: int):
        self.x = x
        self.y = y
```

- 인스턴스마다 `__dict__`를 만들지 않아 메모리가 줄어듭니다.
- 정의되지 않은 속성은 추가할 수 없습니다.
- 상속 시 부모의 slots를 고려해야 합니다.
- `cached_property`·`__dict__` 기반 기능과 충돌할 수 있습니다.

속성 접근이 뜨거운 경로라면 slots·일반 필드가 property보다 빠릅니다. property는 가독성과 검증의 이점이 큰 대신 호출 비용이 있습니다.

## 핵심 개념 5: 속성 접근 설계 패턴

### 검증 디스크립터 재사용

```python
class Typed:
    def __init__(self, expected_type):
        self.expected_type = expected_type

    def __set_name__(self, owner, name):
        self.name = name

    def __get__(self, obj, objtype=None):
        if obj is None:
            return self
        return obj.__dict__.get(self.name)

    def __set__(self, obj, value):
        if not isinstance(value, self.expected_type):
            raise TypeError(f"{self.name}은 {self.expected_type.__name__}이어야 합니다")
        obj.__dict__[self.name] = value
```

같은 검증 로직을 여러 필드에 재사용할 수 있습니다. property를 필드마다 반복하는 것보다 응집도가 높습니다.

### 지연 로딩

```python
class Image:
    def __init__(self, path: str):
        self.path = path
        self._pixels = None

    @property
    def pixels(self):
        if self._pixels is None:
            self._pixels = load_pixels(self.path)
        return self._pixels
```

비용이 큰 자원을 처음 필요할 때 로드합니다. 스레드 안전성이 필요하면 락을 추가합니다.

### 읽기 전용 뷰

```python
class Account:
    def __init__(self):
        self._balance = 0

    @property
    def balance(self) -> int:
        return self._balance

    def deposit(self, amount: int) -> None:
        if amount <= 0:
            raise ValueError("입금액은 양수여야 합니다")
        self._balance += amount
```

외부에는 읽기만 허용하고, 변경은 의미 있는 메서드로 제한합니다. "setter를 다 만들지 말라"는 원칙의 예입니다.

### 도구 선택 기준

| 상황 | 추천 |
|---|---|
| 한 클래스의 계산 속성 | `property` |
| 한 클래스의 검증 속성 | `property` setter |
| 여러 클래스·필드에 같은 검증 | 디스크립터 |
| 없는 속성의 동적 폴백 | `__getattr__` |
| 모든 접근 로깅·차단 | `__getattribute__` (최후 수단) |
| 비용 큰 계산 캐싱 | `cached_property` |
| 메모리 절약 | `__slots__` |

디스크립터를 쓸 때는 **값을 어디에 저장할지**를 먼저 정합니다. `obj.__dict__[name]`에 저장하면 인스턴스별 값이 되고, 디스크립터 객체 자체에 저장하면 모든 인스턴스가 공유하게 되어 버그가 됩니다. 후자는 설정값·기본값처럼 정말 공유해야 하는 경우에만 씁니다.

`__set_name__`은 디스크립터가 클래스에 할당될 때 한 번 호출됩니다. 필드 이름을 자동으로 알 수 있어 `__init__`에서 이름을 넘길 필요가 없습니다. 이름을 저장하지 않으면 `__get__`/`__set__`에서 어떤 필드인지 알 수 없습니다.

### 상속과 디스크립터

디스크립터는 클래스 속성이므로 서브클래스에서 오버라이드할 수 있습니다. 부모의 검증을 강화하려면 새 디스크립터를 정의하거나 `super().__set__`을 호출합니다. `__set_name__`은 서브클래스에서 다시 호출되지 않으므로, 이름이 바뀌는 구조는 피합니다.

### 스레드 안전성

`cached_property`는 기본적으로 스레드 안전을 보장하지 않습니다. 여러 스레드가 동시에 첫 접근을 하면 계산이 중복될 수 있습니다. 결과가 같다면 중복 계산은 허용할 수 있지만, 자원을 여는 작업이라면 락을 둡니다. `property`의 지연 로딩도 마찬가지입니다.

## 실무에서는

**property는 가벼운 계산·검증에.** 접근마다 DB·네트워크 호출 같은 무거운 작업을 숨기지 않습니다. 필요하면 `cached_property`나 명시적 메서드로 드러냅니다.

**setter는 불변식이 있을 때만.** 모든 필드에 getter/setter를 붙이는 기계적 캡슐화는 파이썬답지 않습니다.

**디스크립터는 반복되는 검증에.** 여러 클래스·필드에 같은 규칙이 반복되면 디스크립터로 추출합니다. 한두 곳이면 property가 더 단순합니다.

**`__getattr__`은 폴백에만.** 동적 설정·프록시·레거시 호환에 쓰고, 일반 속성 조회 경로를 마법으로 채우지 않습니다.

**`__slots__`는 측정 후.** 메모리 프로파일에서 이득이 확인될 때 도입합니다. 직렬화·상속·캐시와의 충돌을 확인합니다.

**흔한 실수**를 정리합니다.

- setter에서 같은 이름의 속성에 대입해 무한 재귀.
- `__getattr__`에서 존재하지 않는 내부 속성을 참조해 재귀.
- property에서 무거운 I/O를 숨깁니다.
- `cached_property`가 있는데 원본을 바꿔 캐시가 낡습니다.
- `__slots__`와 `__dict__` 기반 기능을 함께 씁니다.
- 모든 속성에 setter를 만들어 캡슐화를 흉내 냅니다.

## 정리

- property는 속성 문법 뒤에 계산·검증·지연 로딩을 숨깁니다.
- `__getattribute__`는 모든 접근, `__getattr__`은 실패한 접근에만 호출됩니다.
- 디스크립터는 `__get__`·`__set__`·`__set_name__`으로 속성 접근을 재사용 가능하게 만듭니다.
- 데이터 디스크립터는 인스턴스 `__dict__`보다 우선하고, 함수는 비데이터 디스크립터입니다.
- `cached_property`는 계산 결과를 캐시하고, `__slots__`는 메모리를 줄입니다.
- 반복되는 검증은 디스크립터로, 단순한 검증은 property로, 무거운 작업은 명시적 메서드로 표현합니다.

## 다음 강의 예고

다음 강의 [메타프로그래밍](/courses/python/04-oop-data-model/06-metaprogramming)에서는 `__init_subclass__`, 클래스 데코레이터, 메타클래스로 클래스 생성 과정에 개입하는 법과, 그것을 **쓰지 말아야 할 기준**을 다룹니다.

## 더 읽을거리

- [Python — property](https://docs.python.org/3/library/functions.html#property)
- [Python — Descriptor HowTo](https://docs.python.org/3/howto/descriptor.html)
- [Python — functools.cached_property](https://docs.python.org/3/library/functools.html#functools.cached_property)
- [Python — __slots__](https://docs.python.org/3/reference/datamodel.html#slots)
