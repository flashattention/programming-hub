---
title: "Pydantic v2: 모델·검증·직렬화·설정"
summary: "BaseModel과 Field 제약, 중첩 모델과 Literal·Annotated 타입, field/model validator와 computed_field, model_dump·model_validate·TypeAdapter 직렬화, pydantic-settings 환경 설정, v2의 성능 특성과 검증 경계 설계를 배웁니다."
duration: 60
level: 중급
tags: [python, pydantic, validation, serialization, pydantic-settings, type-hints, json-schema]
requiresKey: false
objectives:
  - BaseModel과 Field로 타입·범위·형식 제약을 가진 모델을 정의할 수 있다
  - field_validator와 model_validator로 값 정규화와 교차 필드 규칙을 구현할 수 있다
  - model_dump·model_validate·TypeAdapter로 직렬화와 역직렬화를 수행할 수 있다
  - pydantic-settings로 환경 변수 설정을 검증하고 중첩 설정을 구성할 수 있다
  - 검증 경계와 성능을 고려해 모델을 설계할 수 있다
---

## 왜 필요한가요?

외부에서 들어오는 데이터는 믿을 수 없습니다. HTTP 요청 본문, 환경 변수, CSV 행, 메시지 큐 페이로드에는 빠진 필드, 잘못된 타입, 범위를 벗어난 값이 섞여 있습니다. 이 값을 코드 깊숙한 곳에서 `dict["amount"]`로 꺼내 쓰면 오류는 한참 뒤에, 원인을 찾기 어려운 형태로 터집니다.

Pydantic은 **경계에서 데이터를 검증하고 타입이 보장된 객체로 바꾸는** 도구입니다. 입력을 모델로 검증하면 잘못된 데이터는 입구에서 거부되고, 이후 코드는 안전한 속성에 접근합니다. FastAPI의 요청·응답 모델, 설정 관리, LLM 구조화 출력 등 현업 파이썬에서 폭넓게 쓰입니다.

Pydantic v2는 핵심 검증을 Rust로 구현해 v1보다 빠르고, JSON Schema 생성과 직렬화 API가 정돈되었습니다. 이 강의는 모델을 "데이터 클래스처럼" 쓰는 법이 아니라, **검증 규칙과 직렬화 경계를 설계하는 법**을 다룹니다.

## 핵심 개념 1: BaseModel과 Field

모델은 `BaseModel`을 상속하고 필드를 타입 애너테이션으로 정의합니다.

```python
from pydantic import BaseModel, Field

class OrderItem(BaseModel):
    sku: str = Field(min_length=3, max_length=20)
    qty: int = Field(gt=0, le=100)
    unit_price: int = Field(ge=0)

class Order(BaseModel):
    order_id: str = Field(pattern=r"^HB-\d+$")
    currency: str = "KRW"
    discount: float = Field(default=0.0, ge=0, le=0.5)
    items: list[OrderItem] = Field(min_length=1)
```

| 제약 | 의미 |
|---|---|
| `min_length`/`max_length` | 문자열·리스트 길이 |
| `gt`/`ge`/`lt`/`le` | 수치 범위 |
| `pattern` | 정규식 |
| `default` | 기본값 |
| `default_factory` | 가변 기본값 생성 |
| `alias` | 입출력 이름 |
| `exclude` | 직렬화 제외 |

기본값이 리스트·딕셔너리처럼 가변이면 `default_factory`를 씁니다.

```python
class Cart(BaseModel):
    items: list[str] = Field(default_factory=list)
```

`ConfigDict`로 모델 동작을 정합니다.

```python
from pydantic import ConfigDict

class StrictItem(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, frozen=True)
    sku: str
    qty: int
```

- `extra="forbid"`는 알 수 없는 필드를 오류로 만듭니다. 입력 계약을 엄격히 할 때 유용합니다.
- `str_strip_whitespace=True`는 문자열 앞뒤 공백을 제거합니다.
- `frozen=True`는 인스턴스를 불변에 가깝게 만듭니다.
- `from_attributes=True`는 ORM 객체 속성에서 모델을 만들 때 씁니다.

