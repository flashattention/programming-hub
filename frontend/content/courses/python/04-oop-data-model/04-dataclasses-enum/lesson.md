---
title: "dataclass·Enum·NamedTuple: 반복 없는 값 객체"
summary: "`@dataclass`의 field·default_factory·frozen·slots·kw_only·order 옵션과 `__post_init__` 검증을 익히고, `Enum`·`IntEnum`·`StrEnum`, `NamedTuple`, `TypedDict`를 상황에 맞게 고릅니다. pydantic·attrs와의 차이, 직렬화·불변성·성능까지 주문 도메인 예제로 다룹니다."
duration: 60
level: 중급
tags: [python, dataclass, enum, namedtuple, typeddict, pydantic, value-object]
requiresKey: false
objectives:
  - "@dataclass의 주요 옵션과 field 설정을 활용할 수 있다"
  - __post_init__으로 값 객체의 불변식을 검증할 수 있다
  - Enum·IntEnum·StrEnum을 상황에 맞게 사용할 수 있다
  - NamedTuple·TypedDict·dataclass의 차이를 설명하고 선택할 수 있다
  - pydantic·attrs와 표준 dataclass의 역할 차이를 설명할 수 있다
---

## 왜 필요한가요?

주문·결제·좌표·설정처럼 "값 여러 개를 묶어 하나의 의미로 다루는" 객체가 많습니다. 이를 매번 `__init__`·`__repr__`·`__eq__`·`__hash__`로 구현하면 코드가 반복되고 실수가 생깁니다. 특히 `__eq__`만 만들고 `__hash__`를 잊거나, 가변 기본값을 공유하는 버그는 반복해서 나타납니다.

`@dataclass`는 이런 **값 객체(value object)** 의 상용구를 자동으로 만들어 줍니다. `Enum`은 정해진 선택지를 타입으로 표현하고, `NamedTuple`은 가볍고 불변인 튜플 필드를, `TypedDict`는 JSON 같은 딕셔너리 구조에 타입을 붙입니다.

이 강의는 각 도구의 **정확한 동작과 선택 기준**을 다룹니다. "무조건 dataclass"가 아니라, 데이터의 성격(불변/가변, 직렬화, 검증, 성능)에 맞는 도구를 고르는 것이 목표입니다.

## 핵심 개념 1: dataclass 기본

```python
from dataclasses import dataclass

@dataclass
class Point:
    x: int
    y: int

p = Point(1, 2)
print(p)                 # Point(x=1, y=2)
print(p == Point(1, 2))  # True
```

`@dataclass`는 클래스 필드 애너테이션을 읽어 다음을 생성합니다.

- `__init__(self, x, y)`
- `__repr__`
- `__eq__`
- 옵션에 따라 `__hash__`, 비교 메서드

```mermaid
flowchart LR
    A["클래스 애너테이션<br/>x: int, y: int"] --> B["@dataclass 처리"]
    B --> C["__init__"]
    B --> D["__repr__"]
    B --> E["__eq__"]
    B --> F["옵션: __hash__·비교"]
    C --> G["Point(1, 2)"]
```

기본값은 필드 선언에 씁니다. 기본값이 있는 필드는 없는 필드 뒤에 와야 합니다.

```python
@dataclass
class Order:
    order_id: str
    status: str = "PENDING"
```

### field와 default_factory

가변 기본값은 `field(default_factory=...)`를 씁니다.

```python
from dataclasses import dataclass, field

@dataclass
class Order:
    order_id: str
    items: list[str] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)
```

`items: list[str] = []`라고 쓰면 `ValueError: mutable default ... is not allowed`가 납니다. dataclass가 이런 함정을 미리 막아 주는 것입니다.

`field`의 주요 인자:

| 인자 | 의미 |
|---|---|
| `default` | 기본값(불변) |
| `default_factory` | 기본값 생성 함수(가변) |
| `init=False` | 생성자에서 제외 |
| `repr=False` | repr에서 제외(비밀번호 등) |
| `compare=False` | 동등성 비교에서 제외 |
| `hash=False` | 해시에서 제외 |
| `metadata` | 부가 정보(직렬화·검증 힌트) |

