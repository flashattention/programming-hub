---
title: "메타프로그래밍: 클래스 생성에 개입하는 법"
summary: "`__init_subclass__`로 서브클래스 등록·검증을 자동화하고, 클래스 데코레이터로 클래스를 변형하며, 메타클래스와 `__prepare__`로 클래스 생성 과정에 개입하는 법을 배웁니다. `type()` 동적 생성, 속성 순서 보존, 프레임워크가 메타클래스를 쓰는 이유와 '쓰지 말아야 할 기준'을 다룹니다."
duration: 60
level: 고급
tags: [python, metaprogramming, metaclass, init-subclass, class-decorator, type]
requiresKey: false
objectives:
  - __init_subclass__로 서브클래스 등록과 검증을 자동화할 수 있다
  - 클래스 데코레이터로 클래스에 기능을 추가하거나 변형할 수 있다
  - 메타클래스와 __prepare__의 역할을 설명할 수 있다
  - type()으로 동적으로 클래스를 만들 수 있다
  - 메타프로그래밍을 피해야 할 기준과 대안을 판단할 수 있다
---

## 왜 필요한가요?

플러그인이 열 개, 스무 개로 늘어나면 등록 코드를 빠뜨리는 실수가 생깁니다. 설정 클래스마다 반복되는 검증·필드 수집 로직을 붙이는 일도 번거롭습니다. 이런 **반복되는 클래스 수준의 작업**을 자동화하는 도구가 메타프로그래밍입니다.

파이썬은 클래스도 객체입니다. `type`으로 만들 수 있고, 클래스가 만들어지는 과정에 개입할 수 있습니다. `__init_subclass__`, 클래스 데코레이터, 메타클래스가 대표적입니다. ORM, 직렬화 라이브러리, 플러그인 시스템, 테스트 프레임워크가 이런 기법을 씁니다.

다만 메타프로그래밍은 **읽는 사람의 추론 비용**을 높입니다. IDE가 따라가기 어렵고, 스택 트레이스가 복잡해지며, 상속과 조합에서 예상치 못한 충돌이 생깁니다. 이 강의는 도구를 익히는 동시에 **가장 단순한 도구를 먼저 선택하는 기준**을 세우는 데 초점을 둡니다.

## 핵심 개념 1: 클래스도 객체다

```python
class Point:
    x = 1

print(type(Point))            # <class 'type'>
print(Point.__name__)         # Point
print(Point.__dict__["x"])    # 1

# type(name, bases, namespace)로 동적 생성
Point2 = type("Point2", (), {"x": 2, "describe": lambda self: f"x={self.x}"})
print(Point2().describe())    # x=2
```

- 클래스는 `type`의 인스턴스입니다.
- `type(name, bases, namespace)`로 런타임에 클래스를 만들 수 있습니다.
- `__dict__`에는 클래스 속성·메서드가 들어 있습니다.
- 메타클래스는 `type`을 상속해 클래스 생성 과정을 바꾸는 클래스입니다.

```mermaid
flowchart LR
    A["class 문"] --> B["메타클래스 __prepare__"]
    B --> C["네임스페이스(dict)"]
    C --> D["본문 실행"]
    D --> E["메타클래스 __new__"]
    E --> F["메타클래스 __init__"]
    F --> G["__set_name__ 호출"]
    G --> H["__init_subclass__ 호출"]
    H --> I["클래스 완성"]
```

## 핵심 개념 2: __init_subclass__

`__init_subclass__`는 부모 클래스에 정의하면 **서브클래스가 만들어질 때마다** 호출됩니다. 메타클래스 없이 등록·검증을 자동화하는 가장 간단한 방법입니다.

```python
class Plugin:
    registry: dict[str, type["Plugin"]] = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        name = getattr(cls, "name", cls.__name__.lower())
        if name in Plugin.registry:
            raise ValueError(f"플러그인 이름 중복: {name}")
        Plugin.registry[name] = cls

    def run(self) -> str:
        raise NotImplementedError


class CsvPlugin(Plugin):
    name = "csv"

    def run(self) -> str:
        return "csv 처리"


class JsonPlugin(Plugin):
    name = "json"

    def run(self) -> str:
        return "json 처리"


print(Plugin.registry)   # {'csv': CsvPlugin, 'json': JsonPlugin}
```

