---
title: "FastAPI로 서비스 만들기: 라우팅·pydantic·의존성·테스트"
summary: "고객에게 제공할 작은 주문 API를 FastAPI로 만듭니다. 경로·쿼리·본문 파라미터, pydantic 모델과 검증, response_model과 상태 코드, Depends 의존성 주입, 일관된 오류 응답, TestClient로 경로·검증·404·409를 테스트하는 법을 익힙니다."
duration: 65
level: 중급
tags: [python, fastapi, pydantic, api, testing, dependency-injection]
requiresKey: false
objectives:
  - FastAPI의 경로·쿼리·본문 파라미터와 response_model을 정의할 수 있다
  - pydantic 모델과 Field로 요청 검증 규칙을 표현할 수 있다
  - Depends로 인증·페이지네이션·DB 세션 같은 공통 의존성을 분리할 수 있다
  - HTTPException과 예외 핸들러로 일관된 오류 응답을 만들 수 있다
  - TestClient로 성공·검증 실패·404·409를 테스트할 수 있다
---

## 왜 필요한가요?

고객이 "주문을 조회하고 생성하는 API를 하나 만들어 달라"고 했습니다. 처음에는 `http.server`로 시작했지만, 경로가 늘고 검증할 값이 많아지면서 코드가 금방 엉킵니다. 잘못된 수량이 그대로 저장되고, 없는 주문에 500이 나고, 오류 응답 형식이 경로마다 다릅니다. 테스트는 없어서 배포할 때마다 손으로 호출해 봅니다.

FastAPI는 이 반복을 줄여 줍니다. 타입 힌트로 요청을 검증하고, pydantic 모델로 스키마를 정의하며, `Depends`로 공통 로직을 분리하고, OpenAPI 문서를 자동으로 만듭니다. 이 강의는 한빛물류의 주문 API를 작게 구현하며 **검증·오류·테스트**의 기본기를 잡습니다.

## 핵심 개념 1: 라우팅과 파라미터

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="한빛물류 주문 API")

class OrderIn(BaseModel):
    order_id: str = Field(min_length=3, max_length=20)
    product_id: str
    qty: int = Field(gt=0, le=1000)

class OrderOut(BaseModel):
    order_id: str
    product_id: str
    qty: int
    status: str

@app.get("/orders/{order_id}", response_model=OrderOut)
def get_order(order_id: str):
    ...
```

- **경로 파라미터**: `/orders/{order_id}`. 함수 인자 이름과 경로 변수 이름이 같아야 합니다.
- **쿼리 파라미터**: 함수 인자에 기본값을 주면 쿼리로 해석됩니다. `limit: int = 20`.
- **본문**: pydantic 모델 타입을 인자로 받으면 JSON 본문으로 해석됩니다.
- **response_model**: 응답 스키마를 고정해 내부 필드가 실수로 노출되는 것을 막습니다.
- **status_code**: 생성은 `201`, 삭제 후 본문이 없으면 `204`를 씁니다.

FastAPI는 타입 힌트를 기준으로 자동 검증합니다. `qty: int`에 `"abc"`가 오면 422, `qty: int = Field(gt=0)`에 `0`이 오면 422를 돌려줍니다. 검증 코드를 직접 쓰지 않아도 되지만, **오류 응답 형식**은 직접 설계해야 합니다.

> [!TIP]
> `/docs`와 `/redoc`에서 자동 생성된 OpenAPI 문서를 볼 수 있습니다. 문서가 곧 계약이 되므로, 경로·모델·상태 코드를 코드에서 명확히 표현하는 것이 중요합니다.

▶ 오른쪽 IDE의 `examples/01_app.py`를 실행해 보세요. TestClient로 health·조회·404·생성·중복·검증 실패를 호출하고, 상태 코드와 응답 본문이 어떻게 달라지는지 볼 수 있습니다.

## 핵심 개념 2: pydantic 모델과 검증

pydantic 모델은 요청·응답 스키마이자 검증기입니다.

```python
from pydantic import BaseModel, Field, field_validator

class OrderIn(BaseModel):
    order_id: str = Field(pattern=r"^HB-\d{4}$")
    product_id: str
    qty: int = Field(gt=0, le=1000)
    memo: str | None = None

    @field_validator("product_id")
    @classmethod
    def product_must_be_known(cls, v: str) -> str:
        if v not in {"P-100", "P-200", "P-300"}:
            raise ValueError("알 수 없는 상품 코드입니다")
        return v