## 핵심 개념 2: 불변성 — frozen과 slots

```python
@dataclass(frozen=True)
class Money:
    amount: int
    currency: str = "KRW"

m = Money(1000)
# m.amount = 2000   # FrozenInstanceError
print(hash(m))       # frozen=True면 __hash__ 자동 생성
```

- `frozen=True`는 필드 대입을 막고 `__hash__`를 만들어 줍니다.
- 불변 값은 딕셔너리 키·집합 원소로 안전합니다.
- `object.__setattr__`를 쓰면 우회할 수 있지만, 관례를 깨는 행위입니다.
- 상속에서 frozen과 non-frozen을 섞으면 오류가 납니다.

`slots=True`는 `__slots__`를 생성해 메모리를 줄입니다.

```python
@dataclass(slots=True)
class Pixel:
    r: int
    g: int
    b: int
```

- 인스턴스마다 `__dict__`가 사라져 메모리가 줄어듭니다.
- 정의되지 않은 속성을 추가할 수 없습니다.
- `frozen=True`와 함께 쓸 수 있습니다.
- 상속·다중 상속에서는 제약이 있습니다.

`kw_only=True`는 모든 필드를 키워드 인자로만 받게 합니다.

```python
@dataclass(kw_only=True)
class Config:
    host: str
    port: int = 8080

Config(host="localhost")          # OK
# Config("localhost")             # TypeError
```

인자 순서 실수를 줄이고, 기본값 필드 순서 제약을 완화합니다.

## 핵심 개념 3: __post_init__ 검증

생성 후 검증·계산이 필요하면 `__post_init__`을 씁니다.

```python
@dataclass
class Order:
    order_id: str
    quantity: int
    unit_price_cents: int

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("수량은 1 이상이어야 합니다")
        if self.unit_price_cents < 0:
            raise ValueError("단가는 음수일 수 없습니다")

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents
```

- `__init__`이 필드를 설정한 뒤 자동으로 호출됩니다.
- `frozen=True`에서 값을 계산해 넣으려면 `object.__setattr__(self, "field", value)`를 씁니다.
- 검증 실패는 `ValueError`·`TypeError`로 명확히 알립니다.

```python
@dataclass(frozen=True)
class Range:
    start: int
    end: int

    def __post_init__(self) -> None:
        if self.start > self.end:
            object.__setattr__(self, "start", self.end)
            object.__setattr__(self, "end", self.start)
```

> [!WARNING]
> `__post_init__`은 상속 시 부모가 자동으로 호출하지 않습니다. 자식에서 정의하면 `super().__post_init__()`를 직접 호출해야 합니다.

## 핵심 개념 4: order와 비교

```python
@dataclass(order=True)
class Version:
    major: int
    minor: int
```

`order=True`는 `__lt__`·`__le__`·`__gt__`·`__ge__`를 만들어 필드 순서대로 비교합니다. 비교에서 제외할 필드는 `field(compare=False)`로 표시합니다.

```python
@dataclass(order=True)
class Job:
    priority: int
    name: str = field(compare=False)
```

## 핵심 개념 5: Enum

정해진 선택지를 문자열·정수 대신 타입으로 표현합니다.

```python
from enum import Enum, IntEnum, StrEnum

class Status(Enum):
    PENDING = "pending"
    PAID = "paid"
    SHIPPED = "shipped"

print(Status.PAID.value)      # paid
print(Status("paid"))         # Status.PAID
print(Status.PAID.name)       # PAID
```

- `Enum` 멤버는 고유하며, 같은 값을 중복 정의하면 별칭(alias)이 됩니다.
- `Status.PAID == "paid"`는 False입니다. 값 비교는 `.value`로 합니다.
- `StrEnum`(3.11+)은 문자열과 호환되어 `Status.PAID == "paid"`가 True입니다.
- `IntEnum`은 정수와 호환되지만, 암묵적 정수 연산은 의도를 흐릴 수 있습니다.
- `auto()`로 값을 자동 부여할 수 있습니다.

