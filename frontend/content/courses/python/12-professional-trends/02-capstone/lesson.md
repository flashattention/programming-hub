---
title: "캡스톤: 비동기 수집 → 검증 → 저장 → API"
summary: "지금까지 배운 동시성·검증·저장·서빙·테스트를 하나의 프로젝트로 묶습니다. httpx MockTransport로 외부 API를 수집하고, pydantic으로 검증하며, SQLite에 멱등하게 저장하고, FastAPI로 조회 API를 만들고, pytest로 경계를 검증하는 흐름을 단계별로 설계합니다."
duration: 70
level: 고급
tags: [python, capstone, asyncio, httpx, pydantic, sqlite, fastapi, testing, pipeline]
requiresKey: false
objectives:
  - 비동기 수집·검증·저장·서빙을 계층으로 분리해 설계할 수 있다
  - 외부 API 수집을 재시도·동시성 제한·타임아웃과 함께 구현할 수 있다
  - pydantic으로 경계 입력을 검증하고 도메인 객체로 변환할 수 있다
  - SQLite에 멱등하게 저장하고 조회 API로 노출할 수 있다
  - 테스트 대역으로 외부 의존성을 격리해 전체 흐름을 검증할 수 있다
---

## 왜 필요한가요?

앞선 강의에서 동시성, 타입, 파일, 테스트, 로깅, FastAPI, SQLAlchemy를 각각 배웠습니다. 실무에서는 이 도구들이 **하나의 흐름**으로 연결됩니다. 외부 주문 API에서 데이터를 모으고, 형식을 검증하고, DB에 저장하고, 대시보드용 API로 제공하는 파이프라인이 대표적입니다.

각 단계를 따로 잘 만드는 것보다 중요한 것은 **경계와 실패 정책**입니다. 수집이 일부 실패하면 전체를 중단할지, 검증 실패 건을 어디에 남길지, 같은 데이터를 다시 받아도 중복 저장되지 않는지, API가 내부 스키마를 그대로 노출하지 않는지 결정해야 합니다.

이 캡스톤은 작은 주문 파이프라인을 끝까지 만들어 보며 그 결정들을 몸에 익힙니다. 외부 네트워크 없이 Mock으로 재현 가능하게 구성합니다.

## 핵심 개념 1: 전체 구조

```mermaid
flowchart LR
    A["외부 주문 API"] --> B["수집기<br/>httpx·재시도"]
    B --> C["검증기<br/>pydantic"]
    C --> D["저장소<br/>SQLite upsert"]
    D --> E["조회 API<br/>FastAPI"]
    F["테스트<br/>MockTransport·TestClient"] --> B
    F --> D
    F --> E
```

- **수집기**: 외부 API 호출, 동시성 제한, 재시도, 타임아웃.
- **검증기**: 경계 입력을 검증하고 도메인 객체로 변환.
- **저장소**: 멱등 upsert, 인덱스, 트랜잭션.
- **API**: 조회·필터·페이지네이션, 오류 응답 표준화.
- **테스트**: MockTransport·임시 DB·TestClient.

계층을 나누면 각 부분을 독립적으로 테스트할 수 있습니다. 작은 프로젝트에서는 파일 몇 개로 충분합니다.

## 핵심 개념 2: 비동기 수집

```python
import asyncio
import httpx

async def fetch_page(client: httpx.AsyncClient, page: int) -> list[dict]:
    response = await client.get(f"/orders?page={page}")
    response.raise_for_status()
    return response.json()["items"]

async def collect(base_url: str, pages: int = 3, concurrency: int = 3) -> list[dict]:
    sem = asyncio.Semaphore(concurrency)
    async with httpx.AsyncClient(base_url=base_url, timeout=5) as client:
        async def one(page: int) -> list[dict]:
            async with sem:
                return await fetch_page(client, page)
        results = await asyncio.gather(*(one(p) for p in range(1, pages + 1)))
    return [item for page in results for item in page]
```

- `AsyncClient`를 재사용해 연결을 아끼고, `Semaphore`로 동시성을 제한합니다.
- `raise_for_status`로 4xx/5xx를 예외로 바꿉니다.
- 페이지 단위로 나눠 메모리와 타임아웃을 관리합니다.
- 실패 정책을 정합니다. 전체 실패인지, 부분 허용인지.
- 재시도는 429·5xx·네트워크 오류에만, 지수 백오프로.

## 핵심 개념 3: 검증과 변환

경계 입력은 신뢰하지 않습니다. pydantic 모델로 검증합니다.

```python
from datetime import datetime
from pydantic import BaseModel, Field, ValidationError

class OrderIn(BaseModel):
    id: str = Field(min_length=1)
    amount: int = Field(ge=0)
    currency: str = Field(min_length=3, max_length=3)
    created_at: datetime

class Order(BaseModel):
    id: str
    amount: int
    currency: str
    created_at: datetime

def to_domain(raw: dict) -> Order:
    return Order(**OrderIn(**raw).model_dump())
```