> [!TIP]
> API 입력 모델은 `extra="forbid"`로, 내부 설정 모델은 `extra="ignore"`로 두는 경우가 많습니다. 외부 입력은 오타를 잡고, 설정은 다른 도구의 환경 변수를 무시해야 하기 때문입니다.

## 핵심 개념 2: 검증 오류와 중첩 구조

검증에 실패하면 `ValidationError`가 발생합니다. 오류에는 위치(`loc`), 타입(`type`), 메시지가 담깁니다.

```python
from pydantic import ValidationError

try:
    Order(order_id="HB-1", items=[{"sku": "AB", "qty": 0, "unit_price": 1000}])
except ValidationError as exc:
    print(exc.error_count())
    for err in exc.errors():
        print(err["loc"], err["type"], err["msg"])
```

오류 메시지를 그대로 사용자에게 보여 주기보다, `loc`과 `type`을 기준으로 필드별 메시지를 만듭니다. 내부 타입 이름을 노출하면 보안·UX에 좋지 않습니다.

중첩 모델은 자동으로 검증됩니다.

```python
order = Order.model_validate(
    {
        "order_id": "HB-100",
        "items": [
            {"sku": "AB-1", "qty": 2, "unit_price": 1000},
            {"sku": "CD-2", "qty": 1, "unit_price": 2500},
        ],
    }
)
print(order.items[0].sku)
```

리스트·딕셔너리·유니온도 검증됩니다. `Literal`은 허용 값을 제한합니다.

```python
from typing import Literal

class Payment(BaseModel):
    method: Literal["card", "transfer", "point"]
    amount: int = Field(gt=0)
```

`Annotated`로 제약을 타입에 붙일 수 있습니다.

```python
from typing import Annotated

PositiveInt = Annotated[int, Field(gt=0)]
Sku = Annotated[str, Field(min_length=3, pattern=r"^[A-Z]{2}-\d+$")]
```

`Annotated` 타입은 재사용하기 좋고, 함수 시그니처에도 그대로 쓸 수 있습니다.

> [!WARNING]
> Pydantic은 기본적으로 일부 타입 변환을 시도합니다. `"123"`을 `int`로 바꾸는 식입니다. 엄격한 입력이 필요하면 `ConfigDict(strict=True)`나 `StrictInt`를 검토합니다. 다만 HTTP JSON은 숫자와 문자열이 섞이기 쉬우므로, 느슨한 변환이 편할 때도 많습니다.

## 핵심 개념 3: validator와 computed_field

값을 정규화하려면 `field_validator`를 씁니다.

```python
from pydantic import field_validator

class Item(BaseModel):
    sku: str

    @field_validator("sku")
    @classmethod
    def normalize_sku(cls, value: str) -> str:
        value = value.strip().upper()
        if not value.startswith("HB-"):
            raise ValueError("SKU는 HB-로 시작해야 합니다")
        return value
```

`mode="before"`는 원본 값을 받아 변환하고, 기본 `mode="after"`는 타입 검증 후 값을 받습니다. 여러 필드를 함께 검증하려면 `model_validator`를 씁니다.

```python
from pydantic import model_validator

class Order(BaseModel):
    discount: float = 0.0
    items: list[Item]

    @model_validator(mode="after")
    def check_duplicates(self) -> "Order":
        skus = [item.sku for item in self.items]
        if len(skus) != len(set(skus)):
            raise ValueError("중복 SKU가 있습니다")
        return self
```

계산 값은 `computed_field`로 노출합니다.

```python
from pydantic import computed_field

class PricedOrder(BaseModel):
    qty: int
    unit_price: int
    discount: float = 0.0

    @computed_field
    @property
    def total(self) -> float:
        return round(self.qty * self.unit_price * (1 - self.discount), 2)
```

계산 필드는 `model_dump()`에 포함됩니다. 입력에서는 무시되므로, 역직렬화할 때 계산 값이 들어와도 검증 대상이 아닙니다.

태그된 유니온은 입력 형태가 여러 개일 때 유용합니다.