- 서브클래스 정의 시점에 자동 실행됩니다.
- `super().__init_subclass__(**kwargs)`를 호출해 다른 부모의 체인을 존중합니다.
- 클래스 키워드 인자(`class X(Plugin, priority=10)`)를 받아 설정할 수 있습니다.
- 등록 누락·이름 중복을 정의 시점에 잡습니다.

> [!TIP]
> "서브클래스를 자동 등록하고 싶다"면 메타클래스보다 `__init_subclass__`를 먼저 검토하세요. 대부분의 플러그인 시스템은 이걸로 충분합니다.

### 클래스 키워드 인자

```python
class Handler:
    def __init_subclass__(cls, *, route: str, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.route = route

class HealthHandler(Handler, route="/health"):
    pass

print(HealthHandler.route)   # /health
```

서브클래스 선언에 메타데이터를 붙일 수 있어 설정이 클래스 옆에 모입니다.

## 핵심 개념 3: 클래스 데코레이터

클래스 데코레이터는 클래스를 받아 클래스를 반환하는 함수입니다. `__init_subclass__`보다 **명시적**이고, 상속 없이 적용할 수 있습니다.

```python
def with_repr(cls):
    def __repr__(self):
        fields = ", ".join(f"{k}={v!r}" for k, v in vars(self).items())
        return f"{cls.__name__}({fields})"
    cls.__repr__ = __repr__
    return cls

@with_repr
class Order:
    def __init__(self, order_id: str, amount: int):
        self.order_id = order_id
        self.amount = amount

print(Order("HB-8001", 1000))
```

- 데코레이터가 클래스를 수정하거나 새 클래스를 반환할 수 있습니다.
- 새 클래스를 반환하면 `isinstance`·`super()` 관계가 달라질 수 있어 주의합니다.
- `functools.wraps`는 함수 데코레이터용이고, 클래스에는 `__name__`·`__qualname__` 보존을 직접 고려합니다.

### 등록 데코레이터

```python
def register(registry: dict):
    def decorator(cls):
        registry[cls.__name__] = cls
        return cls
    return decorator

HANDLERS = {}

@register(HANDLERS)
class RefundHandler:
    pass
```

데코레이터는 적용 여부가 코드에 드러나므로, 암묵적 자동 등록보다 예측하기 쉽습니다.

## 핵심 개념 4: 메타클래스

메타클래스는 클래스의 클래스입니다. `type`을 상속하고 `__new__`·`__init__`을 오버라이드해 클래스 생성 자체를 바꿉니다.

```python
class Meta(type):
    def __new__(mcls, name, bases, namespace, **kwargs):
        if name.startswith("_"):
            raise ValueError("밑줄로 시작하는 클래스는 만들 수 없습니다")
        cls = super().__new__(mcls, name, bases, namespace, **kwargs)
        cls.created_by = "Meta"
        return cls

class Base(metaclass=Meta):
    pass

class Service(Base):
    pass

print(Service.created_by)   # Meta
```

- `metaclass=`로 지정합니다.
- 서브클래스는 부모의 메타클래스를 상속합니다.
- `__new__`는 클래스 객체를 만들고, `__init__`은 초기화합니다.
- 여러 부모의 메타클래스가 충돌하면 `TypeError`가 납니다.

### __prepare__

`__prepare__`는 클래스 본문이 실행되기 전에 네임스페이스를 준비합니다. 기본은 일반 dict입니다.

```python
from collections import OrderedDict

class OrderedMeta(type):
    @classmethod
    def __prepare__(mcls, name, bases, **kwargs):
        return OrderedDict()

    def __new__(mcls, name, bases, namespace, **kwargs):
        cls = super().__new__(mcls, name, bases, dict(namespace), **kwargs)
        cls.field_order = list(namespace)
        return cls
```

- 속성 정의 순서를 보존하거나, 중복 정의를 감지할 수 있습니다.
- 최신 파이썬의 dict는 삽입 순서를 보존하므로, 순서만 필요하면 `__prepare__` 없이도 됩니다.
- 중복 이름 감지처럼 본문 실행 중 개입이 필요할 때 유용합니다.

### 메타클래스 충돌

```python
class A(metaclass=type): ...
class B(metaclass=Meta): ...
# class C(A, B): ...  # 메타클래스 충돌 가능
```

