---
title: "상속·MRO·ABC·Protocol: 결합도를 낮추는 다형성"
summary: "`super()`와 C3 선형화로 다중 상속의 메서드 탐색 순서를 이해하고, 추상 기반 클래스(ABC)와 `typing.Protocol`로 계약을 표현하는 법을 배웁니다. 덕 타이핑과 구조적 서브타이핑, 상속과 합성의 선택 기준, 실제 결제·알림 파이프라인 설계를 다룹니다."
duration: 60
level: 중급
tags: [python, inheritance, mro, abc, protocol, duck-typing, composition]
requiresKey: false
objectives:
  - super()와 C3 선형화로 다중 상속의 메서드 탐색 순서를 설명할 수 있다
  - ABC와 abstractmethod로 구현 강제 계약을 만들 수 있다
  - Protocol로 구조적 서브타이핑을 표현하고 결합도를 낮출 수 있다
  - 덕 타이핑과 명목적 상속의 차이를 구분할 수 있다
  - 상속과 합성 중 상황에 맞는 설계를 선택할 수 있다
---

## 왜 필요한가요?

결제 수단이 카드·계좌이체·포인트로 늘어난다고 합시다. 각 수단은 "결제하기", "취소하기"라는 같은 계약을 따르지만 내부 구현은 완전히 다릅니다. 호출하는 쪽은 구체 타입을 몰라도 같은 방식으로 다룰 수 있어야 합니다. 이때 쓰는 것이 **다형성**입니다.

파이썬은 상속, 추상 기반 클래스, 덕 타이핑, `Protocol`이라는 여러 도구로 다형성을 표현합니다. 도구가 많다는 것은 **선택 기준**이 필요하다는 뜻입니다. 무조건 상속을 쓰면 부모 변경이 자식 전체에 파급되고, MRO가 복잡해지며, 테스트가 어려워집니다. 반대로 아무 계약 없이 덕 타이핑만 쓰면 런타임에야 누락된 메서드를 발견합니다.

이 강의는 상속의 동작 원리를 정확히 이해한 뒤, **결합도를 낮추는 방향**으로 도구를 고르는 법을 다룹니다.

## 핵심 개념 1: super()와 MRO

`super()`는 부모 클래스 하나를 가리키는 것이 아니라, **MRO(메서드 탐색 순서)** 에서 현재 클래스 다음에 오는 클래스를 가리킵니다.

```python
class A:
    def hello(self):
        return "A"

class B(A):
    def hello(self):
        return "B → " + super().hello()

class C(A):
    def hello(self):
        return "C → " + super().hello()

class D(B, C):
    pass

print(D().hello())      # B → C → A
print([c.__name__ for c in D.__mro__])  # ['D', 'B', 'C', 'A', 'object']
```

MRO는 **C3 선형화**로 계산됩니다. 규칙은 다음과 같습니다.

1. 자식이 부모보다 먼저 옵니다.
2. 각 클래스의 부모 순서를 존중합니다(`B`가 `C`보다 먼저).
3. 단조성을 유지합니다(순서가 모순되지 않음).

```mermaid
flowchart TB
    D["D"] --> B["B"]
    D --> C["C"]
    B --> A["A"]
    C --> A
    A --> O["object"]
    D -. "MRO: D → B → C → A → object" .-> O
```

`super().hello()`가 `A`가 아니라 `C`를 호출하는 이유가 여기 있습니다. 협력적 다중 상속(cooperative multiple inheritance)에서는 모든 클래스가 `super()`를 호출해 체인을 이어야 합니다.

> [!WARNING]
> 다중 상속에서 한 클래스가 `super()`를 건너뛰면 체인이 끊겨 초기화나 정리가 누락됩니다. `__init__`에서도 `super().__init__(**kwargs)`를 일관되게 호출합니다.

### MRO 확인과 충돌

```python
print(D.mro())
```

파이썬이 일관된 MRO를 만들 수 없으면 `TypeError: Cannot create a consistent method resolution order`가 납니다. 이런 구조는 설계를 단순화하라는 신호입니다.

## 핵심 개념 2: 추상 기반 클래스(ABC)

ABC는 "이 메서드를 반드시 구현하라"는 계약을 런타임에 강제합니다.

