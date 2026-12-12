---
title: "FastAPI: 검증·의존성·테스트까지"
summary: "FastAPI로 작은 주문 API를 만들면서 라우팅과 응답 모델, Pydantic 검증, 의존성 주입, 미들웨어와 오류 처리, 백그라운드 작업, TestClient 테스트를 익힙니다."
duration: 65
level: 중급
tags: [python, fastapi, pydantic, api, testclient]
requiresKey: false
objectives:
  - 경로·쿼리·본문을 타입으로 선언하고 응답 모델로 출력을 제한할 수 있다
  - Pydantic 모델과 Field로 입력 검증 규칙을 표현할 수 있다
  - Depends로 인증·저장소 의존성을 주입하고 테스트에서 교체할 수 있다
  - 미들웨어·예외 처리기·백그라운드 작업의 역할과 한계를 설명할 수 있다
  - TestClient로 상태 코드·응답 본문·검증 오류를 테스트할 수 있다
---

## 왜 필요한가요?

API 서버의 코드는 금방 엉킵니다. 요청 본문에서 값을 꺼내고, 타입을 확인하고, 없으면 400을 돌려주고, 인증 헤더를 확인하고, DB 세션을 열고, 응답을 JSON으로 바꾸는 코드가 한 함수에 섞입니다. 기능이 늘수록 검증 누락과 일관성 없는 오류 응답이 생깁니다.

FastAPI는 이 반복을 **선언**으로 바꿉니다. 함수의 타입 힌트를 읽어 경로·쿼리·본문을 해석하고, Pydantic 모델로 검증하며, `Depends`로 공통 의존성을 주입합니다. OpenAPI 문서가 자동으로 생성되고, `TestClient`로 네트워크 없이 테스트할 수 있습니다.

이 강의의 목표는 기능을 많이 붙이는 것이 아니라 **경계를 명확히 하는 것**입니다. 입력은 모델로 검증하고, 출력은 응답 모델로 제한하며, 인증과 저장소는 의존성으로 분리하고, 예외는 일관된 JSON으로 매핑합니다. 이 구조가 있어야 서비스가 커져도 테스트와 변경이 가능합니다.

## 핵심 개념 1: 라우팅과 응답 모델

FastAPI의 경로 함수는 `app.get`, `app.post` 같은 데코레이터로 등록합니다. 경로 파라미터와 쿼리 파라미터는 함수 인자의 이름과 타입으로 결정됩니다.

```python
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

app = FastAPI(title="Hanbit Orders")

class OrderOut(BaseModel):
    id: str
    customer_id: str
    amount_cents: int
    status: str

@app.get("/orders/{order_id}", response_model=OrderOut)
def get_order(order_id: str) -> OrderOut:
    order = ORDERS.get(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="주문을 찾을 수 없습니다")
    return order

@app.get("/orders", response_model=list[OrderOut])
def list_orders(
    status: str | None = None,
    limit: int = Query(default=20, ge=1, le=100),
) -> list[OrderOut]:
    rows = [o for o in ORDERS.values() if status is None or o.status == status]
    return rows[:limit]
```

- `response_model`은 반환값을 검증하고 **선언한 필드만** 내보냅니다. 내부 필드나 비밀 값이 실수로 새는 것을 막습니다.
- `Query(ge=1, le=100)`은 범위를 문서와 검증에 동시에 반영합니다.
- `HTTPException`은 상태 코드와 `detail`을 JSON으로 만듭니다.
- 상태 코드는 `status_code=201`처럼 명시합니다. 생성 요청이 200으로 나가면 클라이언트가 혼동합니다.

경로 설계에서는 명사를 복수형으로, 동작은 HTTP 메서드로 표현합니다. `POST /orders/{id}/cancel`처럼 상태 전이를 별도 경로로 두면 감사와 권한을 분리하기 쉽습니다.

## 핵심 개념 2: Pydantic 검증

요청 본문은 Pydantic 모델로 받습니다. 타입이 맞지 않거나 필수 값이 없으면 FastAPI가 422와 상세 오류를 자동으로 반환합니다.

```python
from pydantic import BaseModel, Field, field_validator

class OrderIn(BaseModel):
    customer_id: str = Field(min_length=3, max_length=32)
    amount_cents: int = Field(gt=0, le=10_000_000)
    note: str | None = Field(default=None, max_length=200)

    @field_validator("customer_id")
    @classmethod
    def normalize_customer_id(cls, value: str) -> str:
        value = value.strip().upper()
        if not value.startswith("C-"):
            raise ValueError("고객 ID는 C- 로 시작해야 합니다")
        return value
```

- `Field`로 최소·최대·범위를 선언합니다. 검증 규칙이 문서와 코드에 동시에 남습니다.
- `field_validator`는 값을 정규화하거나 도메인 규칙을 검사합니다.
- 검증 실패는 422이며, `detail`에 필드 경로와 이유가 들어갑니다.
- `model_config = ConfigDict(extra="forbid")`로 예상하지 못한 필드를 거부할 수 있습니다. 외부 API에서는 오타를 조기에 잡는 데 유용합니다.