프레임워크가 메타클래스를 쓰는 클래스와 일반 클래스를 다중 상속하면 충돌이 납니다. 라이브러리 설계자는 메타클래스 대신 `__init_subclass__`를 선호하는 이유입니다.

## 핵심 개념 5: 속성 수집과 검증

프레임워크는 클래스 본문의 애너테이션·속성을 수집해 스키마를 만듭니다.

```python
class Model:
    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        cls._fields = {
            name: value
            for name, value in vars(cls).items()
            if not name.startswith("_") and not callable(value)
        }

class User(Model):
    id: int = 0
    name: str = ""

print(User._fields)   # {'id': 0, 'name': ''}
```

- `vars(cls)`로 클래스 네임스페이스를 읽습니다.
- 애너테이션은 `cls.__annotations__`에 있습니다.
- 상속 필드를 합치려면 MRO를 순회합니다.
- 검증·기본값·직렬화 규칙을 한곳에서 관리할 수 있습니다.

## 핵심 개념 6: 언제 쓰지 말아야 하는가

메타프로그래밍은 강력하지만 비용이 있습니다.

- **읽기 어렵습니다.** 클래스 정의만 봐서는 동작을 알 수 없습니다.
- **도구 지원이 약합니다.** IDE·타입 검사기가 동적 속성을 따라가지 못할 수 있습니다.
- **디버깅이 어렵습니다.** 스택이 라이브러리 내부를 거칩니다.
- **조합이 깨집니다.** 메타클래스 충돌, 데코레이터 순서, 상속 체인.
- **테스트가 어렵습니다.** 암묵적 등록은 테스트 간 상태를 오염시킵니다.

다음 순서로 대안을 검토합니다.

1. 명시적 함수·팩토리로 충분한가?
2. `__init_subclass__`로 해결되는가?
3. 클래스 데코레이터로 명시적으로 적용할 수 있는가?
4. 정말 클래스 생성 과정 자체를 바꿔야 하는가?

4번만 남았을 때 메타클래스를 씁니다.

> [!WARNING]
> "코드가 짧아진다"는 이유만으로 메타클래스를 도입하지 마세요. 짧아진 정의 대신 디버깅·문서화·도구 지원 비용을 팀 전체가 치릅니다.

### 프레임워크 사례

- **ORM**: 모델 클래스의 필드를 수집해 테이블 매핑을 만듭니다. 메타클래스로 필드 순서·관계를 관리합니다.
- **직렬화 라이브러리**: 애너테이션과 클래스 속성으로 스키마를 만듭니다.
- **웹 프레임워크**: 라우트 데코레이터로 함수를 등록합니다.
- **테스트 프레임워크**: 테스트 클래스·메서드를 수집해 실행 계획을 만듭니다.
- **DI 컨테이너**: 타입 애너테이션을 읽어 의존성을 주입합니다.

이들은 모두 "클래스·함수 정의를 데이터로 읽어야 하는" 문제를 풉니다. 애플리케이션 코드에서는 같은 문제가 드물기 때문에 메타프로그래밍의 이득도 작습니다.

### 타입 힌트와 도구 지원

동적으로 추가한 속성은 타입 검사기가 알 수 없습니다.

```python
class User(Model):
    name: str = ""

# __init_subclass__가 cls.table_name = "users"를 추가해도
# 타입 검사기는 User.table_name을 모를 수 있다.
```

- `ClassVar`·`TYPE_CHECKING` 블록으로 보조 선언을 추가합니다.
- `__getattr__` 기반 동적 속성은 `Protocol`이나 명시적 프로퍼티로 감쌉니다.
- IDE 자동 완성이 중요한 공개 API에는 동적 속성을 노출하지 않습니다.
- 스텁 파일(`.pyi`)로 실제 런타임과 타입을 분리할 수 있습니다.

### 데코레이터 vs 상속 vs 메타클래스

| 기준 | 데코레이터 | `__init_subclass__` | 메타클래스 |
|---|---|---|---|
| 적용 단위 | 개별 클래스 | 상속한 모든 서브클래스 | 메타클래스를 지정한 클래스 |
| 명시성 | 높음 | 중간 | 낮음 |
| 상속 강제 | 없음 | 있음 | 있음 |
| 네임스페이스 제어 | 불가 | 불가 | `__prepare__` 가능 |
| 디버깅 난이도 | 낮음 | 중간 | 높음 |
| 추천 용도 | 등록·표현·캐시 | 플러그인·검증 | 프레임워크 내부 |

