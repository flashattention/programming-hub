---
title: "테스트 가능한 서비스 설계"
summary: "도메인·응용·인프라·표현 계층을 나누고 Protocol 포트와 의존성 역전으로 프레임워크와 DB를 교체 가능하게 만듭니다. 도메인 오류 매핑, 설정, 구조화 로깅, 트랜잭션 경계까지 정리합니다."
duration: 65
level: 고급
tags: [python, architecture, fastapi, dependency-injection, logging, testing]
requiresKey: false
objectives:
  - 계층별 책임을 구분하고 의존성 방향을 설명할 수 있다
  - Protocol 포트와 어댑터로 저장소를 교체 가능하게 만들 수 있다
  - 도메인 오류를 표현 계층의 상태 코드로 일관되게 매핑할 수 있다
  - pydantic-settings로 설정을 검증하고 비밀 값을 로그에서 숨길 수 있다
  - 구조화 로그와 상관 ID로 요청 흐름을 추적할 수 있다
---

## 왜 필요한가요?

처음 만든 API는 잘 동작합니다. 그런데 기능이 늘면서 경로 함수 안에 검증, 재고 확인, 할인 계산, DB 저장, 이메일 발송이 모두 들어갑니다. 테스트하려면 FastAPI 앱과 실제 DB가 필요하고, 할인 규칙을 바꾸려면 HTTP 코드를 열어야 합니다. DB를 바꾸면 비즈니스 로직까지 흔들립니다.

이런 코드는 **우연히 동작하는 코드**입니다. 요구사항이 바뀌었을 때 어디를 고쳐야 하는지 알기 어렵고, 테스트는 느리고 불안정합니다. 해결은 프레임워크를 버리는 것이 아니라 **경계를 긋는 것**입니다.

- 도메인은 할인·재고 같은 규칙만 압니다.
- 응용 계층은 "주문을 생성한다"는 흐름을 조립합니다.
- 인프라는 DB·HTTP·캐시를 구현합니다.
- 표현 계층은 HTTP 요청을 유스케이스로 바꾸고 결과를 응답으로 만듭니다.

이 구조에서는 할인 규칙을 순수 함수로 테스트하고, 저장소는 인메모리 fake로 대체하며, FastAPI는 얇은 어댑터가 됩니다. 이 강의는 의존성 역전·오류 표준화·설정·로깅을 함께 다뤄 **변경과 테스트에 강한 서비스**를 만듭니다.

## 핵심 개념 1: 계층과 의존성 방향

| 계층 | 책임 | 알면 안 되는 것 |
|---|---|---|
| 도메인 | 엔터티, 값 객체, 규칙, 도메인 오류 | HTTP, DB, 프레임워크 |
| 응용 | 유스케이스 조립, 트랜잭션 경계 | 구체 DB·외부 API 구현 |
| 인프라 | 저장소·HTTP·캐시·메시지 구현 | 화면·HTTP 상태 코드 |
| 표현 | 요청 파싱, 인증, 응답·오류 매핑 | 도메인 규칙의 세부 계산 |

핵심은 **의존성 화살표가 안쪽을 향한다**는 것입니다. 도메인과 응용은 인프라를 import하지 않습니다. 인프라가 도메인의 포트를 구현합니다.

```mermaid
flowchart TB
    UI["표현 계층<br/>FastAPI·CLI"] --> APP["응용 계층<br/>유스케이스"]
    APP --> DOM["도메인<br/>엔터티·규칙"]
    APP --> PORT["포트<br/>Protocol"]
    INFRA["인프라<br/>DB·HTTP·캐시"] -.->|"구현"| PORT
    UI --> INFRA
```

표현 계층이 인프라를 직접 호출하는 경우(예: 요청 로깅, 헬스 체크)도 있습니다. 중요한 것은 **도메인 규칙이 바깥 기술에 의존하지 않는 것**입니다.

### 계층을 나누는 기준

- 파일 수를 맞추기 위해 나누지 않습니다. 변경 이유가 다른 코드를 분리합니다.
- 도메인 규칙이 한 줄뿐이면 별도 계층이 과할 수 있습니다. 그러나 규칙이 늘고 테스트가 필요해지는 순간 분리합니다.
- 한 트랜잭션 안에서 여러 저장소를 써야 한다면 응용 계층이 경계를 소유합니다.
- 작은 서비스는 모듈 경계로 충분합니다. 마이크로서비스로 쪼개는 것과 계층 분리는 다른 문제입니다.