응답 모델은 입력 모델과 분리합니다. 입력에는 비밀번호·내부 플래그가 있고, 출력에는 그것이 없어야 합니다. `OrderIn`과 `OrderOut`을 따로 두면 이 차이가 코드에 드러납니다.

> [!TIP]
> 검증 오류 메시지를 사용자에게 그대로 보여 주기 전에 UI 문구로 바꾸는 계층을 두세요. 422의 `loc`와 `msg`는 개발자용 정보에 가깝습니다.

## 핵심 개념 3: 의존성 주입

`Depends`는 공통 로직을 함수로 분리하고, 테스트에서 교체할 수 있게 합니다. 인증, DB 세션, 설정, 현재 사용자, 페이지네이션 등이 대표적입니다.

```python
from fastapi import Depends, Header, HTTPException

def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    if x_api_key != "dev-secret":
        raise HTTPException(status_code=401, detail="API 키가 필요합니다")
    return x_api_key

@app.get("/admin/orders", dependencies=[Depends(require_api_key)])
def admin_orders() -> list[OrderOut]:
    return list(ORDERS.values())
```

`yield`를 쓰는 의존성은 요청 전후 정리를 담당합니다.

```python
def get_session():
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

@app.post("/orders", status_code=201)
def create_order(payload: OrderIn, session=Depends(get_session)):
    ...
```

테스트에서는 `app.dependency_overrides[get_session] = lambda: fake_session`으로 실제 DB 없이 교체합니다. 의존성 함수가 모듈 전역이 아니라 주입 가능한 객체를 반환하도록 설계하는 것이 핵심입니다.

> [!WARNING]
> `Depends`를 "아무 곳에서나 쓰는 전역 변수"처럼 남용하지 않습니다. 요청 범위 자원(세션·트랜잭션)과 애플리케이션 범위 자원(설정·HTTP 클라이언트)을 구분해야 합니다.

## 핵심 개념 4: 미들웨어와 오류 처리

미들웨어는 모든 요청·응답에 공통 처리를 적용합니다. 요청 ID 부여, 접근 로그, CORS, 압축, 처리 시간 측정 등입니다.

```python
import uuid
from fastapi import Request

@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response
```

미들웨어는 라우팅 전후에 실행되므로 경로별 예외를 세밀하게 다루기 어렵습니다. 도메인 오류는 예외 처리기로 매핑합니다.

```python
class DomainError(Exception):
    code = "domain_error"
    status_code = 400

class OrderNotFound(DomainError):
    code = "order_not_found"
    status_code = 404

@app.exception_handler(DomainError)
async def handle_domain_error(request: Request, exc: DomainError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": exc.code, "message": str(exc)}},
    )
```

이렇게 하면 서비스 계층은 HTTP를 몰라도 되고, API 계층이 도메인 오류를 상태 코드로 번역합니다. 모든 오류 응답의 모양을 하나로 유지하면 클라이언트가 처리하기 쉽습니다.

```mermaid
flowchart LR
    R["요청"] --> M["미들웨어<br/>요청 ID·로그"]
    M --> V["검증<br/>Pydantic"]
    V --> D["의존성<br/>인증·세션"]
    D --> H["경로 함수"]
    H --> E["예외 처리기<br/>도메인 오류"]
    E --> O["JSON 응답"]
```

검증 실패는 경로 함수에 도달하기 전에 422로 끝납니다. 따라서 경로 함수 안에서 다시 타입을 확인하는 코드는 대부분 불필요합니다.

## 핵심 개념 5: 백그라운드 작업과 수명 주기

`BackgroundTasks`는 응답을 보낸 뒤 같은 프로세스에서 짧은 작업을 실행합니다. 알림 발송, 로그 적재, 캐시 갱신처럼 사용자가 결과를 기다릴 필요 없는 일에 적합합니다.

```python
from fastapi import BackgroundTasks

@app.post("/orders/{order_id}/notify", status_code=202)
def notify(order_id: str, background: BackgroundTasks):
    background.add_task(send_email, order_id)
    return {"accepted": True}
```

- 응답은 작업이 끝나기 전에 반환됩니다.
- 작업이 실패해도 클라이언트는 알 수 없습니다.
- 프로세스가 재시작되면 작업이 사라집니다.
- 재시도·우선순위·여러 워커가 필요하면 Celery·arq·Dramatiq 같은 큐로 옮깁니다.

애플리케이션 시작·종료 자원은 `lifespan`에서 관리합니다.

```python
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.http = httpx.AsyncClient(timeout=5.0)
    yield
    await app.state.http.aclose()

app = FastAPI(lifespan=lifespan)
```

`@app.on_event("startup")`은 예전 방식입니다. 새 코드는 `lifespan`을 사용합니다. 시작 시 연결·설정을 준비하고, 종료 시 반드시 닫습니다.

## 핵심 개념 6: 동기 함수와 비동기 함수

FastAPI는 `def` 경로 함수를 스레드 풀에서, `async def`를 이벤트 루프에서 실행합니다.

