---
title: "타입 힌트: 정적 검사로 계약을 고정하기"
summary: "`list[str]`·`dict[str, int]`·`X | None` 같은 기본 표기에서 출발해 제네릭(PEP 695 `class Box[T]`·`def first[T]`·`type` 문), `Protocol`, `TypedDict`, `Literal`, `overload`, `Annotated`까지 타입으로 계약을 표현하는 법을 배웁니다. mypy·pyright·ty를 도입하는 전략과 런타임 검증과의 경계도 다룹니다."
duration: 60
level: 중급
tags: [python, typing, generics, protocol, typeddict, literal, overload, mypy, pyright]
requiresKey: false
objectives:
  - 기본 타입 표기와 합집합·Optional·Callable을 사용할 수 있다
  - PEP 695 제네릭 문법으로 재사용 가능한 타입을 정의할 수 있다
  - Protocol·TypedDict·Literal로 구조와 선택지를 표현할 수 있다
  - overload로 입력 타입에 따른 반환 타입을 구분할 수 있다
  - mypy·pyright를 도입하고 런타임 검증과의 역할을 구분할 수 있다
---

## 왜 필요한가요?

파이썬은 동적 타입 언어입니다. `order["amount"]`에 문자열이 들어 있어도 실행 전까지 알 수 없습니다. 테스트가 일부를 잡지만, 함수 시그니처·딕셔너리 구조·선택지 값까지 모두 테스트로 고정하기는 어렵습니다.

타입 힌트는 **실행에는 영향을 주지 않지만**, 정적 검사기와 IDE에 계약을 알려 줍니다. 잘못된 인자·누락된 속성·잘못된 반환 타입을 코드를 실행하기 전에 잡습니다. 리팩터링할 때 "이 함수를 바꾸면 어디가 깨지는가"를 도구가 찾아 줍니다.

이 강의는 문법을 나열하는 데 그치지 않고, **어디에 타입을 쓰고 어디에 런타임 검증을 둘지**를 설계하는 관점을 다룹니다. 타입 힌트는 문서이자 계약이며, 검사기를 CI에 넣어야 실제 효용이 생깁니다.

## 핵심 개념 1: 기본 표기

```python
from collections.abc import Callable, Iterable, Mapping, Sequence

def total_cents(prices: Sequence[int], discount: float = 0.0) -> int:
    return int(sum(prices) * (1 - discount))

def find_order(order_id: str) -> dict[str, object] | None:
    ...

def apply(fn: Callable[[int], str], value: int) -> str:
    return fn(value)

Status = str  # 별칭
```

- 컬렉션은 `list[int]`, `dict[str, int]`, `set[str]`, `tuple[int, ...]`처럼 원소 타입을 명시합니다.
- `X | None`은 "X 또는 None"입니다. `Optional[X]`와 같습니다.
- 인자에는 `Sequence`·`Iterable`·`Mapping` 같은 추상 타입을 쓰면 구현체를 가리지 않습니다.
- 반환 타입 `None`은 "값을 반환하지 않음"을 뜻합니다.
- `Any`는 검사를 포기하는 것입니다. 남용하면 타입 힌트의 이득이 사라집니다.
- `object`는 "무엇이든"이지만 사용하려면 타입을 좁혀야 합니다.

> [!TIP]
> 인자 타입은 **받는 쪽이 필요한 최소 계약**으로, 반환 타입은 **주는 쪽이 보장하는 최대 정보**로 씁니다. 리스트를 읽기만 하면 `Sequence`, 순회만 하면 `Iterable`을 받습니다.

## 핵심 개념 2: PEP 695 제네릭

파이썬 3.12+는 제네릭 문법을 간결하게 만듭니다.

```python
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
```

- `class Box[T]`는 타입 매개변수 `T`를 선언합니다.
- `def first[T](...)`는 함수 단위 제네릭입니다.
- `type Pair[T] = tuple[T, T]`는 타입 별칭을 선언합니다.
- 기존 `TypeVar`·`Generic`보다 읽기 쉽고, 스코프가 명확합니다.
- 런타임에는 여전히 타입 소거(erasure)가 일어납니다. `Box[int]`와 `Box[str]`은 실행 시 같은 클래스입니다.

### 바운드와 제약

