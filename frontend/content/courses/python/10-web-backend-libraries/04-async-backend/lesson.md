---
title: "비동기 백엔드: DB·캐시·작업 큐"
summary: "비동기 DB 드라이버와 SQLAlchemy AsyncSession, Redis 캐시의 cache-aside 전략, Celery·arq·Dramatiq 계열 작업 큐와 스케줄링을 비교합니다. 재시도·멱등성·백프레셔까지 운영 기준으로 정리합니다."
duration: 60
level: 고급
tags: [python, asyncio, sqlalchemy, redis, celery, queue, backend]
requiresKey: false
objectives:
  - 비동기 DB 드라이버를 사용할 때 세션과 트랜잭션 수명을 설계할 수 있다
  - cache-aside 패턴과 TTL·무효화 전략을 구현할 수 있다
  - 작업 큐의 전달 보장과 멱등성 요구를 설명할 수 있다
  - Celery·arq·Dramatiq의 차이를 상황에 맞게 비교할 수 있다
  - 백프레셔와 데드 레터로 실패 작업을 격리할 수 있다
---

## 왜 필요한가요?

웹 요청의 대부분은 계산이 아니라 대기입니다. DB 응답을 기다리고, 외부 API를 호출하고, 캐시를 조회합니다. 동기 코드에서는 이 대기 동안 스레드가 묶입니다. 워커 수를 늘리면 메모리가 늘고, 컨텍스트 스위칭 비용도 커집니다.

비동기 백엔드는 하나의 이벤트 루프에서 많은 I/O를 동시에 기다립니다. 하지만 `async def`만 붙인다고 해결되지 않습니다. 동기 DB 드라이버를 그대로 호출하면 이벤트 루프가 막히고, 캐시를 잘못 쓰면 오래된 데이터가 남고, 작업 큐를 `BackgroundTasks`처럼 가볍게 다루면 결제 알림이 유실됩니다.

이 강의는 비동기 백엔드를 구성하는 네 가지 요소를 다룹니다.

1. **비동기 DB**: 드라이버, 세션, 트랜잭션, 연결 풀
2. **캐시**: Redis, TTL, cache-aside, 무효화
3. **작업 큐**: 브로커, 워커, 재시도, 데드 레터
4. **스케줄링**: 주기 작업, 시간대, 중복 실행 방지

예제는 `aiosqlite`, `fakeredis`, `asyncio.Queue`로 로컬에서 결정적으로 실행됩니다. Celery·Redis 서버·PostgreSQL은 개념과 배포 구성을 본문에서 다룹니다.

## 핵심 개념 1: 비동기 DB 드라이버

동기 드라이버(`psycopg2`, `sqlite3`)는 호출하는 동안 스레드를 점유합니다. 비동기 드라이버는 네트워크 대기를 이벤트 루프에 양보합니다.

| DB | 동기 드라이버 | 비동기 드라이버 |
|---|---|---|
| PostgreSQL | psycopg2, psycopg | asyncpg, psycopg async |
| SQLite | sqlite3 | aiosqlite |
| MySQL | PyMySQL | aiomysql, asyncmy |
| SQLAlchemy | `create_engine` | `create_async_engine` + `AsyncSession` |

```python
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

engine = create_async_engine(
    "postgresql+asyncpg://app:secret@db:5432/shop",
    pool_size=10,
    max_overflow=5,
    pool_pre_ping=True,
)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)

async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
```

- `create_async_engine`는 비동기 드라이버를 사용합니다. URL의 드라이버 이름을 확인합니다.
- `AsyncSession`은 동기 `Session`과 API가 다릅니다. `await session.execute(...)`, `await session.commit()`을 사용합니다.
- `expire_on_commit=False`는 커밋 후 객체 접근에서 추가 쿼리가 나가는 것을 줄입니다.
- 세션은 요청 단위로 만들고, 동시에 여러 코루틴이 같은 세션을 공유하지 않습니다.