```python
class Status(StrEnum):
    PENDING = "pending"
    PAID = "paid"

def is_final(status: Status) -> bool:
    return status in {Status.PAID}
```

### Enum 확장

- `@unique`로 값 중복을 금지합니다.
- `_missing_`으로 사용자 정의 조회를 구현합니다.
- `Flag`/`IntFlag`로 비트 조합을 표현합니다.
- Enum 멤버에 메서드·프로퍼티를 붙일 수 있습니다.

## 핵심 개념 6: NamedTuple과 TypedDict

### NamedTuple

```python
from typing import NamedTuple

class Point(NamedTuple):
    x: int
    y: int

p = Point(1, 2)
print(p.x, p[0])          # 1 1
print(p._replace(x=10))   # Point(x=10, y=2)
```

- 튜플이므로 불변·해시 가능·구조 분해 가능합니다.
- 필드 이름으로 접근할 수 있습니다.
- `dataclass(frozen=True)`보다 가볍고, 튜플이 필요한 API에 잘 맞습니다.
- 메서드·프로퍼티를 추가할 수 있지만, 상속·기본값에는 제약이 있습니다.

### TypedDict

```python
from typing import TypedDict

class OrderDict(TypedDict):
    id: str
    amount: int

order: OrderDict = {"id": "HB-8001", "amount": 1000}
```

- 런타임에는 그냥 dict입니다. 타입 검사기만 구조를 확인합니다.
- JSON·API 응답처럼 dict 형태를 유지해야 할 때 적합합니다.
- 검증·기본값·메서드가 필요하면 dataclass나 pydantic을 씁니다.

| 도구 | 불변 | 해시 | 검증 | 런타임 타입 | 적합 |
|---|---|---|---|---|---|
| dataclass | 옵션 | 옵션 | `__post_init__` | 클래스 | 도메인 값 객체 |
| NamedTuple | 예 | 예 | 제한 | 튜플 | 가벼운 레코드 |
| TypedDict | 아니오 | 불가 | 없음 | dict | JSON 구조 |
| Enum | 예 | 예 | 멤버 정의 | enum | 선택지 |
| pydantic | 모델 설정 | 모델 설정 | 강력 | 클래스 | 외부 입력 검증 |

## 핵심 개념 7: pydantic·attrs와의 차이

표준 dataclass는 **런타임 타입 검증을 하지 않습니다**. `Order(quantity="3")`도 그대로 통과합니다.

- **pydantic**: 외부 입력(JSON·API)을 검증·변환합니다. 잘못된 타입은 `ValidationError`로 거부합니다. FastAPI와 잘 맞습니다.
- **attrs**: dataclass보다 먼저 나온 라이브러리로, 변환기(converter)·검증기(validator)·slots를 유연하게 제공합니다.
- **dataclass**: 표준 라이브러리이고 의존성이 없습니다. 내부 도메인 값 객체·설정에 적합합니다.

경계 설계가 중요합니다. 외부 입력은 pydantic으로 검증하고, 내부 도메인은 dataclass로 표현하는 조합이 흔합니다.

```python
# 개념 예시 (pydantic 설치 환경)
# class OrderIn(BaseModel):
#     order_id: str
#     quantity: int = Field(gt=0)
#
# order = Order.from_validated(OrderIn(...))
```

> [!TIP]
> "dataclass는 검증을 안 한다"는 점을 기억하세요. 타입 애너테이션은 문서·정적 검사용이지 런타임 강제가 아닙니다. 신뢰 경계에서는 반드시 검증 계층을 둡니다.

### InitVar·replace·asdict

`InitVar`는 생성자에는 받지만 인스턴스 필드로 저장하지 않는 값입니다. 비밀번호 원문처럼 해시만 남기고 싶을 때 씁니다.

```python
from dataclasses import InitVar, dataclass, field

@dataclass
class User:
    name: str
    raw_password: InitVar[str] = ""
    password_hash: str = field(init=False, repr=False, default="")

    def __post_init__(self, raw_password: str) -> None:
        self.password_hash = f"hash:{raw_password}"
```

