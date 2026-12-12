---
title: "클래스·dataclass·타입 힌트"
summary: "주문과 배송 건을 dict 대신 클래스로 모델링해 '무엇이 있어야 하는지'를 코드에 새깁니다. dataclass 로 짧게 도메인 모델을 만들고, 타입 힌트와 Optional 로 의도를 드러내 타입 검사기가 실행 전에 버그를 찾게 하며, pydantic 으로 기사 앱이 보내는 외부 입력을 경계에서 검증합니다."
duration: 55
level: 초급
tags: [python, class, dataclass, 타입힌트, Optional, pydantic, 도메인모델링]
requiresKey: false
objectives:
  - 클래스·인스턴스·메서드·self 의 관계를 설명하고, 업무 개념을 클래스로 표현할 수 있다
  - dataclass 로 필드·기본값(default_factory)·property·메서드를 갖춘 도메인 모델을 만들 수 있다
  - str | None, Literal, StrEnum 같은 타입 힌트로 의도를 드러내고, mypy 의 오류 메시지를 읽을 수 있다
  - 상태 전이 같은 업무 규칙을 모델의 메서드 안에 두어 잘못된 상태를 막을 수 있다
  - pydantic BaseModel 로 외부 JSON 을 검증하고 ValidationError 를 처리할 수 있다
---

## 왜 필요한가요?

지난 강의까지 주문 한 건은 dict 였습니다. 가볍고 편하지만, 코드가 몇 백 줄을 넘어가면 이런 일이 생깁니다.

```python
shipment["evnets"].append(event)    # 오타 — KeyError 는 그나마 낫다
shipment["evnets"] = [event]        # 이건 오류 없이 유령 키를 하나 만든다
```

더 큰 문제는 **"배송 건에는 무엇이 있어야 하는가"가 코드 어디에도 적혀 있지 않다는 것**입니다. 새로 합류한 동료는 dict 를 만드는 곳을 찾아다니며 키 목록을 추측해야 합니다. "배송 완료된 건이 다시 '배송 중'이 될 수 있는가" 같은 규칙은 코드 여기저기에 흩어진 if 문 속에 숨어 있습니다.

한빛물류의 핵심 문제는 "지금 이 주문이 어디에 있는가"에 답하는 데 수십 분이 걸린다는 것이었습니다. 그 질문에 답하려면 먼저 **배송 건(Shipment)** 이 무엇이고, 어떤 **상태**를 거치며, 어떤 상태 변화는 **불가능한지**를 정확히 정의해야 합니다. 이것이 **도메인 모델링(domain modeling)** 이고, Python 에서는 클래스로 합니다.

이번 강의에서는 세 가지 도구를 씁니다.

| 도구 | 역할 |
|---|---|
| `dataclass` | 우리 코드 **안**의 도메인 모델. 필드를 선언하면 나머지를 만들어 준다 |
| 타입 힌트 | 의도를 코드에 적어 두고, 타입 검사기가 실행 **전에** 버그를 찾게 한다 |
| `pydantic` | 바깥에서 **들어오는** 데이터(API, 기사 앱, 설정 파일)의 검문소 |

## 핵심 개념 1: 클래스 — 데이터와 동작을 한 묶음으로

**클래스(class)** 는 "이런 모양의 것"을 정의하는 설계도이고, 그 설계도로 만든 하나하나가 **인스턴스(instance, 객체)** 입니다. "배송 건"이 클래스라면 HB-3002 배송 건은 인스턴스입니다.

```python
class Shipment:
    def __init__(self, order_id: str, shipper: str, region: str):
        self.order_id = order_id
        self.shipper = shipper
        self.region = region
        self.events: list[str] = []

    def add(self, status: str) -> None:
        self.events.append(status)

    def current(self) -> str | None:
        return self.events[-1] if self.events else None

s = Shipment("HB-3002", "바다수산", "부산")   # 인스턴스 만들기 → __init__ 이 호출된다
s.add("RECEIVED")                              # 메서드 호출
s.current()                                    # 'RECEIVED'
```