```python
def largest[T: int | float](items: Sequence[T]) -> T:
    return max(items)
```

`T: int | float`은 T가 int 또는 float의 서브타입이어야 함을 뜻합니다. 기존 `TypeVar("T", bound=...)`에 해당합니다.

### 가변성

리스트는 불변이 아니라 **불공변(invariant)** 입니다. `list[int]`는 `list[float]`에 대입할 수 없습니다. `Sequence`는 공변(covariant)이라 `Sequence[int]`를 `Sequence[float]`로 볼 수 있습니다. 이 차이를 알면 컬렉션 타입을 고를 때 실수를 줄입니다.

## 핵심 개념 3: Protocol과 구조적 타이핑

상속 없이 "이런 메서드가 있으면 된다"는 계약을 표현합니다.

```python
from typing import Protocol

class Notifier(Protocol):
    def send(self, message: str) -> None: ...

def alert(notifier: Notifier, message: str) -> None:
    notifier.send(message)
```

- `EmailNotifier`, `SlackNotifier`, 테스트용 `FakeNotifier` 모두 명시적 상속 없이 통과합니다.
- 런타임 검사는 기본적으로 하지 않습니다. `@runtime_checkable`을 붙이면 `isinstance`가 가능하지만 메서드 존재만 봅니다.
- 표준 라이브러리의 `Iterable`·`Sized`·`Hashable`도 Protocol입니다.
- ABC와 달리 구현을 강제하지 않으므로, 외부 타입·테스트 대역에 유연합니다.

## 핵심 개념 4: TypedDict와 Literal

### TypedDict

JSON·API 응답처럼 dict 구조를 유지해야 할 때 씁니다.

```python
from typing import NotRequired, TypedDict

class Order(TypedDict):
    id: str
    amount: int
    note: NotRequired[str]
```

- 런타임에는 그냥 dict입니다. 검사기는 키·값 타입을 확인합니다.
- `NotRequired`·`Required`로 선택 키를 표현합니다.
- `total=False`로 모든 키를 선택적으로 만들 수 있습니다.
- 검증·변환은 하지 않으므로 신뢰 경계에서는 pydantic 등을 함께 씁니다.

### Literal

정해진 값만 허용합니다.

```python
from typing import Literal

Status = Literal["pending", "paid", "cancelled"]

def transition(current: Status, next_: Status) -> bool:
    return (current, next_) in {("pending", "paid"), ("paid", "cancelled")}
```

- 문자열 오타를 정적 검사로 잡습니다.
- `Literal[1, 2, 3]`처럼 숫자·불리언도 가능합니다.
- 선택지가 많거나 런타임에 바뀌면 `Enum`이 낫습니다.

### Annotated

타입에 메타데이터를 붙입니다.

```python
from typing import Annotated

PositiveInt = Annotated[int, "gt=0"]

def withdraw(amount: PositiveInt) -> None:
    ...
```

프레임워크(FastAPI·pydantic)는 `Annotated`의 메타데이터를 읽어 검증 규칙으로 씁니다. 표준 검사기는 메타데이터를 무시합니다.

## 핵심 개념 5: overload

입력 타입에 따라 반환 타입이 달라질 때 `@overload`로 각 경우를 선언합니다.

```python
from typing import overload

@overload
def parse(value: str) -> int: ...
@overload
def parse(value: bytes) -> str: ...
def parse(value: str | bytes) -> int | str:
    if isinstance(value, str):
        return int(value)
    return value.decode()
```

- `@overload` 선언은 여러 개, 실제 구현은 하나입니다.
- 구현 시그니처는 선언들을 포괄해야 합니다.
- 호출자는 선언만 보고 반환 타입을 추론합니다.
- `@overload`는 런타임에 아무 동작도 하지 않습니다. `typing.overload`를 import해야 합니다.

## 핵심 개념 6: 검사기 도입

대표적인 도구는 다음과 같습니다.

| 도구 | 특징 |
|---|---|
| mypy | 가장 널리 쓰이는 정적 검사기, 플러그인 생태계 |
| pyright | 빠른 검사기, VS Code Pylance 기반 |
| ty | Rust로 만든 고속 검사기, 점진적 도입 |