```python
from abc import ABC, abstractmethod

class PaymentMethod(ABC):
    @abstractmethod
    def pay(self, amount_cents: int) -> str:
        ...

    @abstractmethod
    def cancel(self, transaction_id: str) -> None:
        ...

    def describe(self) -> str:
        return f"{type(self).__name__} 결제 수단"
```

- `ABC`를 상속하고 `@abstractmethod`를 붙입니다.
- 추상 메서드를 모두 구현하지 않은 서브클래스는 인스턴스화할 때 `TypeError`가 납니다.
- 일부만 기본 구현을 제공하고 나머지만 강제할 수 있습니다.
- `register()`로 가상 서브클래스를 등록할 수 있지만, 남용하면 계약이 흐려집니다.

```python
class CardPayment(PaymentMethod):
    def pay(self, amount_cents: int) -> str:
        return f"card-{amount_cents}"

    def cancel(self, transaction_id: str) -> None:
        print("카드 취소", transaction_id)
```

ABC는 **명목적(nominal) 타이핑**입니다. 상속 관계가 있어야 인정됩니다. 반면 파이썬의 기본 철학은 덕 타이핑입니다.

## 핵심 개념 3: 덕 타이핑

"오리처럼 걷고 오리처럼 울면 오리다." 파이썬은 객체의 타입이 아니라 **가진 메서드**로 동작을 판단합니다.

```python
def settle(method, amount_cents: int) -> str:
    return method.pay(amount_cents)

class MockPayment:              # PaymentMethod를 상속하지 않음
    def pay(self, amount_cents: int) -> str:
        return f"mock-{amount_cents}"

print(settle(MockPayment(), 1000))
```

- 상속 없이도 같은 메서드가 있으면 동작합니다.
- 테스트 대역(mock)을 쉽게 만들 수 있습니다.
- 단점은 **런타임까지 오류를 모른다**는 것입니다. `method.pya(...)` 오타는 호출 시점에야 드러납니다.

정적 타입 검사기(mypy, pyright)를 쓰면 덕 타이핑의 유연성과 컴파일 타임 검사의 이점을 함께 얻을 수 있습니다.

## 핵심 개념 4: Protocol과 구조적 서브타이핑

`typing.Protocol`은 "이런 메서드·속성을 가진 타입"이라는 구조적 계약을 정의합니다. 상속 없이도 타입 검사기가 만족 여부를 확인합니다.

```python
from typing import Protocol

class PaymentMethod(Protocol):
    def pay(self, amount_cents: int) -> str: ...
    def cancel(self, transaction_id: str) -> None: ...

def settle(method: PaymentMethod, amount_cents: int) -> str:
    return method.pay(amount_cents)
```

- `Protocol`을 상속한 클래스는 **암묵적으로** 계약을 만족합니다.
- 런타임 검사는 기본적으로 하지 않습니다(정적 검사용).
- `@runtime_checkable`을 붙이면 `isinstance` 검사가 가능하지만, 메서드 존재만 확인하고 시그니처는 보지 않습니다.
- 표준 라이브러리의 `Iterable`, `Sized`, `Hashable`도 Protocol 기반입니다.

| 도구 | 계약 강제 | 상속 필요 | 검사 시점 |
|---|---|---|---|
| 덕 타이핑 | 없음 | 아니오 | 런타임 |
| ABC | 강함 | 예 | 인스턴스화 |
| Protocol | 정적 | 아니오 | 타입 검사 |
| dataclass | 값 구조 | 아니오 | 타입 검사 |

### ABC vs Protocol 선택

- **ABC**: 공통 구현·템플릿 메서드·명시적 계층이 필요할 때.
- **Protocol**: 외부 라이브러리 타입처럼 상속을 강제할 수 없을 때, 테스트 대역·어댑터를 유연하게 받을 때.
- **둘 다**: 내부 구현은 ABC로, 공개 API 경계는 Protocol로 표현할 수 있습니다.

## 핵심 개념 5: 상속의 함정

### 깊은 계층

`A → B → C → D → E`처럼 깊어지면 한 클래스를 이해하기 위해 부모 전체를 읽어야 합니다. 3단계를 넘으면 합성을 검토합니다.

### 취약한 기반 클래스