- `__init__` 은 인스턴스를 만들 때 자동으로 호출되는 초기화 메서드입니다.
- `self` 는 "지금 다루고 있는 바로 그 인스턴스"입니다. `s.add("RECEIVED")` 를 호출하면 Python 이 `Shipment.add(s, "RECEIVED")` 처럼 `s` 를 `self` 자리에 넣어 줍니다. 그래서 메서드의 첫 매개변수는 항상 `self` 입니다.
- `self.order_id = ...` 로 붙인 값을 **속성(attribute)** 이라고 합니다. dict 의 키에 해당하지만, `s["order_id"]` 대신 `s.order_id` 로 읽습니다.
- **메서드(method)** 는 클래스 안에 정의한 함수입니다. 데이터(`events`)와 그 데이터를 다루는 규칙(`add`, `current`)이 한곳에 모입니다.

그런데 이 일반 클래스에는 불편한 점이 있습니다. `print(s)` 를 하면 `<__main__.Shipment object at 0x7ad0…>` 처럼 내용이 보이지 않고, 같은 값으로 만든 두 인스턴스를 `==` 로 비교하면 `False` 가 나옵니다. 필드가 열 개라면 `__init__` 에 `self.x = x` 를 열 줄 써야 합니다.

## 핵심 개념 2: dataclass — 필드만 적으면 나머지는 만들어 준다

표준 라이브러리의 `@dataclass` **데코레이터(decorator)** 를 클래스 위에 붙이면, 필드 선언을 보고 `__init__`, `__repr__`(출력 모양), `__eq__`(값 비교)를 자동으로 만들어 줍니다.

```python
from dataclasses import dataclass, field

@dataclass
class Event:
    status: str
    ts: str
    reason: str | None = None          # 기본값이 있는 필드는 뒤에

@dataclass
class Shipment:
    order_id: str
    shipper: str
    region: str
    events: list[Event] = field(default_factory=list)

s = Shipment("HB-3002", "바다수산", "부산")
print(s)   # Shipment(order_id='HB-3002', shipper='바다수산', region='부산', events=[])
```

이제 배송 건에 무엇이 있어야 하는지가 클래스 정의 네 줄에 그대로 보입니다. 필수 필드를 빠뜨리면 만드는 순간 `TypeError: missing 1 required positional argument: 'region'` 이 납니다. 읽을 때 오타를 내면 `AttributeError: 'Shipment' object has no attribute 'evnets'` 가 납니다. 조용히 넘어가던 실수가 **즉시 드러나는 실수**로 바뀝니다.

> [!WARNING]
> **`events: list[Event] = []` 라고 쓰면 안 됩니다.** 2강의 가변 기본값 함정과 같은 문제로, 모든 배송 건이 하나의 리스트를 공유하게 됩니다. dataclass 는 이 실수를 막으려고 아예 `ValueError: mutable default <class 'list'> for field events is not allowed` 를 냅니다. 리스트·dict 기본값은 `field(default_factory=list)` 처럼 "부를 때마다 새로 만드는 함수"를 넘깁니다.

### property 와 메서드: 규칙을 모델 안에

"현재 상태"는 따로 저장하는 값이 아니라 이벤트 목록에서 **계산되는** 값입니다. 저장해 두면 이벤트를 추가할 때마다 함께 갱신해야 하고, 한 번 잊으면 둘이 어긋납니다. 계산되는 값은 `@property` 로 만듭니다. 메서드지만 괄호 없이 속성처럼 읽힙니다.

```python
@dataclass
class Shipment:
    ...
    @property
    def current_status(self) -> str | None:
        return self.events[-1].status if self.events else None

    def is_exception(self) -> bool:
        return self.current_status in {"FAILED", "RETURNED"}

s.current_status      # 괄호 없음
s.is_exception()      # 일반 메서드는 괄호
```

가장 중요한 업무 규칙은 **상태 전이(state transition)** 입니다. 한빛물류의 배송 상태는 정해진 순서로만 움직입니다.