- `Field`로 범위·길이를 검증합니다.
- `ValidationError`를 건별로 잡아 실패 목록에 남깁니다.
- 검증 통과 후 도메인 객체로 변환합니다.
- 내부 스키마와 외부 스키마를 분리합니다.
- 날짜·통화·ID 형식을 명시합니다.

```python
def validate_all(rows: list[dict]) -> tuple[list[Order], list[dict]]:
    valid, invalid = [], []
    for row in rows:
        try:
            valid.append(to_domain(row))
        except ValidationError as e:
            invalid.append({"raw": row, "errors": e.errors()})
    return valid, invalid
```

## 핵심 개념 4: 멱등 저장

같은 데이터를 다시 받아도 중복되지 않아야 합니다.

```python
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    amount INTEGER NOT NULL,
    currency TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

def save(conn: sqlite3.Connection, orders: list[Order]) -> int:
    rows = [(o.id, o.amount, o.currency, o.created_at.isoformat()) for o in orders]
    conn.executemany(
        """
        INSERT INTO orders (id, amount, currency, created_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            amount = excluded.amount,
            currency = excluded.currency,
            created_at = excluded.created_at
        """,
        rows,
    )
    conn.commit()
    return len(rows)
```

- 기본 키로 멱등성을 확보합니다.
- `ON CONFLICT`로 upsert합니다.
- 트랜잭션 경계를 정합니다. 페이지별 커밋인지 전체 커밋인지.
- 대량 insert는 `executemany`·배치로 묶습니다.
- 실패 시 재시도 가능한지(멱등) 확인합니다.

> [!WARNING]
> 외부 ID를 그대로 신뢰하지 않습니다. 형식·중복·충돌 정책을 정하고, 필요하면 내부 ID를 별도로 둡니다.

## 핵심 개념 5: 조회 API

```python
from fastapi import FastAPI, HTTPException, Query

app = FastAPI()

def get_conn():
    conn = sqlite3.connect("orders.db")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

@app.get("/orders")
def list_orders(limit: int = Query(20, ge=1, le=100), offset: int = 0):
    conn = sqlite3.connect("orders.db")
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT id, amount, currency, created_at FROM orders ORDER BY created_at DESC LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]

@app.get("/orders/{order_id}")
def get_order(order_id: str):
    conn = sqlite3.connect("orders.db")
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="order_not_found")
    return dict(row)
```

- 페이지네이션 상·하한을 검증합니다.
- 404는 표준 오류 코드로 반환합니다.
- DB 연결 수명을 요청 범위로 관리합니다.
- 내부 예외 메시지를 그대로 노출하지 않습니다.
- 인덱스(`created_at`)를 추가해 정렬 비용을 줄입니다.

## 핵심 개념 6: 테스트 전략

- 수집: `httpx.MockTransport`로 응답을 주입합니다.
- 검증: 유효·경계·오류 입력을 parametrize합니다.
- 저장: 임시 SQLite(`tmp_path` 또는 `:memory:`)로 멱등성을 확인합니다.
- API: FastAPI `TestClient`로 상태 코드·응답 스키마를 검증합니다.
- 통합: Mock 수집 → 검증 → 저장 → API 조회를 한 번에 확인합니다.

```python
import httpx

def mock_transport() -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params["page"])
        return httpx.Response(200, json={"items": [
            {"id": f"HB-{page}", "amount": 1000, "currency": "KRW", "created_at": "2026-12-13T00:00:00"}
        ]})
    return httpx.MockTransport(handler)
```

테스트는 네트워크 없이 결정적으로 돌아야 합니다.

## 핵심 개념 7: 운영 고려

- **관측**: 수집 건수·검증 실패·저장 건수·API 지연을 메트릭으로.
- **로그**: 요청 ID·페이지·실패 사유. 민감 정보 마스킹.
- **재시도**: 멱등 저장 전제, 최대 횟수·백오프.
- **스키마 변경**: 마이그레이션·버전 관리.
- **보안**: API 키·권한·입력 검증·SQL 파라미터화.
- **배포**: 환경 변수·컨테이너·헬스 체크.

작은 파이프라인도 이 체크리스트를 적용하면 운영 가능한 형태가 됩니다.

## 핵심 개념 8: 프로젝트 체크리스트

- [ ] 수집 페이지·동시성·타임아웃·재시도 정책
- [ ] 검증 스키마와 실패 처리
- [ ] 멱등 저장 키와 upsert
- [ ] 인덱스·페이지네이션
- [ ] API 오류 코드·응답 스키마
- [ ] Mock·임시 DB 테스트
- [ ] 로그·메트릭·헬스 체크
- [ ] 설정·비밀 관리
- [ ] 배포·롤백 계획

### 재시도와 백오프

```python
import asyncio
import httpx

RETRYABLE = {429, 500, 502, 503, 504}

async def get_with_retry(client: httpx.AsyncClient, url: str, attempts: int = 3):
    for attempt in range(attempts):
        try:
            response = await client.get(url)
        except httpx.TransportError:
            if attempt == attempts - 1:
                raise
        else:
            if response.status_code not in RETRYABLE:
                response.raise_for_status()
                return response
            if attempt == attempts - 1:
                response.raise_for_status()
        await asyncio.sleep(0.1 * (2 ** attempt))
```