```mermaid
flowchart LR
    A["소스 코드 + 타입 힌트"] --> B["정적 검사기<br/>mypy·pyright"]
    B -->|"타입 오류"| C["CI 실패"]
    B -->|"통과"| D["실행"]
    D --> E["외부 입력"]
    E --> F["런타임 검증 계층"]
```

정적 검사와 런타임 검증은 서로를 대체하지 않습니다. 검사기는 코드 내부의 일관성을, 런타임 검증은 외부에서 들어오는 데이터의 신뢰성을 담당합니다.

도입 전략은 다음과 같습니다.

1. **새 코드부터.** 기존 코드 전체에 예외를 두고, 새 파일은 엄격하게 검사합니다.
2. **점진적 강화.** `strict = true`를 한 번에 켜지 말고, 모듈별로 설정합니다.
3. **CI에 넣습니다.** 로컬에서만 돌리면 금방 무시됩니다.
4. **`Any`를 줄입니다.** `Any`가 퍼지면 검사가 무력화됩니다. `disallow_any_explicit` 같은 옵션을 검토합니다.
5. **런타임 검증과 분리합니다.** 타입 힌트는 외부 입력을 검증하지 않습니다. API 경계에는 pydantic·수동 검증을 둡니다.

```toml
# pyproject.toml 개념 예시
# [tool.mypy]
# python_version = "3.14"
# strict = true
# warn_unused_ignores = true
```

> [!WARNING]
> 타입 힌트를 런타임 검증으로 착각하지 마세요. `def f(x: int)`에 `"3"`을 넘겨도 실행됩니다. 타입은 개발 도구를 위한 계약이고, 신뢰할 수 없는 입력은 별도로 검증해야 합니다.

## 핵심 개념 7: 실전 패턴

### 경계에서 좁히기

```python
from typing import Any, cast

def handle(payload: dict[str, Any]) -> str:
    order_id = payload.get("id")
    if not isinstance(order_id, str):
        raise ValueError("id는 문자열이어야 합니다")
    return order_id
```

`Any`로 들어온 외부 데이터를 `isinstance`로 좁혀 안전한 타입으로 만듭니다. `cast`는 검사기에게 "내가 보장한다"고 알리는 것이지 런타임 검증이 아닙니다.

### 불가능한 상태 배제

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class Paid:
    transaction_id: str

@dataclass(frozen=True)
class Pending:
    retry_count: int

PaymentState = Paid | Pending
```

`match`와 함께 쓰면 상태별 필드를 안전하게 다룰 수 있습니다. 문자열 상태 코드보다 누락·오타를 줄입니다.

### 제네릭 컨테이너

```python
class Repository[T]:
    def __init__(self) -> None:
        self._items: list[T] = []

    def add(self, item: T) -> None:
        self._items.append(item)

    def all(self) -> list[T]:
        return list(self._items)
```

도메인별 저장소를 만들 때 타입 매개변수로 원소 타입을 고정합니다.

### 데코레이터 타입

```python
from collections.abc import Callable
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")

def logged(fn: Callable[P, R]) -> Callable[P, R]:
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        print("call", fn.__name__)
        return fn(*args, **kwargs)
    return wrapper
```

`ParamSpec`은 인자 시그니처를, `TypeVar`는 반환 타입을 보존합니다. 데코레이터가 함수 시그니처를 바꾸지 않음을 검사기에 알립니다.

### 타입 별칭과 NewType

```python
type OrderId = str
from typing import NewType
UserId = NewType("UserId", int)
```

- `type` 문은 투명한 별칭입니다. `OrderId`와 `str`은 검사기에서 같은 타입입니다.
- `NewType`은 런타임에는 그대로지만 검사기에서 별도 타입으로 취급합니다. `UserId(3)`처럼 호출해 만들고, `int`를 그대로 `UserId` 자리에 넣으면 경고합니다.
- 단위(센트·원)·ID 종류를 구분할 때 유용합니다. 다만 런타임 검증은 없습니다.

### 제네릭 상속과 공변

```python
class Repo[T]:
    def get(self, key: str) -> T | None: ...
```

- `Repo[Order]`와 `Repo[User]`는 서로 대입할 수 없습니다(불공변).
- 읽기 전용 컬렉션은 공변입니다. `Sequence[Dog]`는 `Sequence[Animal]`로 볼 수 있습니다.
- 쓰기가 가능한 `list`는 불공변이라 안전합니다.
- 직접 Protocol을 정의할 때 `covariant=True`·`contravariant=True`를 지정할 수 있습니다.

```python
from typing import Protocol, TypeVar