```

- `Field`로 길이·범위·정규식을 표현합니다.
- `field_validator`로 단일 필드의 업무 규칙을 추가합니다.
- `model_validator`로 여러 필드의 조합을 검증합니다.
- `extra="forbid"`로 예상 밖 필드를 거부할 수 있습니다. API 계약을 엄격하게 유지할 때 유용합니다.

검증 실패는 FastAPI가 422와 함께 상세 오류를 돌려줍니다. 클라이언트가 이해할 수 있도록 오류 코드와 필드 경로를 함께 제공하는 것이 좋습니다.

## 핵심 개념 3: 의존성 주입

`Depends`는 요청마다 필요한 공통 값을 함수로 분리합니다.

```python
from fastapi import Depends, Header, HTTPException

def require_api_key(x_api_key: str = Header(...)) -> str:
    if x_api_key != "dev-key":
        raise HTTPException(status_code=401, detail="invalid api key")
    return x_api_key

def pagination(limit: int = 20, offset: int = 0) -> tuple[int, int]:
    if not (1 <= limit <= 100) or offset < 0:
        raise HTTPException(status_code=422, detail="invalid pagination")
    return limit, offset

@app.get("/orders")
def list_orders(
    page: tuple[int, int] = Depends(pagination),
    _: str = Depends(require_api_key),
):
    limit, offset = page
    ...
```

- 인증, 테넌트 추출, DB 세션, 페이지네이션, 기능 플래그를 의존성으로 분리합니다.
- 테스트에서는 `app.dependency_overrides`로 의존성을 바꿔 실제 인증·DB 없이 테스트할 수 있습니다.
- 의존성도 함수이므로 검증·오류 처리를 한곳에 모을 수 있습니다.

> [!WARNING]
> `Depends`를 "마법"으로 쓰지 말고, 어떤 의존성이 어떤 순서로 실행되는지 이해합니다. DB 세션 의존성은 요청이 끝날 때 정리되어야 하며, 예외가 나도 롤백·close가 보장되어야 합니다.

▶ 오른쪽 IDE의 `examples/02_dependencies.py`를 실행해 보세요. API 키·테넌트·페이지네이션을 각각 의존성으로 분리하고, 헤더가 없거나 limit이 범위를 벗어났을 때 401/422가 나는 흐름을 볼 수 있습니다.

## 핵심 개념 4: 오류 응답 설계

FastAPI의 기본 `HTTPException`은 `{"detail": "..."}`를 돌려줍니다. 서비스가 커지면 오류 코드·필드·요청 ID를 포함한 일관된 형식이 필요합니다.

```python
from fastapi import Request
from fastapi.responses import JSONResponse

class OrderNotFound(Exception):
    def __init__(self, order_id: str):
        self.order_id = order_id

@app.exception_handler(OrderNotFound)
async def order_not_found(request: Request, exc: OrderNotFound):
    return JSONResponse(
        status_code=404,
        content={"error": {"code": "ORDER_NOT_FOUND", "message": f"주문 {exc.order_id} 이 없습니다"}},
    )
```

- 4xx는 클라이언트가 고칠 수 있는 오류, 5xx는 서버 책임입니다.
- 404(없음), 409(중복·상태 충돌), 422(검증 실패)를 구분합니다.
- 내부 예외 메시지·스택 트레이스를 그대로 노출하지 않습니다. 요청 ID를 넣고 서버 로그에서 상세를 찾습니다.
- 오류 코드는 클라이언트가 분기할 수 있는 안정적인 문자열로 둡니다. 메시지는 바뀔 수 있습니다.

▶ 오른쪽 IDE의 `examples/03_errors.py`를 실행해 보세요. 도메인 예외와 검증 오류를 같은 `error.code` 형식으로 감싸고, 404와 422의 본문이 어떻게 구성되는지 확인할 수 있습니다.

## 핵심 개념 5: TestClient로 테스트하기

FastAPI의 `TestClient`는 앱을 실제 HTTP처럼 호출합니다.

```python
from fastapi.testclient import TestClient

client = TestClient(app)

def test_get_order():
    res = client.get("/orders/HB-8001")
    assert res.status_code == 200
    assert res.json()["order_id"] == "HB-8001"