- `__post_init__`은 `InitVar`를 인자로 받습니다.
- `raw_password`는 인스턴스에 남지 않습니다.
- `repr`과 동등성 비교에서도 빠집니다.

`dataclasses.replace(obj, field=value)`는 일부 필드만 바꾼 새 객체를 만듭니다. frozen 객체를 "수정"할 때 유용합니다.

```python
from dataclasses import replace

paid = replace(order, status=Status.PAID)
```

`dataclasses.asdict(obj)`는 깊은 복사로 dict를 만듭니다. 중첩 구조가 크면 비용이 큽니다. 민감 필드는 `field(repr=False)`와 별개로 직렬화에서도 제외해야 합니다.

### 패턴 매칭과 Enum

```python
match order.status:
    case Status.PENDING:
        print("결제 대기")
    case Status.PAID:
        print("결제 완료")
    case _:
        print("기타")
```

Enum과 dataclass는 `match` 문과 잘 어울립니다. 문자열 상수를 쓰면 오타가 런타임까지 숨지만, Enum 멤버는 정적 검사와 자동 완성의 도움을 받습니다.

## 실무에서는

**값 객체는 frozen dataclass부터.** 금액·좌표·ID·기간처럼 값이 바뀌지 않는 개념은 `frozen=True, slots=True`가 안전하고 효율적입니다.

**가변 컬렉션은 default_factory.** 리스트·딕셔너리·집합 기본값은 반드시 `field(default_factory=...)`를 씁니다.

**검증은 __post_init__에.** 수량 > 0, 시작 ≤ 끝, 통화 코드 형식 같은 불변식을 생성 시점에 강제합니다.

**Enum은 문자열 상수 대체로.** `"paid"` 문자열을 곳곳에 쓰면 오타·누락이 생깁니다. `Status.PAID`로 타입과 선택지를 함께 표현합니다.

**직렬화 경계를 분리합니다.** dataclass를 그대로 JSON으로 던지지 말고 `asdict()`·명시적 `to_dict()`를 씁니다. `asdict()`는 깊은 복사를 하므로 성능에 주의합니다.

**상속은 신중히.** dataclass 상속은 필드 순서·기본값·frozen 조합에서 제약이 있습니다. 합성으로 필드를 묶는 편이 단순할 때가 많습니다.

**흔한 실수**를 정리합니다.

- 가변 기본값을 직접 씁니다.
- `frozen=True`인데 `__post_init__`에서 일반 대입을 시도합니다.
- `__post_init__` 상속 호출을 빠뜨립니다.
- Enum을 문자열처럼 `==` 비교합니다.
- dataclass가 타입을 검증한다고 믿습니다.
- `asdict()`의 깊은 복사 비용을 무시합니다.

## 정리

- `@dataclass`는 값 객체의 `__init__`·`__repr__`·`__eq__`를 자동 생성합니다.
- `field(default_factory=...)`로 가변 기본값을 안전하게 만들고, `frozen`·`slots`·`kw_only`·`order`로 동작을 조정합니다.
- `__post_init__`에서 불변식을 검증하고, frozen에서는 `object.__setattr__`을 씁니다.
- `Enum`은 선택지를 타입으로, `NamedTuple`은 가벼운 불변 레코드, `TypedDict`는 dict 구조에 적합합니다.
- 표준 dataclass는 런타임 검증을 하지 않으므로, 외부 입력은 pydantic 같은 검증 계층으로 처리합니다.

## 다음 강의 예고

다음 강의 [프로퍼티와 디스크립터](/courses/python/04-oop-data-model/05-properties-descriptors)에서는 `property`의 동작 원리, `__getattr__`·`__setattr__`, 디스크립터 프로토콜, `__slots__`와 속성 접근 제어를 다룹니다.

## 더 읽을거리

- [Python — dataclasses](https://docs.python.org/3/library/dataclasses.html)
- [Python — enum](https://docs.python.org/3/library/enum.html)
- [Python — typing.NamedTuple](https://docs.python.org/3/library/typing.html#typing.NamedTuple)
- [pydantic — Models](https://docs.pydantic.dev/latest/concepts/models/)
