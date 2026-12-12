---
title: "클래스 기초: 데이터와 행동을 함께 묶기"
summary: "dict와 함수로 흩어진 데이터를 클래스로 묶는 이유와 방법을 배웁니다. class·__init__·self, 인스턴스 속성과 클래스 속성의 차이, 가변 클래스 속성 함정, 인스턴스/클래스/정적 메서드, 캡슐화 관례, 합성으로 객체를 구성하는 법을 주문·재고 예제로 익힙니다."
duration: 50
level: 초급
tags: [python, class, oop, self, class-attribute, method, composition]
requiresKey: false
objectives:
  - class와 __init__으로 데이터와 행동을 묶은 객체를 만들 수 있다
  - 인스턴스 속성과 클래스 속성의 차이와 가변 클래스 속성 함정을 설명할 수 있다
  - 인스턴스 메서드·클래스 메서드·정적 메서드를 구분해 사용할 수 있다
  - 밑줄 관례와 property로 캡슐화를 표현할 수 있다
  - 상속보다 합성으로 객체를 구성하는 이유를 설명할 수 있다
---

## 왜 필요한가요?

주문 데이터를 dict로 관리한다고 합시다.

```python
order = {"id": "HB-8001", "items": [], "status": "PAID"}
order["items"].append({"sku": "P-100", "qty": 2})
total = sum(i["qty"] * i["price"] for i in order["items"])
```

처음에는 간단하지만, 주문이 늘고 규칙이 생기면 문제가 됩니다. `total` 계산이 코드 곳곳에 흩어지고, 상태 전이 규칙이 여기저기 중복되고, 오타(`"statuss"`)를 컴파일러도 IDE도 잡아 주지 않습니다. **데이터와 그 데이터를 다루는 행동을 한곳에 묶은 것**이 클래스입니다.

이 강의는 클래스의 기본 문법과 함께, 초보자가 자주 밟는 함정(가변 클래스 속성, `self` 누락, 상속 남용)을 정리합니다.

## 핵심 개념 1: class와 __init__

```python
class Order:
    def __init__(self, order_id: str, status: str = "PENDING"):
        self.order_id = order_id
        self.status = status
        self.items: list[dict] = []

    def add_item(self, sku: str, qty: int, price_cents: int) -> None:
        if qty <= 0:
            raise ValueError("수량은 1 이상이어야 합니다")
        self.items.append({"sku": sku, "qty": qty, "price_cents": price_cents})

    def total_cents(self) -> int:
        return sum(i["qty"] * i["price_cents"] for i in self.items)
```

```python
order = Order("HB-8001")
order.add_item("P-100", 2, 8500)
print(order.total_cents())  # 17000
```

- `class`는 객체의 설계도, 인스턴스는 그 설계도로 만든 실제 객체입니다.
- `__init__`은 인스턴스가 만들어질 때 초기화합니다. 반환값은 없습니다.
- `self`는 메서드를 호출한 인스턴스입니다. 파이썬이 자동으로 넘깁니다.
- 인스턴스 속성은 `self.이름`으로 만듭니다. 인스턴스마다 별도 공간입니다.

`__init__`을 생성자라고 부르지만, 엄밀히는 초기화 메서드입니다. 객체 생성은 `__new__`가 담당합니다.

## 핵심 개념 2: 인스턴스 속성 vs 클래스 속성

```python
class Order:
    currency = "KRW"          # 클래스 속성: 모든 인스턴스가 공유
    def __init__(self, order_id):
        self.order_id = order_id  # 인스턴스 속성
```

- 클래스 속성은 클래스에 한 번 저장되고 인스턴스가 공유합니다.
- 인스턴스 속성은 인스턴스마다 따로 저장됩니다.
- 읽을 때는 인스턴스 → 클래스 순으로 찾습니다.
- 인스턴스에서 클래스 속성과 같은 이름에 대입하면 **인스턴스 속성이 새로 생깁니다**(클래스 속성은 그대로).

### 가변 클래스 속성 함정

```python
class Order:
    items = []   # 모든 인스턴스가 같은 리스트를 공유!

a = Order()
b = Order()
a.items.append("P-100")
print(b.items)   # ['P-100']  ← b도 오염
```