```mermaid
stateDiagram-v2
    [*] --> RECEIVED
    RECEIVED --> PICKED
    PICKED --> SHIPPED
    SHIPPED --> OUT_FOR_DELIVERY
    OUT_FOR_DELIVERY --> DELIVERED
    OUT_FOR_DELIVERY --> FAILED
    FAILED --> OUT_FOR_DELIVERY: 재배송
    FAILED --> RETURNED: 반송
    DELIVERED --> [*]
    RETURNED --> [*]
```

이 규칙을 dict 로 적어 두고, 이벤트를 추가하는 **유일한 입구**인 `add_event` 메서드에서 검사합니다.

```python
ALLOWED = {None: {"RECEIVED"}, "RECEIVED": {"PICKED"}, ..., "DELIVERED": set()}

def add_event(self, event: Event) -> None:
    if event.status not in ALLOWED[self.current_status]:
        raise ValueError(f"{self.order_id}: {self.current_status} → {event.status} 전이 불가")
    self.events.append(event)
```

이렇게 하면 "배송 완료된 건이 다시 배송 중이 되는" 데이터는 **애초에 만들어질 수 없습니다.** 규칙이 코드 곳곳의 if 문이 아니라 모델 한곳에 있으므로, 규칙이 바뀌면 `ALLOWED` 한 줄만 고치면 됩니다. 이처럼 "잘못된 상태를 표현할 수 없게 만든다"는 생각이 도메인 모델링의 핵심입니다.

> [!NOTE]
> 현실의 이벤트는 순서대로 도착하지 않습니다. 기사 앱이 통신 음영 지역에서 이벤트를 모아 두었다가 한꺼번에 보내면, 08:20 의 FAILED 보다 07:40 의 OUT_FOR_DELIVERY 가 늦게 도착할 수 있습니다. 예제 1 은 이 경우를 보여 주려고 `current_status` 를 "마지막에 추가된 것"이 아니라 "ts 가 가장 늦은 것"으로 계산합니다. 어느 쪽이 맞는지는 데이터가 어떻게 들어오는지에 달려 있고, 현장에서 확인해야 할 질문입니다.

`@dataclass(frozen=True)` 로 만들면 만든 뒤에 값을 바꿀 수 없습니다. 창고 코드처럼 바뀌면 안 되는 값에 쓰고, 덤으로 dict 의 키나 set 의 원소로 쓸 수 있게 됩니다. 다시 dict 로 바꿔 JSON 으로 저장할 때는 `dataclasses.asdict(s)` 를 씁니다.

▶ 오른쪽 IDE의 `examples/01_dataclass_model.py` 를 실행해 보세요. 1번 구역의 dict 는 오타를 유령 키로 받아들이지만, 4번 구역의 dataclass 는 같은 오타를 `AttributeError` 로 알려 줍니다. 3번 구역에서 늦게 도착한 이벤트가 있어도 현재 상태가 ts 기준으로 계산되는 것도 확인하세요. 클래스를 더 깊게 보려면 [클래스 기초](/courses/python/04-oop-data-model/01-classes) 와 [dataclass·Enum·NamedTuple](/courses/python/04-oop-data-model/04-dataclasses-enum) 을 참고하세요.

## 핵심 개념 3: 타입 힌트 — 의도를 적고, 도구가 검사하게

지금까지 `def f(text: str) -> int:` 처럼 써 온 것이 **타입 힌트**입니다. 먼저 꼭 알아야 할 사실은, **Python 은 실행할 때 타입 힌트를 검사하지 않는다**는 것입니다. `fee_for(weight_kg: float)` 에 문자열을 넘겨도 그 줄에서 막지 않고, 안에서 비교하다가 `TypeError` 가 날 때에야 알게 됩니다.

그럼 왜 쓸까요? 세 가지 이유가 있습니다.

1. **읽는 사람에게**: 함수 시그니처만 보고 무엇을 넣고 무엇을 받는지 압니다.
2. **편집기에게**: `s.` 를 치면 `order_id`, `events` 가 자동 완성되고, 없는 속성에는 빨간 줄이 그어집니다.
3. **타입 검사기에게**: `mypy`, `pyright` 같은 도구가 코드를 **실행하지 않고** 읽어서 타입이 맞지 않는 곳을 찾습니다.