```python
from typing import Annotated, Literal
from pydantic import Discriminator, Tag

class CardPayment(BaseModel):
    method: Literal["card"]
    card_token: str

class TransferPayment(BaseModel):
    method: Literal["transfer"]
    bank: str

Payment = Annotated[CardPayment | TransferPayment, Discriminator("method")]
```

`Discriminator`는 `method` 값으로 어떤 모델을 검증할지 고릅니다. 오류 메시지가 명확해지고, 유니온 순서에 의존하지 않습니다.

## 핵심 개념 4: 직렬화와 역직렬화

`model_dump()`는 dict, `model_dump_json()`은 JSON 문자열을 만듭니다.

```python
order = Order.model_validate({...})
data = order.model_dump()
json_text = order.model_dump_json(exclude_none=True, indent=2)
restored = Order.model_validate_json(json_text)
```

| 옵션 | 의미 |
|---|---|
| `exclude_none=True` | `None` 필드 제외 |
| `exclude_unset=True` | 명시되지 않은 필드 제외 |
| `by_alias=True` | alias 이름 사용 |
| `mode="json"` | JSON 호환 타입으로 변환 |
| `include`/`exclude` | 필드 선택 |

`model_validate`는 dict·객체를, `model_validate_json`은 JSON 문자열을 받습니다. `TypeAdapter`는 모델이 아닌 타입을 검증할 때 씁니다.

```python
from pydantic import TypeAdapter

tags = TypeAdapter(list[str]).validate_python(["a", "b"])
print(tags)
```

JSON Schema는 API 문서·코드 생성에 유용합니다.

```python
print(Order.model_json_schema())
```

스키마는 버전에 따라 바뀔 수 있으므로, 외부에 공개하는 스키마는 버전을 붙여 관리합니다.

> [!NOTE]
> `model_dump()`의 결과는 항상 JSON 직렬화 가능한 값이 아닙니다. `datetime`·`Decimal`·커스텀 타입은 `mode="json"`을 쓰거나 별도 인코더를 둡니다.

## 핵심 개념 5: 설정 관리

`pydantic-settings`는 환경 변수를 모델로 검증합니다.

```python
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SHOP_", env_nested_delimiter="__", extra="ignore")

    api_url: str = "http://127.0.0.1:8000"
    timeout: float = Field(default=5.0, gt=0)
    debug: bool = False
    token: SecretStr | None = None
```

`SHOP_TIMEOUT=2.5`는 `timeout`으로, `SHOP_TOKEN`은 `token`으로 매핑됩니다. `SecretStr`는 repr·로그에서 값을 가립니다.

설정 우선순위는 보통 **생성자 인자 > 환경 변수 > .env > 기본값**입니다. 테스트에서는 환경 변수를 임시로 설정하고 원복합니다.

```python
settings = Settings(timeout=1.5)
print(settings.model_dump(mode="json"))
```

설정 검증은 프로그램 시작 시점에 끝냅니다. 잘못된 설정으로 오래 실행하다가 첫 요청에서 실패하는 것보다, 시작하자마자 명확한 오류로 죽는 편이 낫습니다.

> [!CAUTION]
> 비밀값을 `str`로 받으면 로그·예외 메시지에 노출될 수 있습니다. `SecretStr`를 쓰고, `.get_secret_value()` 호출 지점을 최소화합니다.

## 핵심 개념 6: 성능과 검증 경계

Pydantic v2의 검증기는 Rust로 구현되어 빠르지만, 모든 경계에서 모델을 반복 생성하면 비용이 쌓입니다.

- 요청마다 한 번 검증하고, 내부 함수는 검증된 모델을 받습니다.
- 같은 데이터를 여러 번 `model_validate`하지 않습니다.
- 대량 배치는 `TypeAdapter(list[Model]).validate_python(rows)`로 한 번에 검증합니다.
- 성능이 중요한 내부 루프에서는 이미 검증된 값에 `model_construct()`를 쓸 수 있지만, 검증을 생략하므로 신뢰 경계를 넘지 않도록 합니다.
- `model_dump()`를 반복하기보다 필요한 필드만 꺼냅니다.
- `frozen=True`는 불변성을 주지만, 변경이 잦은 객체에는 부적합합니다.