부모의 내부 구현에 자식이 의존하면, 부모의 사소한 변경이 자식을 깹니다.

```python
class Base:
    def save(self):
        self._validate()
        self._write()

class Child(Base):
    def _write(self):   # 부모 내부 훅에 의존
        ...
```

### is-a vs has-a

- `PremiumCustomer`는 `Customer`를 상속(is-a)할 수 있습니다.
- `Order`는 `Customer`를 **가집니다**(has-a). 상속하면 안 됩니다.
- `EmailNotifier`는 `Notifier`를 구현(is-a)합니다.

### 리스코프 치환 원칙

서브클래스는 부모의 계약을 깨지 않아야 합니다. 부모가 "음수를 허용하지 않는다"고 했는데 자식이 허용하면 치환 불가능합니다.

## 핵심 개념 6: 합성과 위임

합성은 객체를 부품으로 조립합니다. 런타임에 교체할 수 있고 결합도가 낮습니다.

```python
class Notifier(Protocol):
    def send(self, message: str) -> None: ...

class EmailNotifier:
    def send(self, message: str) -> None:
        print("email:", message)

class SlackNotifier:
    def send(self, message: str) -> None:
        print("slack:", message)

class AlertService:
    def __init__(self, notifier: Notifier):
        self._notifier = notifier

    def alert(self, message: str) -> None:
        self._notifier.send(message)
```

`AlertService`는 구체 알림 수단을 모릅니다. 테스트에서는 `FakeNotifier`를 넣고, 운영에서는 이메일·슬랙을 조합합니다. 상속 계층을 만들지 않고도 다형성을 얻습니다.

> [!TIP]
> "상속은 강한 결합, 합성은 느슨한 결합"이라는 구호를 외우기보다, **변경 가능성이 있는 축**을 찾으세요. 알림 수단·저장소·시계처럼 교체 가능한 부품은 합성으로 주입합니다.

## 핵심 개념 7: 실제 파이프라인 설계

주문 처리 파이프라인을 예로 들어 봅시다.

```python
class Repository(Protocol):
    def save(self, order: dict) -> None: ...
    def find(self, order_id: str) -> dict | None: ...

class Clock(Protocol):
    def now(self) -> str: ...

class OrderService:
    def __init__(self, repo: Repository, clock: Clock, notifier: Notifier):
        self._repo = repo
        self._clock = clock
        self._notifier = notifier

    def place(self, order_id: str) -> None:
        order = {"id": order_id, "created_at": self._clock.now(), "status": "PLACED"}
        self._repo.save(order)
        self._notifier.send(f"주문 {order_id} 접수")
```

- 저장소·시계·알림을 Protocol로 추상화합니다.
- 운영 구현과 테스트 대역을 자유롭게 교체합니다.
- `OrderService`는 비즈니스 규칙에 집중합니다.
- 상속 계층 없이도 충분한 다형성을 얻습니다.

### 표준 라이브러리의 Protocol

파이썬 표준 라이브러리는 여러 Protocol을 제공합니다.

- `Iterable[T]`: `__iter__`
- `Iterator[T]`: `__iter__`와 `__next__`
- `Sized`: `__len__`
- `Hashable`: `__hash__`
- `Callable[[int], str]`: `__call__`
- `SupportsRead`/`SupportsWrite`: 파일류 객체

함수 인자에 `Iterable[str]`이라고 쓰면 리스트·튜플·제너레이터·집합을 모두 받을 수 있습니다. 구체 타입을 나열하지 않아도 계약이 드러납니다.

### 믹스인 설계

믹스인은 특정 기능만 제공하는 작은 클래스입니다. 단독으로 인스턴스화하지 않고, 다른 클래스에 기능을 더할 때 씁니다.

```python
class TimestampMixin:
    def touch(self) -> None:
        import time
        self.updated_at = time.time()

class SerializableMixin:
    def to_dict(self) -> dict:
        return {k: v for k, v in vars(self).items() if not k.startswith("_")}
```

- 믹스인은 보통 `Mixin` 접미사를 붙입니다.
- `super()` 체인을 끊지 않도록 협력적으로 작성합니다.
- 상태를 거의 갖지 않고, 작은 동작만 제공합니다.
- 믹스인이 많아지면 조합이 폭발하므로 2~3개 이내로 유지합니다.