가변 기본값은 클래스 속성으로 두면 안 됩니다. `__init__`에서 인스턴스마다 새 리스트를 만듭니다.

```python
class Order:
    def __init__(self):
        self.items = []
```

함수의 가변 기본 인자 함정과 같은 원리입니다.

> [!WARNING]
> `items = []`를 클래스 본문에 두면 모든 주문이 같은 리스트를 공유합니다. 테스트에서는 우연히 통과하다가 운영에서 데이터가 섞이는 대표적인 버그입니다.

## 핵심 개념 3: 메서드의 종류

```python
class Order:
    count = 0

    def __init__(self):
        Order.count += 1
        self.items = []

    def add_item(self, sku):       # 인스턴스 메서드
        self.items.append(sku)

    @classmethod
    def from_dict(cls, data):      # 클래스 메서드
        order = cls()
        order.items = list(data["items"])
        return order

    @staticmethod
    def is_valid_sku(sku):         # 정적 메서드
        return sku.startswith("P-")
```

- **인스턴스 메서드**: 첫 인자 `self`, 인스턴스 상태를 읽고 씁니다.
- **클래스 메서드**: 첫 인자 `cls`, 대체 생성자·클래스 상태에 접근합니다.
- **정적 메서드**: 인스턴스/클래스 상태가 필요 없는 유틸리티. 네임스페이스 정리용입니다.

`@classmethod`는 `from_dict`·`from_json` 같은 **대체 생성자**에 특히 유용합니다. 상속하면 `cls`가 서브클래스가 되어 유연합니다.

## 핵심 개념 4: 캡슐화 관례

파이썬에는 `private` 키워드가 없습니다. 관례로 표현합니다.

- `_name`: 내부용(약한 관례). 외부에서 쓰지 말라는 신호.
- `__name`: 이름 맹글링(name mangling)으로 `_Class__name`이 됩니다. 상속 충돌을 줄이는 용도이지 보안 장치가 아닙니다.
- `property`: 속성처럼 보이지만 getter/setter를 실행합니다.

```python
class Inventory:
    def __init__(self):
        self._qty: dict[str, int] = {}

    @property
    def total(self) -> int:
        return sum(self._qty.values())

    def add(self, sku: str, qty: int) -> None:
        if qty <= 0:
            raise ValueError("qty > 0")
        self._qty[sku] = self._qty.get(sku, 0) + qty
```

- `inv.total`은 메서드가 아니라 속성처럼 읽힙니다.
- setter가 필요하면 `@total.setter`를 추가합니다.
- 계산 비용이 큰 값은 캐시하거나 메서드로 둡니다.

> [!TIP]
> "모든 속성을 private으로 만들고 getter/setter를 붙이는" Java식 습관은 파이썬에서 과합니다. 공개해도 되는 속성은 그냥 두고, **불변식이 필요한 곳에만** property·검증을 씁니다.

## 핵심 개념 5: 합성과 상속

상속은 "is-a" 관계, 합성은 "has-a" 관계입니다.

- `Order`는 `OrderItem`을 **가진다**(합성). `Order`가 `OrderItem`을 상속하는 것은 부자연스럽습니다.
- `PremiumOrder`가 `Order`를 상속하는 것은 "is-a" 관계로 타당할 수 있습니다.
- 상속은 부모의 모든 동작을 물려받으므로, 부모 변경이 자식에 영향을 줍니다.
- 합성은 작은 객체를 조립해 유연하게 바꿀 수 있습니다.

```python
class OrderItem:
    def __init__(self, sku: str, qty: int, price_cents: int):
        self.sku = sku
        self.qty = qty
        self.price_cents = price_cents

    def total_cents(self) -> int:
        return self.qty * self.price_cents

class Order:
    def __init__(self):
        self.items: list[OrderItem] = []

    def total_cents(self) -> int:
        return sum(item.total_cents() for item in self.items)
```

합성을 우선하고, 진짜 is-a 관계·다형성이 필요할 때 상속을 씁니다.

```mermaid
classDiagram
    class Order {
      +str order_id
      +str status
      +list items
      +add_item(sku, qty, price)
      +total_cents()
    }
    class OrderItem {
      +str sku
      +int qty
      +int price_cents
      +total_cents()
    }
    Order "1" o-- "*" OrderItem
```