```python
from pydantic import TypeAdapter

rows = [{"sku": "HB-1", "qty": 2, "unit_price": 1000} for _ in range(1000)]
items = TypeAdapter(list[Item]).validate_python(rows)
print(len(items))
```

검증은 **신뢰 경계**에 둡니다.

```mermaid
flowchart LR
    A["HTTP/CSV/환경 변수"] --> B["Pydantic 검증"]
    B -->|"성공"| C["도메인 로직"]
    B -->|"실패"| D["4xx/설정 오류"]
    C --> E["직렬화"]
    E --> F["응답·저장"]
    C -.->|"내부 호출"| C
```

내부 함수까지 매번 검증하면 중복입니다. 반면 라이브러리 공개 API처럼 외부인이 호출하는 경계는 검증을 유지합니다.

## 실무에서는

**입력·출력 모델을 분리합니다.** 요청 모델에는 비밀번호를 받고, 응답 모델에는 포함하지 않습니다. `response_model`로 노출 필드를 제한합니다.

**오류를 사용자 친화적으로 바꿉니다.** `loc`을 필드 이름으로 매핑하고, 내부 타입·경로를 숨깁니다. 필드별 첫 오류만 보여 주는 정책도 흔합니다.

**스키마를 버전 관리합니다.** 외부 API 스키마가 바뀌면 클라이언트가 깨집니다. 필드 추가는 호환되지만, 삭제·타입 변경은 버전을 올립니다.

**설정과 도메인 모델을 분리합니다.** `BaseSettings`는 환경에 의존하고, 도메인 모델은 비즈니스 규칙에 집중합니다. 설정 모델을 도메인 로직에 그대로 넘기지 않습니다.

**ORM 객체와 분리합니다.** `from_attributes=True`로 ORM 객체를 검증할 수 있지만, ORM 모델을 그대로 응답에 쓰지 말고 응답 모델로 변환합니다.

**직렬화 경계를 정합니다.** `datetime`은 ISO 8601, `Decimal`은 문자열, `Enum`은 값으로 표현하는 등 규칙을 정합니다.

흔한 실수는 다음과 같습니다.

- 검증 없이 `dict`를 깊숙한 곳까지 전달합니다.
- `extra="ignore"`로 오타 필드를 조용히 버립니다.
- `model_construct`를 신뢰 경계에서 사용합니다.
- 비밀값을 `str`로 받아 로그에 남깁니다.
- 검증 오류 메시지를 그대로 사용자에게 노출합니다.
- 계산 필드를 입력 필드로 착각합니다.

## 정리

- BaseModel과 Field로 타입·범위·형식 제약을 정의합니다.
- 중첩 모델·Literal·Annotated·Discriminator로 복잡한 입력을 표현합니다.
- field_validator는 값 정규화, model_validator는 교차 필드 규칙, computed_field는 파생 값을 담당합니다.
- model_dump·model_validate·TypeAdapter로 직렬화·역직렬화하며 옵션으로 노출 필드를 제어합니다.
- 검증은 신뢰 경계에 두고, 내부에서는 중복 검증을 피합니다.

▶ 오른쪽 IDE의 `examples/01_models.py`를 실행해 보세요. `examples/02_validators.py`는 정규화·교차 검증·계산 필드를, `examples/03_settings_perf.py`는 설정과 일괄 검증을 보여 줍니다.

## 다음 강의 예고

다음 강의 [미니 프로젝트: 데이터 파이프라인](/courses/python/09-data-libraries/06-data-pipeline-project)에서는 수집·검증·변환·리포트를 하나의 파이프라인으로 묶습니다. Pydantic 검증, pandas/Polars 변환, 품질 지표, 원자적 출력을 종합합니다.

## 더 읽을거리

- [Pydantic — Models](https://docs.pydantic.dev/latest/concepts/models/)
- [Pydantic — Validators](https://docs.pydantic.dev/latest/concepts/validators/)
- [Pydantic — Serialization](https://docs.pydantic.dev/latest/concepts/serialization/)
- [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
- [Pydantic — Performance](https://docs.pydantic.dev/latest/concepts/performance/)