def test_not_found():
    assert client.get("/orders/HB-9999").status_code == 404

def test_validation():
    res = client.post("/orders", json={"order_id": "HB-9002", "product_id": "P-200", "qty": 0})
    assert res.status_code == 422
```

테스트는 최소한 다음을 포함합니다.

- **성공 경로**: 정상 조회·생성·목록.
- **검증 실패**: 필수 필드 누락, 범위 밖 값, 잘못된 형식.
- **상태 오류**: 없는 리소스 404, 중복 409, 권한 401/403.
- **경계값**: 빈 목록, 최대 limit, 페이지 끝.
- **오류 형식**: `error.code`가 기대한 값인지.

테스트마다 독립된 저장소를 쓰도록 `create_app()` 안에서 상태를 초기화하거나, fixture로 DB를 새로 만듭니다. 전역 변수에 데이터를 두면 테스트 순서에 따라 결과가 달라집니다.

pytest를 쓴다면 fixture로 클라이언트와 저장소를 준비합니다.

```python
import pytest
from fastapi.testclient import TestClient
from app.main import create_app

@pytest.fixture
def client():
    app = create_app()
    with TestClient(app) as c:
        yield c

def test_health(client):
    assert client.get("/health").json() == {"ok": True}
```

실제 인증·DB를 테스트에서 쓰고 싶지 않으면 `app.dependency_overrides`로 의존성을 바꿉니다. 예를 들어 `require_api_key`를 항상 통과하는 함수로 바꾸거나, 테스트용 인메모리 저장소를 주입합니다. 테스트가 끝나면 override를 지워 다른 테스트에 영향을 주지 않게 합니다.

## 핵심 개념 6: 앱 구조와 비동기

작은 API는 `main.py` 하나로 시작해도 됩니다. 경로가 늘고 도메인이 생기면 책임을 나눕니다.

```text
app/
  main.py          # FastAPI 인스턴스, 라우터 등록, 미들웨어
  routers/
    orders.py      # HTTP 경로·상태 코드
  schemas/
    order.py       # pydantic 요청·응답 모델
  services/
    order_service.py  # 업무 규칙
  repositories/
    order_repo.py  # DB 접근
  dependencies.py  # 인증·세션·설정