## 핵심 개념 2: 포트와 어댑터

포트는 "이 서비스가 바깥에 요구하는 능력"을 인터페이스로 표현합니다. 파이썬에서는 `Protocol`로 구조적 타입을 쓸 수 있습니다.

```python
from typing import Protocol

class CatalogPort(Protocol):
    def get(self, sku: str) -> Product | None: ...
    def reserve(self, sku: str, quantity: int) -> None: ...

class OrderStorePort(Protocol):
    def save(self, order: Order) -> None: ...
```

응용 서비스는 구체 클래스가 아니라 포트에 의존합니다.

```python
class CheckoutService:
    def __init__(self, catalog: CatalogPort, orders: OrderStorePort, clock):
        self.catalog = catalog
        self.orders = orders
        self.clock = clock

    def checkout(self, customer_id: str, items: dict[str, int]) -> Order:
        ...
```

테스트에서는 인메모리 어댑터를, 운영에서는 SQLAlchemy 어댑터를 주입합니다.

```python
class InMemoryCatalog:
    def __init__(self, products: dict[str, Product]):
        self.products = products

    def get(self, sku: str) -> Product | None:
        return self.products.get(sku)

    def reserve(self, sku: str, quantity: int) -> None:
        self.products[sku].stock -= quantity
```

`Protocol`은 상속 없이도 같은 메서드 모양이면 만족합니다. `isinstance` 검사가 필요하면 `@runtime_checkable`을 쓰지만, 런타임 검사는 남용하지 않습니다.

### 합성 루트

객체를 조립하는 장소를 **합성 루트(composition root)**라고 합니다. FastAPI라면 앱 시작 시점이나 의존성 함수가 됩니다.

```python
def build_checkout_service() -> CheckoutService:
    catalog = SqlAlchemyCatalog(session_factory)
    orders = SqlAlchemyOrderStore(session_factory)
    return CheckoutService(catalog, orders, clock=datetime.now)
```

테스트에서는 같은 함수 대신 fake를 넣어 서비스를 만듭니다. 서비스 코드는 바뀌지 않습니다.

## 핵심 개념 3: 도메인 오류와 표현 계층 매핑

도메인은 HTTP를 모릅니다. "재고 부족"은 409인지 422인지 도메인이 결정할 일이 아닙니다.

```python
class DomainError(Exception):
    code = "domain_error"

class OutOfStock(DomainError):
    code = "out_of_stock"

class UnknownSku(DomainError):
    code = "unknown_sku"

class InvalidQuantity(DomainError):
    code = "invalid_quantity"
```

표현 계층에서 매핑합니다.

```python
ERROR_STATUS = {
    "unknown_sku": 404,
    "out_of_stock": 409,
    "invalid_quantity": 422,
}

@app.exception_handler(DomainError)
async def handle_domain_error(request, exc: DomainError):
    status = ERROR_STATUS.get(exc.code, 400)
    return JSONResponse(
        status_code=status,
        content={"error": {"code": exc.code, "message": str(exc)}},
    )
```

- 하나의 오류 JSON 모양을 유지합니다.
- 내부 예외 메시지·스택 트레이스는 응답에 넣지 않습니다.
- 예상하지 못한 예외는 500으로 보내고, 상관 ID를 로그와 함께 남깁니다.
- 검증 오류(422)는 FastAPI/Pydantic이 만들고, 도메인 오류와 모양을 맞출지 결정합니다.

> [!TIP]
> 오류 코드는 클라이언트가 분기할 수 있는 안정적인 값입니다. 사람이 읽는 메시지는 바뀔 수 있으므로 코드와 메시지를 분리합니다.

## 핵심 개념 4: 트랜잭션 경계

유스케이스 하나가 원자적이어야 합니다. 재고 예약과 주문 저장이 따로 커밋되면 재고만 줄고 주문은 없는 상태가 생깁니다.