| 힌트 | 뜻 |
|---|---|
| `int`, `str`, `float`, `bool` | 기본 타입 |
| `list[str]`, `dict[str, int]`, `set[str]`, `tuple[str, int]` | 원소 타입까지 적은 컬렉션 |
| `str \| None` | 문자열이거나 None (예전 표기: `Optional[str]`) |
| `Literal["서울", "부산"]` | 이 값들 중 하나만 |
| `Shipment` | 우리가 만든 클래스도 타입이다 |

### Optional: "없을 수도 있다"를 타입에 적기

`find_driver(order_id) -> str | None` 은 "배정된 기사가 없으면 None 을 돌려준다"는 약속입니다. 이 약속을 적어 두면, 결과를 받아 곧바로 `.upper()` 를 부르는 코드에 타입 검사기가 경고합니다. **"None 일 수 있는 값을 None 검사 없이 쓰는 실수"는 현장 버그의 가장 흔한 원인 중 하나**이고, 이것을 실행 전에 잡아 주는 것이 타입 힌트의 가장 큰 효용입니다.

### 허용된 값만: Literal 과 StrEnum

배송 상태처럼 정해진 값만 와야 하는 곳에는 `Literal` 이나 `StrEnum` 을 씁니다.

```python
from enum import StrEnum

class Status(StrEnum):
    RECEIVED = "RECEIVED"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"

Status("FAILED")        # <Status.FAILED: 'FAILED'>
Status("DELIVERD")      # ValueError: 'DELIVERD' is not a valid Status
Status.FAILED == "FAILED"   # True — 문자열과 비교 가능
```

`StrEnum` 은 실행 중에도 잘못된 값을 막아 주고 문자열처럼 쓸 수 있어, 외부 시스템과 문자열을 주고받는 현장 코드에 잘 맞습니다.

▶ 오른쪽 IDE의 `examples/02_type_hints.py` 를 실행해 보세요. 4번 구역에서 한 번도 실행하지 않은 코드의 버그 세 개(오타, None 가능성, 금액을 문자열로 넘김)를 mypy 가 줄 번호와 함께 찾아냅니다. 오류 메시지의 `maybe "amount"?` 같은 제안까지 읽어 보세요. 제네릭이나 Protocol 같은 고급 주제는 [타입 힌트](/courses/python/05-robust-code/02-type-hints) 에서 다룹니다.

> [!TIP]
> 고객 리포에 타입 힌트가 하나도 없다고 한 번에 전부 붙일 필요는 없습니다. **내가 새로 만들거나 고치는 함수의 시그니처부터** 붙이고, 특히 `| None` 이 돌아오는 함수부터 표시하면 효과가 가장 큽니다.

## 핵심 개념 4: pydantic — 바깥에서 들어오는 데이터의 검문소

dataclass 와 타입 힌트는 **우리가 쓴 코드**가 서로 약속을 지키는지를 봅니다. 하지만 기사 앱이 보내는 JSON, 고객 API 의 응답, 화주가 올린 파일은 우리가 쓴 코드가 아닙니다. 그 데이터는 무엇이든 될 수 있습니다. `driver_id` 가 `"D7"` 일 수도, 상태가 `"DELIVERD"` 일 수도, 필드가 통째로 빠져 있을 수도 있습니다.

**pydantic** 은 클래스 선언을 보고 들어오는 데이터를 **실행 중에** 검증하는 라이브러리입니다. FastAPI 를 비롯한 Python 웹·LLM 생태계의 사실상 표준이고, 이 코스의 API 모듈과 LLM 모듈에서도 계속 씁니다. 여기서는 맛만 봅니다.