```python
async def list_orders(session: AsyncSession, status: str) -> list[Order]:
    result = await session.scalars(
        select(Order).where(Order.status == status).order_by(Order.id)
    )
    return list(result)
```

> [!WARNING]
> `async def` 안에서 동기 `Session`이나 `requests`를 호출하면 이벤트 루프가 막힙니다. 정말 필요한 동기 호출은 `await asyncio.to_thread(...)`로 위임하되, 스레드 풀 크기와 DB 연결 수를 함께 고려합니다.

SQLite 예제에서는 `aiosqlite`를 직접 사용합니다. 운영 PostgreSQL에서는 asyncpg나 psycopg async를 쓰고, SQLAlchemy를 쓴다면 드라이버만 바꾸어 같은 ORM 코드를 유지할 수 있습니다.

### 연결 풀과 취소

비동기 드라이버도 연결 풀을 씁니다. 풀 크기는 워커 수·스레드 수와 독립적으로 정해야 합니다. API 인스턴스가 4개이고 각 풀이 20개라면 DB에는 최대 80개의 연결이 열립니다. DB의 `max_connections`와 프록시의 연결 제한을 함께 계산합니다.

요청이 취소되면 진행 중인 쿼리도 취소되어야 합니다. `asyncio.timeout`으로 감싸고, 드라이버가 취소를 지원하는지 확인합니다. 취소된 트랜잭션이 연결을 점유한 채 남으면 풀이 고갈됩니다. `finally`에서 세션을 닫고, 필요하면 `rollback()`을 호출합니다.

```python
async with asyncio.timeout(5):
    async with SessionLocal() as session:
        async with session.begin():
            await do_work(session)
```

긴 트랜잭션은 피합니다. 트랜잭션 안에서 외부 API를 기다리면 DB 연결과 잠금을 오래 잡습니다. 읽기·검증·쓰기를 나누고, 외부 호출은 트랜잭션 밖으로 뺍니다.

## 핵심 개념 2: 캐시와 cache-aside

캐시는 느린 원본 저장소 앞에 두는 빠른 저장소입니다. 가장 흔한 패턴은 **cache-aside**입니다.

1. 캐시에서 키를 조회한다.
2. 있으면 그 값을 반환한다(hit).
3. 없으면 원본에서 읽고(miss), 캐시에 TTL과 함께 저장한다.
4. 다음 요청은 캐시에서 읽는다.

```python
import json

async def get_product(redis, product_id: str, loader):
    key = f"product:{product_id}"
    cached = await redis.get(key)
    if cached is not None:
        return json.loads(cached)
    value = await loader(product_id)
    await redis.set(key, json.dumps(value, ensure_ascii=False), ex=300)
    return value
```

- TTL은 데이터의 신선도 요구와 원본 부하 사이에서 정합니다. 짧으면 원본을 자주 읽고, 길면 오래된 값을 봅니다.
- 키 이름에 버전을 넣으면 배포 시 캐시를 통째로 무효화하기 쉽습니다. 예: `v2:product:123`.
- 변경이 생기면 **DB 커밋 후** 관련 키를 삭제합니다. 커밋 전에 지우면 그 사이 다른 요청이 옛 값을 다시 채울 수 있습니다.
- 삭제 실패를 대비해 TTL을 항상 둡니다. TTL 없는 캐시는 언젠가 반드시 틀린 데이터가 됩니다.

### 캐시 스탬피드

인기 키가 만료되는 순간 수백 개 요청이 동시에 원본을 읽는 현상을 캐시 스탬피드라고 합니다. 해결책은 다음과 같습니다.

- 짧은 분산 락으로 한 요청만 원본을 읽게 합니다.
- 만료 직전에 미리 갱신합니다.
- 오래된 값을 잠시 더 제공하면서 백그라운드에서 갱신합니다.
- 원본 쿼리에 타임아웃과 동시성 제한을 둡니다.

### 무엇을 캐시하지 말아야 하나