```python
def checkout(self, customer_id: str, items: dict[str, int]) -> Order:
    products = self._validate(items)          # 읽기·검증
    for sku, qty in items.items():
        self.catalog.reserve(sku, qty)         # 변경
    order = Order(...)
    self.orders.save(order)                    # 저장
    return order
```

실제 DB에서는 `reserve`와 `save`가 같은 세션·트랜잭션을 공유해야 합니다. 포트 설계에서 트랜잭션을 어떻게 표현할지 결정해야 합니다.

- 응용 계층이 `UnitOfWork` 포트를 받아 `with uow:`로 감싼다.
- 저장소 메서드가 같은 세션을 공유하도록 합성 루트에서 주입한다.
- 도메인 이벤트를 아웃박스에 기록한다.

외부 결제·이메일은 트랜잭션 안에서 직접 호출하지 않습니다. 트랜잭션 커밋 후 이벤트로 발행하거나, 아웃박스에 넣고 별도 워커가 처리합니다.

## 핵심 개념 5: 설정

설정은 코드가 아니라 환경에서 옵니다. `pydantic-settings`는 환경 변수와 `.env`를 타입으로 검증합니다.

```python
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="HUB_", env_file=".env", extra="ignore")

    environment: str = "development"
    database_url: str
    api_key: SecretStr
    request_timeout_seconds: float = Field(default=5.0, gt=0, le=60)
```

- 필수 값이 없으면 시작 시점에 실패합니다. 런타임 중간에 발견하는 것보다 낫습니다.
- `SecretStr`은 로그·repr에서 값을 가립니다. `get_secret_value()`는 실제 사용 직전에만 호출합니다.
- 범위 검증(`gt`, `le`)으로 잘못된 타임아웃을 막습니다.
- 환경별 기본값을 코드에 흩뿌리지 않고 한 곳에 모읍니다.
- `.env`는 저장소에 커밋하지 않고 `.env.example`만 둡니다.

```python
settings = Settings()
print(settings.environment, settings.database_url)
print(settings.api_key)          # **********
```

> [!CAUTION]
> `settings.model_dump()`를 그대로 로그에 남기면 비밀 값이 노출될 수 있습니다. 로그에는 허용한 필드만 골라 남깁니다.

## 핵심 개념 6: 구조화 로깅과 상관 ID

운영에서 `print`는 검색도 집계도 어렵습니다. JSON 한 줄 로그는 로그 수집기에서 필드로 검색할 수 있습니다.

```python
import json, logging

class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", None),
        }
        return json.dumps(payload, ensure_ascii=False)
```

요청 ID는 컨텍스트 변수로 전파합니다.

```python
import contextvars

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")

@app.middleware("http")
async def request_context(request, call_next):
    request_id = request.headers.get("X-Request-ID", "generated")
    token = request_id_var.set(request_id)
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        request_id_var.reset(token)
```

- 로그에 `request_id`, 사용자 ID(가능하면 해시), 경로, 상태 코드, 소요 시간을 넣습니다.
- 비밀번호·토큰·카드 번호·주민등록번호는 절대 로그에 남기지 않습니다.
- 예외 로그에는 스택 트레이스를 남기되 응답에는 노출하지 않습니다.
- 로그 레벨을 환경별로 조절합니다. 운영에서 DEBUG를 켜면 비용과 노이즈가 커집니다.

### 관측성의 세 기둥

- **로그**: 무슨 일이 있었는가. 구조화 이벤트.
- **메트릭**: 얼마나 자주·얼마나 느린가. 요청 수, 오류율, 지연, 큐 길이.
- **트레이스**: 한 요청이 어떤 서비스를 거쳤는가. 분산 추적.

로깅만으로는 추세를 알기 어렵고, 메트릭만으로는 원인을 알기 어렵습니다. 상관 ID로 서로 연결합니다.

## 핵심 개념 7: 테스트 전략

계층 분리의 가장 큰 이점은 테스트 속도와 안정성입니다.

```python
def test_checkout_rejects_out_of_stock():
    catalog = InMemoryCatalog({"P-1": Product("P-1", 1000, stock=1)})
    service = CheckoutService(catalog, InMemoryOrderStore(), clock=fixed_clock)
    with pytest.raises(OutOfStock):
        service.checkout("C-1", {"P-1": 2})
```