```python
from typing import Literal
from pydantic import BaseModel, Field, ValidationError, model_validator

class DriverUpdate(BaseModel):
    order_id: str = Field(pattern=r"^HB-\d{4,}$")
    driver_id: str = Field(pattern=r"^D\d{2}$")
    status: Literal["PICKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED", "FAILED", "RETURNED"]
    ts: str
    reason: str | None = None

    @model_validator(mode="after")
    def failed_needs_reason(self) -> "DriverUpdate":
        if self.status == "FAILED" and not self.reason:
            raise ValueError("FAILED 에는 reason 이 필요합니다")
        return self

update = DriverUpdate.model_validate(payload)        # dict → 검증된 객체 (실패하면 ValidationError)
update = DriverUpdate.model_validate_json(raw_text)  # JSON 텍스트 → 검증된 객체
update.model_dump()                                  # 다시 dict 로
```

- `Field(pattern=...)` 은 정규식으로 형식을 검사합니다. `^HB-\d{4,}$` 는 "처음부터 끝까지, HB- 다음에 숫자(`\d`)가 4개 이상(`{4,}`)"이라는 뜻입니다. 터미널 강의의 grep 정규식과 같은 문법입니다.
- `Literal[...]` 은 허용 목록 밖의 값을 거부합니다.
- `@model_validator(mode="after")` 는 필드 각각의 검사가 끝난 뒤 **여러 필드에 걸친 규칙**(FAILED 면 reason 필수)을 검사합니다.
- 검증에 실패하면 `ValidationError` 가 나고, `e.errors()` 에 **어느 필드가 왜 틀렸는지가 전부** 담겨 있습니다. 첫 번째 오류에서 멈추지 않고 한 번에 다 알려 줍니다.

pydantic 은 기본적으로 너그러운(lax) 모드라 `"12.5"` 같은 문자열 숫자를 `float` 로 바꿔 줍니다. 편리하지만, 바꿔 주지 말아야 할 값까지 바꾸는지는 확인해야 합니다. 엄격하게 하려면 `strict` 설정을 씁니다. 자세한 것은 [Pydantic v2](/courses/python/09-data-libraries/05-pydantic) 에서 다룹니다.

```mermaid
flowchart LR
    APP["기사 앱 JSON"] --> V{"pydantic<br/>DriverUpdate"}
    V -->|ValidationError| E["오류 목록<br/>(어느 필드가 왜)"]
    V -->|통과| M["dataclass<br/>Shipment.add_event"]
    M -->|전이 불가 ValueError| E
    M -->|통과| OK["상태 반영"]
```

검증을 두 겹으로 하는 이유가 보입니다. pydantic 은 **형식**(주문번호 모양, 허용 상태값, 필수 필드)을, 도메인 모델은 **업무 규칙**(지금 상태에서 그 상태로 갈 수 있는가)을 검사합니다. 형식 검사는 데이터 한 건만 보면 되지만, 전이 규칙은 그 배송 건의 이력을 알아야 하기 때문입니다.

▶ 오른쪽 IDE의 `examples/03_pydantic_taste.py` 를 실행해 보세요. 3번 구역에서 잘못된 입력 네 가지가 각각 어느 필드에서 어떤 메시지로 거부되는지, 특히 두 번째 입력에서 세 필드의 오류를 한 번에 알려 주는 것을 확인하세요.

## 실무에서는

**dict 에서 시작하고, 아플 때 클래스로 옮깁니다.** 처음 데이터를 탐색할 때는 dict 가 빠릅니다. 같은 dict 모양이 세 군데 이상에서 쓰이거나, 키 오타 버그를 한 번 겪었거나, 지켜야 할 규칙이 생기면 그때 dataclass 로 옮깁니다. 처음부터 클래스 계층을 설계하느라 하루를 쓰는 것은 현장에서 가장 흔한 과잉 설계입니다.

**경계에서 검증하고, 안쪽은 믿습니다.** 외부 데이터는 들어오는 지점(API 핸들러, 파일 로더) 한 곳에서 pydantic 으로 검증하고, 그 뒤의 코드는 검증된 객체만 다룹니다. 모든 함수에서 "혹시 None 이면? 혹시 문자열이면?"을 반복 검사하는 코드는 읽기 어렵고, 결국 어딘가 빠뜨립니다.