- 429·5xx·네트워크 오류만 재시도합니다.
- 4xx는 재시도하지 않습니다.
- `Retry-After`를 존중합니다.
- 멱등 저장 전제에서만 재시도합니다.
- 최대 시도·전체 시간 예산을 정합니다.

### 관측과 로그

- 수집 페이지 수·성공·실패·재시도 횟수.
- 검증 성공·실패 건수와 실패 사유 분포.
- 저장 건수·갱신 건수·소요 시간.
- API 요청 수·p95 지연·오류율.
- 요청 ID로 수집-검증-저장-API 로그를 연결합니다.
- 민감 정보(토큰·개인정보)는 마스킹합니다.

### 스키마 마이그레이션

- 초기에는 `CREATE TABLE IF NOT EXISTS`로 시작합니다.
- 변경이 생기면 마이그레이션 도구(Alembic 등)나 버전 테이블을 도입합니다.
- 컬럼 추가·인덱스 생성·백필을 단계적으로.
- 롤백 가능한 순서로 적용합니다.
- 운영 데이터 크기에 따라 락·다운타임을 고려합니다.

### 배포와 운영

- 설정은 환경 변수·비밀 관리 도구로 주입합니다.
- 컨테이너 이미지에 코드·의존성을 고정합니다.
- 헬스 체크·준비 상태를 제공합니다.
- 수집 워커와 API를 분리해 장애 격리합니다.
- 스케줄러·큐로 주기 수집을 실행합니다.
- 배포 후 수집·저장·API 지표를 확인합니다.

### 프로젝트 파일 구조

```text
orders_app/
├── pyproject.toml
├── src/orders_app/
│   ├── collect.py      # httpx 수집·재시도
│   ├── schemas.py      # pydantic 모델
│   ├── store.py        # SQLite upsert·조회
│   ├── api.py          # FastAPI
│   └── config.py       # 설정
└── tests/
    ├── test_collect.py
    ├── test_store.py
    └── test_api.py
```

- 수집·검증·저장·API를 파일로 분리합니다.
- 테스트는 각 계층과 통합 흐름을 나눠 작성합니다.
- `pyproject.toml`에 의존성·스크립트·도구 설정을 모읍니다.
- 작은 프로젝트는 단일 모듈로 시작하고, 커지면 분리합니다.

### 확장 아이디어

- PostgreSQL·SQLAlchemy로 저장소 교체.
- Redis 캐시·레이트 리밋.
- 작업 큐로 수집 비동기화.
- 대시보드·메트릭.
- 스키마 버전·마이그레이션.
- 인증·권한.

## 실무에서는

**작게 시작합니다.** 한 페이지 수집 → 검증 → 저장 → 조회가 끝까지 동작하는 것을 먼저 확인합니다. 그다음 동시성·재시도·모니터링을 붙입니다.

**경계를 명확히.** 외부 스키마와 도메인 스키마를 분리하고, 저장소·API가 도메인을 노출하지 않게 합니다.

**멱등성을 기본으로.** 재시도·중복 수집이 안전하도록 키·upsert를 설계합니다.

**실패를 관측합니다.** 검증 실패·수집 실패·저장 실패를 구분해 메트릭·로그로 남깁니다.

**테스트 대역을 유지합니다.** MockTransport·가짜 저장소·TestClient로 빠르게 전체 흐름을 검증합니다.

**흔한 실수**를 정리합니다.

- 외부 응답을 검증 없이 저장합니다.
- 외부 ID를 그대로 신뢰합니다.
- 페이지 전체를 실패시키는 재시도에서 중복 저장합니다.
- API가 내부 예외를 그대로 노출합니다.
- 테스트가 실제 네트워크·프로덕션 DB를 사용합니다.
- 로그에 민감 정보를 남깁니다.

## 정리

- 캡스톤은 수집 → 검증 → 저장 → API → 테스트를 하나의 흐름으로 묶습니다.
- httpx AsyncClient·Semaphore·타임아웃·재시도로 수집을 안정화합니다.
- pydantic으로 경계 입력을 검증하고 도메인 객체로 변환합니다.
- SQLite upsert·트랜잭션·인덱스로 멱등 저장과 조회를 구현합니다.
- FastAPI로 페이지네이션·오류 코드를 갖춘 조회 API를 만듭니다.
- MockTransport·임시 DB·TestClient로 결정적인 통합 테스트를 작성합니다.

## 다음 강의 예고

다음 강의 [2026 파이썬 트렌드](/courses/python/12-professional-trends/03-python-trends)에서는 free-threading·JIT·Rust 툴체인·타입 진화를 정리합니다.

## 더 읽을거리

- [httpx — Async](https://www.python-httpx.org/async/)
- [pydantic — Models](https://docs.pydantic.dev/latest/concepts/models/)
- [FastAPI — Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [SQLite — UPSERT](https://www.sqlite.org/lang_upsert.html)
- [Python — sqlite3](https://docs.python.org/3/library/sqlite3.html)