- 도메인 규칙은 순수 함수·객체로 빠르게 테스트합니다.
- 유스케이스는 fake 포트로 테스트합니다.
- 어댑터는 실제 DB·HTTP에 가까운 통합 테스트로 확인합니다.
- 표현 계층은 `TestClient`로 상태 코드·JSON을 검증합니다.
- 포트와 어댑터 사이의 계약은 같은 테스트 스위트를 운영·fake 어댑터에 적용해 확인할 수 있습니다.

▶ 오른쪽 IDE의 examples/01_layered_service.py 를 실행해 보세요.

## 실무에서는

**경계는 변경 이유로 긋습니다.** "DB를 바꿀 때", "할인 규칙을 바꿀 때", "API 응답을 바꿀 때"가 다른 이유라면 분리합니다. 파일을 예쁘게 나누는 것이 목적이 아닙니다.

**프레임워크는 가장자리에 둡니다.** FastAPI 의존성·Pydantic 모델은 표현 계층에, SQLAlchemy 모델은 인프라에 둡니다. 도메인 모델과 ORM 모델을 분리하면 마이그레이션과 도메인 변경을 독립적으로 다룰 수 있습니다. 다만 작은 서비스에서는 하나로 합치는 것이 실용적일 수 있습니다.

**오류를 계약으로 만듭니다.** 오류 코드, HTTP 상태, 재시도 가능 여부를 문서화합니다. 클라이언트가 `out_of_stock`을 보고 재고 확인 화면으로 보낼 수 있어야 합니다.

**설정을 시작 시 검증합니다.** DB URL, 타임아웃, 외부 키가 없으면 프로세스가 뜨지 않게 합니다. 잘못된 설정으로 트래픽을 받는 것보다 낫습니다.

**로그에 맥락을 넣되 비밀은 뺍니다.** 요청 ID, 유스케이스 이름, 대상 ID, 결과 코드를 넣습니다. 원본 요청 본문 전체를 남기지 않습니다.

**흔한 실수**를 정리합니다.

- 경로 함수에 비즈니스 규칙을 모두 넣습니다.
- 도메인이 FastAPI·SQLAlchemy를 import합니다.
- 서비스가 구체 저장소 클래스를 직접 생성합니다.
- 도메인 오류를 모두 500으로 반환합니다.
- 설정을 코드 상수로 박아 넣습니다.
- 로그에 토큰·개인정보를 남깁니다.
- 트랜잭션 안에서 외부 API를 호출합니다.
- 계층을 나눴지만 테스트는 여전히 실제 DB에 의존합니다.

## 정리

- 도메인·응용·인프라·표현 계층을 나누고 의존성이 안쪽을 향하게 합니다.
- 포트는 `Protocol`로 표현하고, 어댑터를 주입해 테스트와 운영 구현을 바꿉니다.
- 도메인 오류는 표현 계층에서 일관된 상태 코드와 JSON으로 매핑합니다.
- 트랜잭션 경계는 유스케이스가 소유하고, 외부 호출은 밖으로 분리합니다.
- 설정은 `pydantic-settings`로 시작 시 검증하고, 비밀 값은 `SecretStr`로 보호합니다.
- 구조화 로그와 상관 ID로 요청 흐름을 추적하고, 로그·메트릭·트레이스를 연결합니다.

## 다음 강의 예고

다음 모듈 [핵심 라이브러리: AI/ML](/courses/python/11-ai-ml-libraries/01-scikit-learn)에서는 scikit-learn의 추정기 API와 파이프라인, 교차 검증, 평가지표로 모델을 만들고 검증합니다. 이 강의에서 만든 서비스 구조에 모델을 인프라 어댑터로 붙이는 관점도 이어집니다.

## 더 읽을거리

- [pydantic-settings 문서](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
- [FastAPI — 예외 처리](https://fastapi.tiangolo.com/tutorial/handling-errors/)
- [Martin Fowler — Presentation Domain Data Layering](https://martinfowler.com/bliki/PresentationDomainDataLayering.html)
- [Alistair Cockburn — Hexagonal Architecture](https://alistair.cockburn.us/hexagonal-architecture/)
- [Python — logging cookbook](https://docs.python.org/3/howto/logging-cookbook.html)