### 추상 속성과 클래스 메서드

`@property`와 `@classmethod`에도 `@abstractmethod`를 붙일 수 있습니다.

```python
class Driver(ABC):
    @property
    @abstractmethod
    def name(self) -> str: ...

    @classmethod
    @abstractmethod
    def from_config(cls, config: dict) -> "Driver": ...
```

이렇게 하면 서브클래스가 속성과 대체 생성자까지 구현하도록 강제할 수 있습니다.

### 상속 vs 합성 판단

| 질문 | 상속 | 합성 |
|---|---|---|
| 관계가 is-a인가? | 예 | 아니오 |
| 부모 계약이 안정적인가? | 예 | 무관 |
| 런타임에 교체해야 하나? | 아니오 | 예 |
| 부모 내부 구현에 의존하나? | 위험 | 안전 |
| 여러 기능을 조합하나? | 다중 상속·믹스인 | 부품 주입 |
| 테스트 대역이 필요한가? | 상속 오버라이드 | 생성자 주입 |

한 문장으로 "A는 B다"가 자연스럽지 않으면 합성을 먼저 검토합니다.

## 실무에서는

**상속은 계약이 안정적일 때만.** 부모의 공개 메서드·불변식이 오래 유지될 것 같을 때 상속합니다. 자주 바뀌는 구현은 합성으로 주입합니다.

**공개 API에는 Protocol을 고려합니다.** 외부 사용자가 상속을 강제당하지 않고, 필요한 메서드만 맞추면 됩니다.

**내부 구현에는 ABC를 고려합니다.** 팀 내부에서 구현 누락을 빨리 잡고, 공통 템플릿을 공유할 때 유용합니다.

**MRO를 문서화합니다.** 다중 상속을 쓴다면 `__mro__`와 `super()` 호출 규칙을 주석·테스트로 남깁니다.

**구성으로 테스트합니다.** 의존성을 생성자로 주입하면 테스트에서 가짜 구현을 쉽게 넣을 수 있습니다.

**흔한 실수**를 정리합니다.

- 부모 초기화를 `super()` 대신 클래스 이름으로 직접 호출합니다.
- 다중 상속에서 `super()` 체인을 끊습니다.
- ABC 메서드를 구현하지 않고 인스턴스화하려 합니다.
- Protocol을 런타임 검사용으로 오해합니다.
- has-a 관계를 상속으로 표현합니다.
- 상속 계층이 깊어져 이해·테스트가 어려워집니다.
- 믹스인에 상태와 복잡한 초기화를 넣어 조합 순서에 의존하게 만듭니다.

**경계를 문서화합니다.** 공개 클래스가 상속을 허용하는지, 어떤 메서드를 오버라이드해도 되는지, `super()`를 호출해야 하는지를 docstring에 적습니다. 파이썬에는 `final` 키워드가 없으므로 `typing.final`과 문서가 계약을 대신합니다.

## 정리

- `super()`는 MRO의 다음 클래스를 호출하며, C3 선형화가 순서를 결정합니다.
- ABC는 명목적 상속으로 구현을 강제하고, Protocol은 구조적 계약을 정적으로 표현합니다.
- 덕 타이핑은 유연하지만 런타임까지 오류를 숨길 수 있어 타입 검사와 함께 씁니다.
- has-a는 합성, 안정적인 is-a만 상속으로 표현합니다.
- 저장소·알림·시계 같은 교체 가능한 부품은 Protocol + 생성자 주입으로 설계합니다.

## 다음 강의 예고

다음 강의 [dataclass·Enum·NamedTuple](/courses/python/04-oop-data-model/04-dataclasses-enum)에서는 반복되는 값 객체 코드를 줄이는 `@dataclass` 옵션, 불변 설정, `Enum`과 `NamedTuple`, pydantic·attrs와의 차이를 다룹니다.

## 더 읽을거리

- [Python — super()](https://docs.python.org/3/library/functions.html#super)
- [Python — abc](https://docs.python.org/3/library/abc.html)
- [Python — typing.Protocol](https://docs.python.org/3/library/typing.html#typing.Protocol)
- [C3 linearization](https://en.wikipedia.org/wiki/C3_linearization)