```

- 라우터는 HTTP를, 서비스는 업무 규칙을, 저장소는 DB를 담당합니다.
- 라우터에 SQL과 업무 규칙을 모두 넣으면 테스트와 재사용이 어려워집니다.
- 작은 서비스에서 과도한 추상화는 독입니다. 파일이 3~4개면 충분할 수 있습니다.

FastAPI는 `async def`와 `def`를 모두 지원합니다.

- `async def`는 이벤트 루프에서 실행됩니다. 내부에서 `requests`, 동기 DB 드라이버, 긴 파일 읽기 같은 **블로킹 호출**을 하면 다른 요청이 멈춥니다.
- `def`는 스레드 풀에서 실행됩니다. 동기 라이브러리를 그대로 쓸 수 있지만, 스레드 풀 크기와 동시성 한도를 이해해야 합니다.
- 한 앱 안에서 두 방식을 섞을 수 있지만, 같은 자원에 대해 일관된 규칙을 정합니다.

> [!TIP]
> "FastAPI니까 무조건 async"가 아닙니다. 사용하는 DB·HTTP 클라이언트가 비동기를 지원하는지 먼저 보고, 지원하지 않으면 `def`와 스레드 풀로 시작하는 편이 안전합니다.

## 핵심 개념 7: API 버전과 호환성

API는 한 번 공개하면 고객이 붙습니다. 필드를 지우거나 타입을 바꾸면 고객 코드가 깨집니다.

- 경로 버전(`/v1/orders`)이나 헤더 버전을 정합니다.
- 새 필드는 **추가**하고, 기존 필드는 유지합니다. 필수 필드를 갑자기 추가하지 않습니다.
- 응답 필드를 지울 때는 deprecated 기간을 두고, 고객 사용량을 확인합니다.
- 오류 코드와 상태 코드도 계약입니다. 의미를 바꾸지 않습니다.
- OpenAPI 스키마를 저장해 이전 버전과 비교하고, 호환성 검사를 자동화합니다.

## 실무에서는

**앱을 작게 시작하되 구조를 나눕니다.** `main.py`에 모든 것을 넣지 말고, `routers/`, `schemas/`, `services/`, `repositories/`로 나눕니다. 작은 서비스는 파일 몇 개로 충분하지만, 경로가 10개를 넘으면 분리 기준을 정합니다.

**동기·비동기를 일관되게.** FastAPI는 `async def`와 `def`를 모두 지원합니다. DB 드라이버가 동기면 `def`로 두고 스레드 풀에서 실행되게 하거나, 비동기 드라이버를 씁니다. `async def` 안에서 블로킹 I/O를 호출하면 이벤트 루프가 막힙니다.

**요청 ID와 로깅.** 미들웨어에서 요청 ID를 만들고 응답 헤더와 로그에 넣습니다. 오류 응답에도 요청 ID를 포함하면 고객 지원이 빨라집니다. 경로별 지연·상태 코드·오류 코드를 메트릭으로 남기고, 느린 요청은 트레이스로 따라갑니다. 요청·응답 본문에는 개인정보가 있을 수 있으므로 전체를 로그에 남기지 말고, 필요한 필드만 마스킹합니다.

**백그라운드 작업은 신중히.** 메일 발송·파일 변환처럼 오래 걸리는 일을 요청 안에서 처리하면 응답이 늦어집니다. FastAPI의 `BackgroundTasks`는 간단한 작업에 쓸 수 있지만, 재시도·모니터링·유실 방지가 필요하면 큐(Redis, SQS 등)로 분리합니다. 요청이 끝났다고 작업이 보장되는 것은 아닙니다.

**CORS·보안 헤더.** 브라우저에서 호출하는 API라면 허용 Origin을 명시하고, 인증 헤더를 허용합니다. 쿠키를 쓰면 `credentials`와 `SameSite`를 함께 봅니다.

**문서와 계약 테스트.** `/openapi.json`을 저장해 변경을 비교하고, 응답 스키마가 깨지지 않는지 테스트합니다. 문서는 자동이지만 **의미**는 사람이 설계해야 합니다.

**흔한 실수**를 정리합니다.

- 검증을 라우터마다 직접 작성해 중복합니다.
- `response_model` 없이 ORM 객체를 그대로 반환해 내부 필드를 노출합니다.
- 모든 오류를 500으로 돌려줍니다.
- `async def`에서 동기 DB를 호출해 이벤트 루프를 막습니다.
- 테스트에서 전역 상태를 공유합니다.
- 예외 메시지에 비밀·SQL·스택을 노출합니다.

```mermaid
flowchart LR
    C["클라이언트"] --> R["라우터"]
    R --> V["pydantic 검증"]
    V -->|"실패"| E["422 오류 응답"]
    V -->|"성공"| S["서비스"]
    S --> P["저장소·DB"]
    P --> S
    S --> O["response_model"]
    O --> C
```

## 정리

- FastAPI는 타입 힌트로 경로·쿼리·본문을 검증하고, pydantic 모델로 스키마와 업무 규칙을 표현합니다. 검증 실패는 422와 필드 경로로 돌려줍니다.
- `response_model`과 상태 코드로 응답 계약을 고정하고, `Depends`로 인증·페이지네이션·DB 세션을 분리합니다.
- 오류는 4xx/5xx, 코드·메시지·요청 ID를 포함한 일관된 형식으로 설계합니다.
- TestClient로 성공·검증 실패·404·409·경계값을 테스트하고, 테스트마다 독립 상태를 만듭니다.
- 작은 앱도 라우터·스키마·서비스·저장소의 책임을 나누고, 요청 ID·로깅·CORS·OpenAPI 계약을 함께 관리합니다. 테스트는 성공 경로만이 아니라 검증 실패·404·409·경계값까지 포함합니다.

## 다음 강의 예고

다음 강의 [외부 API 통합](/courses/fde/05-web-api-integration/04-integrating-apis)에서는 우리 서비스가 고객의 외부 API를 호출할 때 필요한 페이지네이션, 레이트 리밋, 재시도·백오프, 멱등성, 웹훅 검증을 다룹니다.

## 더 읽을거리

- [FastAPI 공식 문서](https://fastapi.tiangolo.com/)
- [pydantic 문서](https://docs.pydantic.dev/)
- [FastAPI — Testing](https://fastapi.tiangolo.com/tutorial/testing/)