- DB·HTTP처럼 기다리는 작업이 비동기 드라이버로 가능하면 `async def`가 유리합니다.
- 동기 라이브러리만 있다면 `def`로 두어 스레드 풀에서 실행되게 합니다.
- `async def` 안에서 `time.sleep`, 동기 DB 호출, 무거운 CPU 연산을 직접 호출하면 이벤트 루프가 막힙니다.
- CPU 바운드 작업은 별도 프로세스나 큐로 보냅니다.

```python
@app.get("/slow")
async def slow():
    await asyncio.sleep(0.1)   # 비동기 대기
    return {"ok": True}
```

`async def`를 붙였다고 자동으로 빨라지지 않습니다. 블로킹 호출을 그대로 두면 동시성이 사라집니다.

## 핵심 개념 7: TestClient로 테스트하기

`fastapi.testclient.TestClient`는 실제 네트워크 없이 ASGI 앱에 요청을 보냅니다.

```python
from fastapi.testclient import TestClient

client = TestClient(app)

def test_create_order():
    response = client.post(
        "/orders",
        json={"customer_id": "C-001", "amount_cents": 12000},
        headers={"X-API-Key": "dev-secret"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "pending"
    assert body["amount_cents"] == 12000

def test_invalid_amount():
    response = client.post("/orders", json={"customer_id": "C-001", "amount_cents": 0})
    assert response.status_code == 422
```

- `headers`로 인증을, `json=`으로 본문을 보냅니다.
- `response.json()`으로 구조를 검증합니다.
- `app.dependency_overrides`로 DB·외부 API를 대체합니다.
- `with TestClient(app) as client:`를 쓰면 `lifespan`이 실행됩니다. 백그라운드 작업도 응답 전에 완료됩니다.

▶ 오른쪽 IDE의 examples/01_routes_validation.py 를 실행해 보세요.

## 실무에서는

**API 계약을 먼저 고정합니다.** 경로, 상태 코드, 오류 JSON 모양, 페이지네이션 방식을 정하고 테스트로 잠급니다. 응답 필드 이름을 바꾸는 것은 클라이언트를 깨뜨리는 변경입니다.

**오류 응답을 통일합니다.** `{"error": {"code", "message", "request_id"}}`처럼 하나의 형식을 쓰고, 내부 스택 트레이스는 로그에만 남깁니다. 500 응답에 예외 메시지를 그대로 노출하지 않습니다.

**인증은 의존성으로 분리합니다.** 토큰 파싱, 사용자 조회, 권한 검사를 한 함수에 두고 경로에서는 `Depends`로 선언합니다. 테스트에서는 가짜 사용자를 주입합니다.

**페이지네이션과 정렬을 명시합니다.** `limit`·`offset` 또는 커서를 정하고 최대값을 제한합니다. 정렬 기준이 없으면 페이지마다 결과가 달라질 수 있습니다.

**운영 배포를 고려합니다.** Uvicorn 워커 수, 리버스 프록시의 타임아웃, 헬스 체크, 그레이스풀 종료를 설정합니다. FastAPI는 ASGI 앱이고, 실제 동시성은 워커와 이벤트 루프 구성에 달려 있습니다.

**흔한 실수**를 정리합니다.

- 검증을 경로 함수 안에서 수동으로 반복합니다.
- `response_model` 없이 내부 객체를 그대로 반환합니다.
- `async def` 안에서 동기 DB를 호출합니다.
- 백그라운드 작업을 신뢰성 있는 큐로 착각합니다.
- 예외마다 제각각인 오류 JSON을 만듭니다.
- 테스트에서 실제 DB·외부 API를 호출합니다.
- `TestClient`를 컨텍스트 없이 써서 `lifespan` 자원이 준비되지 않습니다.

## 정리

- FastAPI는 타입 선언으로 입력을 해석하고, Pydantic으로 검증하며, 응답 모델로 출력을 제한합니다.
- `Depends`로 인증·세션·설정을 분리하고 테스트에서 교체합니다.
- 미들웨어는 공통 요청 처리, 예외 처리기는 도메인 오류의 HTTP 매핑을 담당합니다.
- 백그라운드 작업은 짧고 유실을 허용하는 일에만 쓰고, 재시도가 필요하면 큐로 옮깁니다.
- `TestClient`와 의존성 오버라이드로 상태 코드·본문·검증 오류를 빠르게 테스트합니다.

## 다음 강의 예고

다음 강의 [SQLAlchemy](/courses/python/10-web-backend-libraries/03-sqlalchemy)에서는 API 뒤에 놓이는 영속성 계층을 다룹니다. Core와 ORM의 차이, 세션과 트랜잭션, 관계 로딩과 N+1, Alembic 마이그레이션을 익힙니다.

## 더 읽을거리

- [FastAPI 문서](https://fastapi.tiangolo.com/)
- [FastAPI — 의존성](https://fastapi.tiangolo.com/tutorial/dependencies/)
- [FastAPI — 테스트](https://fastapi.tiangolo.com/tutorial/testing/)
- [Pydantic 문서](https://docs.pydantic.dev/)
- [Starlette — 미들웨어](https://www.starlette.io/middleware/)