### self와 인스턴스

`self`는 메서드를 호출한 인스턴스입니다.

```python
order = Order("HB-8001")
order.add_item("P-100", 2, 8500)
# 내부적으로 Order.add_item(order, "P-100", 2, 8500) 와 같다
```

- `self`를 빠뜨리면 `TypeError: add_item() takes 3 positional arguments but 4 were given`이 납니다.
- `self`를 다른 이름으로 써도 동작하지만, 관례를 깨지 않습니다.
- 클래스 메서드의 `cls`, 정적 메서드의 인자 없음과 구분합니다.

### __repr__과 디버깅

```python
class Order:
    def __repr__(self) -> str:
        return f"Order({self.order_id!r}, status={self.status!r}, items={len(self.items)})"
```

- `__repr__`은 개발자용 표현입니다. 디버거·로그·컨테이너 출력에서 보입니다.
- `!r`은 `repr()`을 적용해 문자열을 따옴표로 감쌉니다.
- `__str__`은 사용자용 표현입니다. 없으면 `__repr__`을 씁니다.
- 비밀번호·토큰은 `__repr__`에 넣지 않습니다.

### property 예

```python
class Order:
    def __init__(self):
        self._items = []

    @property
    def total_cents(self) -> int:
        return sum(i.qty * i.price_cents for i in self._items)

    @property
    def is_empty(self) -> bool:
        return not self._items
```

- 계산값을 속성처럼 읽게 합니다.
- `order.total_cents`는 괄호 없이 호출됩니다.
- 매번 계산할지, 캐시할지 결정합니다.
- setter가 필요하면 `@total_cents.setter`를 추가하고 검증합니다.

### 클래스 vs dict

| 기준 | dict | class |
|---|---|---|
| 구조 | 유연, 키 오타 위험 | 고정, IDE 지원 |
| 행동 | 함수로 분리 | 메서드로 함께 |
| 검증 | 호출자 책임 | 생성자·메서드 |
| 성능 | 약간 빠름 | 거의 비슷 |
| 적합 | 임시 데이터·JSON | 도메인 객체·규칙 |

모든 dict를 클래스로 바꿀 필요는 없습니다. JSON 파싱 결과·간단한 설정은 dict가 낫고, 규칙·상태·계산이 붙으면 클래스가 낫습니다.

### 상속 예

```python
class Order:
    def __init__(self, order_id: str):
        self.order_id = order_id

    def total_cents(self) -> int:
        raise NotImplementedError

class PaidOrder(Order):
    def __init__(self, order_id: str, amount_cents: int):
        super().__init__(order_id)
        self.amount_cents = amount_cents

    def total_cents(self) -> int:
        return self.amount_cents
```

- `super().__init__`로 부모 초기화를 호출합니다.
- 부모의 계약(메서드 시그니처)을 지킵니다.
- 자식이 부모의 동작을 깨면 리스코프 치환 원칙 위반입니다.
- 상속이 깊어지면 MRO·초기화 순서가 복잡해집니다.

### 테스트

- 생성자 검증(잘못된 수량·상태)을 테스트합니다.
- 메서드가 불변식을 유지하는지 확인합니다.
- `__repr__`에 민감 정보가 없는지 확인합니다.
- 상속·합성 경계에서 부모/자식 계약을 테스트합니다.
- 클래스 속성 공유 버그를 테스트합니다(두 인스턴스가 독립인지).

### 클래스 설계 체크리스트

| 항목 | 확인 |
|---|---|
| 책임 | 한 문장으로 설명되는가? |
| 불변식 | 생성자·메서드에서 지키는가? |
| 상태 | 공개/비공개가 의도적인가? |
| 메서드 | 상태를 읽고 쓰는가, 유틸리티인가? |
| 관계 | is-a인가 has-a인가? |
| 표현 | `__repr__`이 유용한가? |
| 테스트 | 경계·오류를 테스트했는가? |

### __slots__와 메모리

인스턴스 속성은 기본적으로 `__dict__`에 저장됩니다. 속성이 수백만 개인 객체를 다룰 때는 `__slots__`로 고정된 속성만 허용해 메모리를 줄일 수 있습니다.

```python
class Point:
    __slots__ = ("x", "y")

    def __init__(self, x: int, y: int):
        self.x = x
        self.y = y
```