사용자별 권한, 결제 상태, 재고처럼 **정확성이 중요한 값**은 TTL만 믿으면 안 됩니다. 캐시 무효화 이벤트를 함께 설계하거나, 원본을 항상 확인하는 경로를 둡니다. 개인정보는 캐시 키와 로그에 남기지 않습니다.

### 캐시 키 설계

키는 충돌하지 않고 설명 가능해야 합니다. `product:{id}`, `user:{id}:permissions`, `report:{날짜}:{통화}`처럼 엔터티와 범위를 드러냅니다. 버전 접두사를 붙이면 스키마가 바뀔 때 새 키 공간으로 이동할 수 있습니다. 사용자 입력을 그대로 키에 넣지 말고 정규화·해시합니다. 키가 너무 길면 메모리와 네트워크 비용이 늘고, 너무 짧으면 충돌합니다.

캐시 값에는 스키마 버전과 생성 시각을 함께 넣기도 합니다. 소비자가 이전 형식을 읽고 깨지는 것을 막고, 오래된 값을 식별할 수 있습니다. 값의 크기가 큰 목록은 통째로 캐시하지 말고 페이지·ID 목록과 상세를 나눕니다.

### 캐시 장애 시 행동

Redis가 죽었을 때 서비스 전체가 죽지 않도록 **실패 모드**를 정합니다. 캐시 읽기 실패는 원본 조회로 넘기고, 쓰기 실패는 로그만 남길 수 있습니다. 반대로 캐시가 필수인 경로라면 빠르게 실패하고 상태를 알립니다. 캐시 장애가 DB 부하 폭증으로 이어지지 않도록 원본 쿼리에 동시성 제한과 타임아웃을 둡니다.

## 핵심 개념 3: 작업 큐

요청 안에서 오래 걸리는 일을 처리하면 사용자는 기다리고, 실패하면 요청 전체가 실패합니다. 작업 큐는 일을 요청에서 분리해 워커가 비동기로 처리하게 합니다.

```mermaid
flowchart LR
    API["API 서버"] -->|"작업 등록"| B["브로커<br/>Redis·RabbitMQ"]
    B --> W1["워커 1"]
    B --> W2["워커 2"]
    W1 --> DB[("DB")]
    W2 --> DB
    W1 -->|"실패 누적"| DLQ["데드 레터 큐"]
    W2 -->|"실패 누적"| DLQ
```

- **브로커**: 작업 메시지를 보관하고 워커에 전달합니다. Redis, RabbitMQ, SQS 등이 있습니다.
- **생산자**: API가 작업을 등록합니다.
- **워커**: 메시지를 꺼내 실행합니다.
- **데드 레터 큐**: 재시도를 모두 소진한 작업을 격리합니다.

### 전달 보장

대부분의 큐는 **최소 한 번(at-least-once)** 전달을 제공합니다. 워커가 작업을 완료했지만 확인 응답을 보내기 전에 죽으면, 같은 작업이 다시 전달됩니다. 따라서 작업은 **멱등**해야 합니다.

- 작업 ID를 DB에 저장하고 이미 처리했으면 건너뜁니다.
- 결제·이메일은 외부 시스템의 멱등 키를 사용합니다.
- "정확히 한 번"을 애플리케이션만으로 보장하려 하지 말고, 중복을 견디는 설계를 합니다.

### Celery, arq, Dramatiq

| 항목 | Celery | arq | Dramatiq |
|---|---|---|---|
| 기반 | 다수 브로커 | asyncio + Redis | Redis/RabbitMQ |
| 비동기 | 부분 지원 | 네이티브 | 동기 워커, async 지원 |
| 학습 곡선 | 높음 | 낮음 | 중간 |
| 스케줄링 | beat | cron 지원 | periodiq 등 |
| 적합한 경우 | 성숙한 생태계·복잡한 라우팅 | asyncio 중심 소규모 서비스 | 단순하고 견고한 큐 |