T_co = TypeVar("T_co", covariant=True)

class Reader(Protocol[T_co]):
    def read(self) -> T_co: ...
```

### 검사기 오류를 다루는 법

- `# type: ignore[code]`는 최후 수단입니다. 사유와 코드를 함께 적습니다.
- `cast(T, value)`는 검사기에게 타입을 단언합니다. 런타임 검증이 아니므로 경계에서만 씁니다.
- `assert isinstance(x, T)`는 검사기 좁히기와 런타임 확인을 동시에 합니다.
- 서드파티 스텁이 없으면 `types-*` 패키지나 `py.typed` 표시를 확인합니다.
- `reveal_type(x)`(mypy)로 추론된 타입을 확인합니다.

### 타입과 문서의 역할 분담

| 정보 | 표현 수단 |
|---|---|
| 인자·반환 타입 | 애너테이션 |
| None 가능성 | `X | None` |
| 키 구조 | `TypedDict` |
| 선택지 | `Literal`·`Enum` |
| 범위·단위 | docstring·`Annotated`·런타임 검증 |
| 상태 전이 | `Enum`·유니온 타입·테스트 |
| 외부 입력 | pydantic·수동 검증 |

타입으로 표현할 수 없는 제약은 문서와 테스트로 보완합니다.

## 실무에서는

**공개 함수·경계에 먼저.** 라이브러리 API, 서비스 경계, 데이터 모델에 타입을 붙입니다. 내부의 짧은 헬퍼는 나중에 해도 됩니다.

**추상 컬렉션을 받습니다.** `list`보다 `Sequence`·`Iterable`·`Mapping`을 쓰면 호출자가 어떤 구현체를 넘겨도 됩니다.

**`Any`를 경계에 가둡니다.** 외부 JSON은 `Any`로 받고, 검증 후 구체 타입으로 변환합니다. `Any`가 코드 깊숙이 흐르지 않게 합니다.

**검사기를 CI에 넣습니다.** mypy 또는 pyright를 파이프라인에 추가하고, 새 코드부터 strict로 시작합니다.

**문서 문자열과 함께.** 타입으로 표현하기 어려운 제약(단위·범위·상태 전이)은 docstring과 런타임 검증으로 보완합니다.

**흔한 실수**를 정리합니다.

- `Optional[X]`를 "선택 인자"로 오해합니다. 실제로는 `X | None`입니다.
- `list[int]`와 `list[float]`를 호환된다고 생각합니다.
- `Any`를 남발해 검사를 무력화합니다.
- 타입 힌트가 런타임 검증을 해 준다고 믿습니다.
- `@overload` 구현 시그니처가 선언과 맞지 않습니다.
- `cast`로 검증을 생략합니다.
- 검사기를 로컬에서만 돌립니다.

## 정리

- 기본 표기(`list[int]`, `X | None`, `Callable`)로 함수 계약을 표현합니다.
- PEP 695(`class Box[T]`, `def first[T]`, `type`)로 제네릭을 간결하게 정의합니다.
- `Protocol`은 구조적 계약, `TypedDict`는 dict 구조, `Literal`은 선택지를 표현합니다.
- `@overload`는 입력에 따른 반환 타입을 구분하고, `Annotated`는 메타데이터를 붙입니다.
- 타입 힌트는 런타임 검증이 아니므로, 외부 입력은 별도로 검증하고 검사기를 CI에 넣습니다.

## 다음 강의 예고

다음 강의 [파일과 직렬화](/courses/python/05-robust-code/03-files-serialization)에서는 `pathlib`로 경로를 다루고, 텍스트·바이너리 파일, JSON·CSV·pickle·TOML, 인코딩과 원자적 쓰기를 다룹니다.

## 더 읽을거리

- [Python — typing](https://docs.python.org/3/library/typing.html)
- [PEP 695 — Type Parameter Syntax](https://peps.python.org/pep-0695/)
- [mypy 문서](https://mypy.readthedocs.io/)
- [pyright 문서](https://microsoft.github.io/pyright/)
- [ty 문서](https://docs.astral.sh/ty/)