- `__slots__`에 없는 속성을 추가하면 `AttributeError`가 납니다.
- 인스턴스마다 `__dict__`가 사라져 메모리가 줄어듭니다.
- 상속·다중 상속·약한 참조와 함께 쓸 때 제약이 있습니다.
- 무분별한 도입은 유연성을 잃게 하므로, 프로파일링으로 이득이 확인될 때만 씁니다.

### 네임스페이스와 조회 순서

속성을 읽을 때 파이썬은 대략 다음 순서로 찾습니다.

1. 데이터 디스크립터(property 등)
2. 인스턴스 `__dict__`
3. 클래스와 부모 클래스의 비데이터 속성
4. `__getattr__`(정의된 경우)

이 순서를 알면 "왜 클래스 속성을 바꿨는데 인스턴스에는 반영이 안 되지?" 같은 질문을 스스로 풀 수 있습니다. 인스턴스에 같은 이름을 대입한 순간부터는 인스턴스 속성이 우선하기 때문입니다.

## 실무에서는

**작은 클래스부터.** 데이터와 행동이 함께 움직이는 경계를 찾습니다. 모든 dict를 클래스로 바꾸지 말고, 규칙·상태·계산이 붙는 곳부터 클래스로 만듭니다.

**불변식을 생성자와 메서드에 둡니다.** 수량 > 0, 상태 전이, 합계 일치 같은 규칙을 객체가 스스로 지키게 합니다. 외부에서 속성을 직접 바꾸는 것보다 메서드를 통하게 합니다.

**`__repr__`을 정의합니다.** 디버깅·로그에서 객체가 `<Order object at 0x...>`로 보이면 곤란합니다. `__repr__`은 개발자용, `__str__`은 사용자용입니다.

**dataclass를 검토합니다.** 값 위주의 클래스는 `@dataclass`가 `__init__/__repr__/__eq__`를 만들어 줍니다. 다음 강의에서 자세히 다룹니다.

**흔한 실수**를 정리합니다.

- 가변 클래스 속성을 공유합니다.
- `self`를 빠뜨립니다.
- 모든 것에 상속을 씁니다.
- `__init__`에서 검증하지 않아 잘못된 객체가 생깁니다.
- `__repr__` 없이 디버깅합니다.
- 속성을 public으로 두고 외부에서 마음대로 바꿉니다.

**경계를 테스트합니다.** 클래스는 결국 계약입니다. 생성자가 거부해야 할 입력, 메서드가 유지해야 할 불변식, 두 인스턴스가 독립적인지를 테스트로 고정합니다. 특히 가변 클래스 속성·기본 인자 공유 버그는 테스트가 없으면 운영에서야 드러납니다.

**이름을 서술적으로.** `Order`, `Inventory`, `PaymentGateway`처럼 역할이 드러나는 이름을 씁니다. `Manager`, `Helper`, `Util`은 책임이 불분명하다는 신호입니다. 클래스 이름이 한 문장으로 설명되지 않으면 분리할 시점입니다.

## 정리

- 클래스는 데이터와 행동을 묶고, `__init__`과 `self`로 인스턴스를 초기화합니다.
- 인스턴스 속성은 인스턴스마다, 클래스 속성은 공유됩니다. 가변 클래스 속성은 함정입니다.
- 인스턴스/클래스/정적 메서드는 각각 상태 접근 방식이 다릅니다.
- `_`·`__`·property로 캡슐화를 표현하고, 불변식은 생성자·메서드에서 지킵니다.
- 합성을 우선하고, 진짜 is-a 관계에만 상속을 씁니다.

## 다음 강의 예고

다음 강의 [데이터 모델(던더 메서드)](/courses/python/04-oop-data-model/02-dunder-data-model)에서는 `__repr__`·`__eq__`·`__hash__`·`__len__`·`__getitem__`·`__iter__`로 객체를 파이썬답게 만드는 법을 다룹니다.

## 더 읽을거리

- [Python — Classes](https://docs.python.org/3/tutorial/classes.html)
- [Python — Data model](https://docs.python.org/3/reference/datamodel.html)
- [PEP 8 — Class names](https://peps.python.org/pep-0008/#class-names)