Celery는 오래 쓰인 만큼 자료가 많지만 설정이 복잡합니다. arq는 asyncio 앱과 잘 맞고 Redis만 있으면 시작할 수 있습니다. Dramatiq은 사용법이 단순하고 재시도·미들웨어가 잘 정리되어 있습니다. 팀의 런타임과 운영 역량에 맞춰 고릅니다.

```python
# arq 스타일 개념 예시
async def send_receipt(ctx, order_id: str) -> None:
    await mailer.send(order_id)

class WorkerSettings:
    functions = [send_receipt]
    redis_settings = RedisSettings.from_dsn("redis://localhost:6379")
```

### 재시도와 데드 레터

- 일시 오류만 재시도합니다. 검증 오류·권한 오류는 재시도해도 같습니다.
- 지수 백오프와 지터를 둡니다.
- 최대 시도 횟수를 넘으면 데드 레터로 보내고 알림을 보냅니다.
- 데드 레터는 사람이 보고 재처리할 수 있는 도구와 함께 운영합니다.
- 재시도 횟수와 마지막 오류를 메트릭으로 남깁니다.

### 작업 메시지 설계

메시지에는 작업 종류, 스키마 버전, 대상 ID, 멱등 키, 생성 시각을 넣습니다. 본문 전체를 넣으면 메시지가 커지고 민감 정보가 브로커에 남습니다. 큰 데이터는 객체 저장소에 두고 참조만 전달합니다.

작업 코드는 배포 시점에 바뀝니다. 큐에 이전 버전 메시지가 남아 있을 수 있으므로 새 코드가 옛 메시지를 읽을 수 있어야 합니다. 필드를 추가할 때 기본값을 두고, 제거는 소비자가 모두 전환된 뒤에 합니다. 메시지 스키마도 API처럼 버전 관리합니다.

### 워커의 수명과 그레이스풀 종료

배포 중 워커가 갑자기 죽으면 처리 중인 작업이 다시 전달됩니다. 종료 신호를 받으면 새 작업을 받지 않고, 진행 중인 작업을 일정 시간 기다린 뒤 종료합니다. 이 시간이 지나면 강제 종료되고, 남은 작업은 다른 워커가 재처리합니다. 작업이 멱등해야 하는 이유가 여기에도 있습니다.

## 핵심 개념 4: 스케줄링

주기 작업은 "매일 새벽 3시에 리포트 생성"처럼 시간에 따라 실행됩니다.

- Celery Beat, arq cron, APScheduler, Kubernetes CronJob이 대표적입니다.
- 시간대를 명시합니다. 서버 기본 시간대에 의존하면 서머타임·배포 환경에 따라 실행 시각이 달라집니다.
- 여러 인스턴스가 동시에 같은 작업을 실행하지 않도록 분산 락을 둡니다.
- 작업이 오래 걸리면 이전 실행이 끝나기 전에 다음 실행이 시작될 수 있습니다. `max_instances` 같은 제한을 설정합니다.
- 스케줄러 자체가 단일 장애점이 되지 않도록 고가용성 구성을 검토합니다.

## 핵심 개념 5: 백프레셔와 동시성 제한

비동기라고 해서 무한히 동시에 처리해도 되는 것은 아닙니다. DB 연결, 외부 API 한도, 메모리는 유한합니다.

```python
semaphore = asyncio.Semaphore(10)

async def handle(item):
    async with semaphore:
        return await process(item)
```

- `asyncio.Queue(maxsize=100)`으로 생산 속도가 소비 속도를 앞지르지 않게 합니다.
- 워커 수와 DB 풀 크기를 맞춥니다. 워커 100개가 풀 10개를 두고 기다리면 지연만 늘어납니다.
- 외부 API의 rate limit을 지키려면 토큰 버킷이나 세마포어를 씁니다.
- 큐가 가득 차면 생산자를 기다리게 하거나, 429로 거절하거나, 작업을 축소합니다. 조용히 메모리에 쌓지 않습니다.