**모델의 이름은 고객의 말로 짓습니다.** 한빛물류 운영팀이 "출고"라고 부르는 것을 코드에서 `Dispatch` 라고 부르면, 회의 때마다 통역이 필요합니다. 고객이 쓰는 용어(배송 건, 화주, 반송)를 그대로 모델 이름과 상태값에 쓰면 고객과 코드를 같이 볼 수 있습니다. 이 생각은 6모듈의 [엔티티 해석과 온톨로지](/courses/fde/06-data-pipelines-ontology/04-entity-resolution-ontology) 로 이어집니다.

**상태 전이표는 고객과 함께 그립니다.** 위의 상태 다이어그램을 화이트보드에 그려 운영팀장에게 보여 주면 "FAILED 에서 바로 RETURNED 로 가는 경우도 있어요", "주소불명은 화주 확인 대기라는 상태가 따로 필요해요" 같은 이야기가 나옵니다. 코드로 짜기 전에 그림으로 확인하는 것이 가장 싼 검증입니다.

**타입 검사는 CI 에 넣습니다.** 내 컴퓨터에서만 mypy 를 돌리면 곧 아무도 돌리지 않습니다. 6강의 테스트와 함께 PR 마다 자동으로 돌게 하는 방법은 [CI/CD](/courses/fde/08-deploy-operate/03-ci-cd) 에서 다룹니다.

## 실습 과제

`exercise.py` 에서 배송 건 모델과 기사 앱 업데이트 처리기를 완성합니다.

1. `ShipmentEvent` — status, ts, reason(기본 None) 을 가진 dataclass
2. `Shipment` — `events` 기본값은 `field(default_factory=list)`, `current_status` property, 전이 규칙을 검사하는 `add_event`, `is_exception`
3. `DriverUpdate` — 주문번호·기사 ID 형식, 허용 상태, "FAILED 면 reason 필수" 를 검사하는 pydantic 모델
4. `apply_updates` — 업데이트 목록을 검증·반영하고, 실패는 멈추지 않고 `"위치: 이유"` 문자열 목록으로 모으기

자가 채점은 정상 흐름, 재배송·반송 흐름, 잘못된 전이, 형식이 틀린 입력 여덟 가지, 알 수 없는 주문을 모두 검사합니다. 거부된 업데이트가 모델에 반영되지 않았는지도 확인합니다.

## 정리

- 클래스는 설계도, 인스턴스는 그 설계도로 만든 하나하나입니다. `self` 는 지금 다루는 인스턴스입니다.
- `@dataclass` 는 필드 선언으로 `__init__`·`__repr__`·`__eq__` 를 만들어 줍니다. 가변 기본값은 `field(default_factory=list)` 입니다.
- 계산되는 값은 `@property` 로, 업무 규칙(상태 전이)은 데이터를 바꾸는 유일한 입구인 메서드 안에 둡니다.
- 타입 힌트는 실행 중에 강제되지 않습니다. 읽는 사람·편집기·타입 검사기(mypy)를 위한 것이고, 특히 `str | None` 이 None 관련 버그를 실행 전에 막아 줍니다.
- `Literal` 과 `StrEnum` 으로 허용된 값만 받습니다.
- 외부 데이터는 경계에서 pydantic 으로 검증합니다. `model_validate`, `ValidationError.errors()`, `Field(pattern=...)`, `model_validator`.
- pydantic 은 형식을, 도메인 모델은 업무 규칙을 검사합니다.

## 다음 강의 예고

과제 파일이 점점 길어지고 있습니다. 모델, 검증, 로더, 보고서가 한 파일에 섞여 있으면 고치기 어렵고, 고객 서버에 설치하려면 "pydantic 몇 버전이 필요한가"도 알려 줘야 합니다. 다음 강의 [모듈·패키지·환경](/courses/fde/03-python-fast-track/05-packages-uv) 에서는 코드를 모듈과 패키지로 나누고, import 가 파일을 찾는 원리를 이해하고, uv 와 pyproject.toml 로 가상환경과 의존성을 고정해 "내 컴퓨터에서는 되는데요"를 없애는 법을 배웁니다.