### 안전한 메타프로그래밍 규칙

- 부작용은 클래스 생성 시점에 끝냅니다. 인스턴스 생성·메서드 호출마다 마법을 부리지 않습니다.
- 전역 상태를 최소화하고, 등록은 명시적이거나 테스트에서 초기화 가능하게 만듭니다.
- 오류 메시지에 클래스 이름과 원인을 담아 디버깅을 돕습니다.
- `super()`를 일관되게 호출해 다중 상속·믹스인과 공존합니다.
- 문서에 "이 클래스를 상속하면 어떤 일이 일어나는지"를 적습니다.

클래스 생성 시점에 검증을 몰아넣으면 문제를 조기에 발견할 수 있지만, import만 해도 예외가 나 빌드가 깨질 수 있습니다. 등록·검증은 **개발·테스트 단계에서 빠르게 실패하도록** 두고, 운영 환경에서는 플러그인 로딩을 명시적으로 제어하는 편이 안전합니다.

## 실무에서는

**플러그인 등록은 `__init_subclass__`로.** 부모만 상속하면 자동 등록되어 누락이 줄어듭니다. 이름 중복·필수 속성 검증을 정의 시점에 수행합니다.

**데코레이터는 명시적으로.** 등록·캐싱·권한 검사처럼 적용 지점이 보여야 하는 기능은 데코레이터가 낫습니다.

**메타클래스는 프레임워크 내부에.** ORM·직렬화·DI 컨테이너처럼 많은 클래스를 일관되게 다뤄야 하는 라이브러리에서 제한적으로 사용합니다. 애플리케이션 코드에서는 피합니다.

**속성 수집은 단순하게.** `vars`·`__annotations__`·MRO 순회로 대부분 해결됩니다. 복잡한 `__prepare__`는 정말 필요할 때만.

**테스트 격리를 확인합니다.** 전역 레지스트리를 쓰면 테스트마다 초기화합니다. 등록을 명시적으로 만들면 격리가 쉬워집니다.

**흔한 실수**를 정리합니다.

- `__init_subclass__`에서 `super()` 호출을 빠뜨립니다.
- 클래스 데코레이터가 새 클래스를 반환해 `isinstance` 관계를 깹니다.
- 메타클래스와 일반 클래스를 다중 상속해 충돌합니다.
- 자동 등록이 import 순서에 의존하게 만듭니다.
- 동적 속성을 타입 검사기가 알 수 없게 만듭니다.
- 메타클래스로 해결할 필요 없는 문제에 메타클래스를 씁니다.

## 정리

- 클래스는 `type`의 인스턴스이고, `type(name, bases, namespace)`로 동적으로 만들 수 있습니다.
- `__init_subclass__`는 서브클래스 생성 시 등록·검증을 자동화하는 가장 단순한 도구입니다.
- 클래스 데코레이터는 클래스를 명시적으로 변형하며, 적용 지점이 코드에 드러납니다.
- 메타클래스는 클래스 생성 과정 자체를 바꾸고, `__prepare__`로 네임스페이스를 제어합니다.
- 메타프로그래밍은 읽기·디버깅·도구 지원 비용이 크므로, 명시적 함수 → `__init_subclass__` → 데코레이터 → 메타클래스 순으로 검토합니다.

## 다음 강의 예고

다음 모듈 [견고한 코드](/courses/python/05-robust-code/01-exceptions)에서는 예외 설계, 방어적 프로그래밍, 입력 검증, 로깅과 함께 운영에서 견디는 코드를 만드는 법을 다룹니다.

## 더 읽을거리

- [Python — __init_subclass__](https://docs.python.org/3/reference/datamodel.html#object.__init_subclass__)
- [Python — Metaclasses](https://docs.python.org/3/reference/datamodel.html#metaclasses)
- [Python — __prepare__](https://docs.python.org/3/reference/datamodel.html#preparing-the-class-namespace)
- [PEP 487 — Simpler customisation of class creation](https://peps.python.org/pep-0487/)