## 핵심 개념 6: 일관성 패턴

DB 저장과 메시지 발행을 한 트랜잭션으로 묶을 수 없으면 불일치가 생깁니다. 주문은 저장됐는데 알림 메시지는 발행되지 않을 수 있습니다.

**아웃박스(outbox) 패턴**은 같은 DB 트랜잭션에 `outbox` 테이블을 쓰고, 별도 프로세스가 미발행 메시지를 읽어 브로커에 보냅니다. 발행에 성공하면 표시합니다. 최소 한 번 전달이므로 소비자는 멱등해야 합니다.

**멱등 키**는 API 요청과 작업 메시지 양쪽에 둡니다. 같은 주문 생성 요청이 재시도되어도 하나의 주문만 만들어야 합니다.

## 실무에서는

**비동기 경계를 명확히 합니다.** API는 비동기, 워커는 동기/비동기 중 하나로 통일합니다. 같은 코드베이스에서 두 모델을 섞으면 세션·연결·취소 전파가 꼬입니다.

**캐시는 관측 가능하게 만듭니다.** hit/miss 비율, eviction, TTL 만료, 원본 지연을 메트릭으로 봅니다. hit율이 낮으면 키 설계나 TTL을 의심합니다.

**큐의 적체를 봅니다.** 대기 작업 수, 가장 오래된 작업의 나이, 처리량, 실패율, 재시도 분포를 대시보드에 둡니다. 적체는 장애의 초기 신호입니다.

**작업에 타임아웃을 둡니다.** 워커가 무한히 매달리면 큐가 막힙니다. 외부 호출과 전체 작업에 데드라인을 설정하고, 취소를 전파합니다.

**배포와 마이그레이션을 조율합니다.** 새 코드가 새 스키마를 요구하면 워커와 API를 동시에 바꾸기 어렵습니다. expand-contract 방식으로 컬럼을 추가하고, 양쪽이 호환되는 기간을 둡니다.

**흔한 실수**를 정리합니다.

- `async def` 안에서 동기 DB·HTTP를 호출합니다.
- 캐시 TTL 없이 영구 저장합니다.
- DB 커밋 전에 캐시를 무효화합니다.
- 작업을 멱등하지 않게 만들어 재전달 시 중복 처리합니다.
- 재시도 불가능한 오류를 계속 재시도합니다.
- 데드 레터를 만들고 아무도 보지 않습니다.
- 워커 수와 연결 풀 크기를 무시합니다.
- 시간대를 지정하지 않고 새벽 작업을 예약합니다.

## 정리

- 비동기 DB는 전용 드라이버와 `AsyncSession`을 쓰고, 세션을 요청 단위로 분리합니다.
- 캐시는 cache-aside와 TTL을 기본으로 하고, 커밋 후 무효화합니다.
- 작업 큐는 최소 한 번 전달을 전제로 작업을 멱등하게 만듭니다.
- Celery·arq·Dramatiq은 런타임과 운영 역량에 맞춰 선택합니다.
- 스케줄링은 시간대·중복 실행·장시간 작업을 명시적으로 다룹니다.
- 백프레셔와 데드 레터, 아웃박스로 유한한 자원과 일관성을 지킵니다.

## 다음 강의 예고

다음 강의 [스크래핑과 자동화](/courses/python/10-web-backend-libraries/05-scraping-automation)에서는 BeautifulSoup으로 HTML을 파싱하고, 페이지네이션·중복 제거·예의 바른 수집 속도를 설계합니다. Playwright가 필요한 순간과 그 비용도 다룹니다.

## 더 읽을거리

- [SQLAlchemy asyncio 문서](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [aiosqlite 문서](https://aiosqlite.amelia.com/)
- [Redis — 캐싱 패턴](https://redis.io/docs/manual/patterns/)
- [Celery 문서](https://docs.celeryq.dev/)
- [arq 문서](https://arq-docs.helpmanual.io/)
- [Dramatiq 문서](https://dramatiq.io/)
