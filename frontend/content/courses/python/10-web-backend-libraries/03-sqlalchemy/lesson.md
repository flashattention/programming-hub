---
title: "SQLAlchemy: 세션·관계·N+1"
summary: "SQLAlchemy 2.0 스타일로 SQL을 안전하게 실행하고 ORM 모델과 세션, 트랜잭션, 관계 로딩을 다룹니다. selectinload로 N+1을 줄이고 Alembic 마이그레이션과 SQLite 테스트까지 정리합니다."
duration: 65
level: 중급
tags: [python, sqlalchemy, orm, sqlite, alembic, database]
requiresKey: false
objectives:
  - Core와 ORM의 역할 차이를 설명하고 상황에 맞게 선택할 수 있다
  - 세션 수명과 트랜잭션 경계를 설계해 부분 반영을 막을 수 있다
  - 관계 로딩 전략을 이해하고 selectinload로 N+1을 줄일 수 있다
  - SQLite 인메모리 DB로 저장소 계층을 테스트할 수 있다
  - Alembic 마이그레이션의 필요성과 운영 절차를 설명할 수 있다
---

## 왜 필요한가요?

처음에는 문자열 SQL로 충분해 보입니다. 하지만 서비스가 커지면 같은 테이블을 여러 곳에서 조회하고, 컬럼 이름이 바뀌고, 트랜잭션 경계가 흐려집니다. f-string으로 SQL을 조립하다 보면 SQL 인젝션이 생기고, 세션을 닫지 않아 연결이 새고, 관계를 순회할 때마다 쿼리가 추가로 나가는 N+1 문제가 발생합니다.

SQLAlchemy는 파이썬에서 가장 널리 쓰이는 SQL 도구 키트입니다. 두 가지 사용 방식이 있습니다.

- **Core**: SQL을 파이썬 식으로 표현하고 명시적으로 실행합니다. 쿼리 결과는 행(row)입니다.
- **ORM**: 테이블을 클래스에 매핑하고 객체를 다룹니다. 관계와 변경 추적을 제공합니다.

어느 쪽이 더 좋은 것이 아니라 **역할이 다릅니다**. 복잡한 집계·대량 처리·리포트는 Core가 명확하고, 도메인 객체를 다루는 쓰기 경로는 ORM이 편합니다. 이 강의는 두 방식을 함께 쓰면서 세션·트랜잭션·관계 로딩·마이그레이션을 실무 기준으로 정리합니다.

## 핵심 개념 1: Engine, Connection, Session

SQLAlchemy의 실행 계층은 세 단계로 나뉩니다.

| 계층 | 역할 | 수명 |
|---|---|---|
| `Engine` | DB 방언·연결 풀·설정 | 애플리케이션 전체 |
| `Connection` | 실제 SQL 실행 단위 | 짧게, 필요할 때 |
| `Session` | ORM 작업 단위(Unit of Work) | 요청 또는 유스케이스 |

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

engine = create_engine(
    "sqlite+pysqlite:///./shop.db",
    pool_pre_ping=True,
    echo=False,
)

with Session(engine) as session:
    ...
```

`Session`은 트랜잭션을 시작하고, 변경된 객체를 추적하다가 `commit()`에서 한 번에 반영합니다. `close()`는 세션을 정리하고 연결을 풀에 돌려줍니다. FastAPI에서는 보통 요청 하나에 세션 하나를 주입하고, 응답 후 닫습니다.

```python
def get_session():
    with Session(engine) as session:
        yield session
```

> [!WARNING]
> 세션을 전역으로 하나 만들어 모든 요청이 공유하면 스레드 안전성과 트랜잭션 격리가 깨집니다. 세션은 스레드에 안전하지 않으므로 요청·작업 단위로 만듭니다.

## 핵심 개념 2: Core로 SQL 실행하기

Core에서는 `text()`로 파라미터 바인딩을 사용합니다. 문자열 보간은 쓰지 않습니다.

```python
from sqlalchemy import text

with engine.begin() as conn:
    conn.execute(
        text("INSERT INTO orders (id, customer_id, amount_cents, status) "
             "VALUES (:id, :customer_id, :amount, :status)"),
        {"id": "ORD-1", "customer_id": 1, "amount": 10000, "status": "paid"},
    )

with engine.connect() as conn:
    rows = conn.execute(
        text("SELECT status, SUM(amount_cents) AS total "
             "FROM orders GROUP BY status ORDER BY total DESC")
    ).all()
    for status, total in rows:
        print(status, total)
```

- `:name` 파라미터는 드라이버가 안전하게 이스케이프합니다.
- `engine.begin()`은 블록을 트랜잭션으로 감싸고, 예외가 나면 자동 롤백합니다.
- `engine.connect()`는 읽기처럼 자동 커밋이 필요 없는 작업에 씁니다. 쓰기는 `begin()`을 명시합니다.
- 결과는 `Row` 객체이며 튜플처럼 언패킹할 수 있습니다.

SQLAlchemy 2.0 스타일의 `select()`를 쓰면 SQL 문자열 없이도 표현할 수 있습니다.

```python
from sqlalchemy import select, func

stmt = (
    select(Order.status, func.sum(Order.amount_cents).label("total"))
    .group_by(Order.status)
    .order_by(func.sum(Order.amount_cents).desc())
)
with Session(engine) as session:
    for status, total in session.execute(stmt):
        print(status, total)
```

Core는 ORM 모델 없이 테이블 객체나 컬럼으로도 사용할 수 있습니다. 대량 insert·복잡한 윈도 함수·리포트 쿼리는 Core가 읽기 쉽고 성능 예측도 쉽습니다.

## 핵심 개념 3: ORM 모델과 관계

2.0 스타일 모델은 `DeclarativeBase`와 `Mapped`를 사용합니다.

```python
from sqlalchemy import ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(index=True)
    orders: Mapped[list["Order"]] = relationship(back_populates="customer")

class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    amount_cents: Mapped[int]
    status: Mapped[str] = mapped_column(default="pending")
    customer: Mapped[Customer] = relationship(back_populates="orders")
```

- `Mapped[T]`는 타입과 NULL 가능성을 함께 표현합니다. `Mapped[str | None]`은 nullable 컬럼입니다.
- `mapped_column`에 `index=True`, `unique=True`, `default=`를 지정합니다.
- `relationship`은 양방향 관계에서 `back_populates`로 연결합니다.
- 테이블 이름과 컬럼 이름을 명시하면 마이그레이션과 운영 SQL에서 예측 가능합니다.

```mermaid
erDiagram
    CUSTOMER ||--o{ ORDER : places
    ORDER ||--|{ ORDER_ITEM : contains
    CUSTOMER {
        int id PK
        string name
    }
    ORDER {
        int id PK
        int customer_id FK
        int amount_cents
        string status
    }
    ORDER_ITEM {
        int id PK
        int order_id FK
        int quantity
    }
```

관계의 방향과 카디널리티를 먼저 그려 두면 어떤 FK와 인덱스가 필요한지 보입니다. 다대다 관계는 연결 테이블을 명시적으로 두는 편이 운영에서 이해하기 쉽습니다.

## 핵심 개념 4: 세션과 트랜잭션 경계

쓰기 작업은 하나의 유스케이스 안에서 원자적이어야 합니다. 주문 생성과 재고 차감이 따로 커밋되면 한쪽만 반영된 상태가 생깁니다.

```python
from sqlalchemy.orm import Session

def transfer(session: Session, from_id: int, to_id: int, amount: int) -> None:
    if amount <= 0:
        raise ValueError("금액은 1 이상이어야 합니다")
    source = session.get(Account, from_id)
    target = session.get(Account, to_id)
    if source is None or target is None:
        raise LookupError("계좌를 찾을 수 없습니다")
    if source.balance_cents < amount:
        raise ValueError("잔액이 부족합니다")
    source.balance_cents -= amount
    target.balance_cents += amount

with Session(engine) as session:
    with session.begin():
        transfer(session, 1, 2, 2000)
    # 블록을 정상 종료하면 commit, 예외면 rollback
```

- `session.begin()`은 트랜잭션을 시작하고 블록 종료 시 커밋합니다.
- 예외가 나면 롤백되므로 부분 반영이 없습니다.
- `session.flush()`는 SQL을 보내지만 커밋은 하지 않습니다. ID가 필요할 때 씁니다.
- `session.refresh(obj)`는 DB의 최신 값을 다시 읽습니다.
- 읽기 전용 쿼리도 세션을 열었다면 닫아야 합니다.

> [!TIP]
> 트랜잭션 안에서 외부 API를 호출하지 마세요. 외부 호출이 느리면 DB 잠금이 길어지고, 외부는 성공했는데 DB는 롤백되는 불일치가 생깁니다. 외부 호출은 트랜잭션 밖에서 하고, 결과를 저장하는 짧은 트랜잭션을 따로 엽니다.

## 핵심 개념 5: N+1과 로딩 전략

ORM에서 가장 흔한 성능 문제는 N+1입니다. 고객 100명을 조회한 뒤 각 고객의 주문에 접근하면, 고객 조회 1번 + 주문 조회 100번이 나갑니다.

```python
customers = session.scalars(select(Customer)).all()   # 1번
for customer in customers:
    print(customer.name, len(customer.orders))        # 고객마다 1번
```

해결은 필요한 관계를 **미리** 로딩하는 것입니다.

```python
from sqlalchemy.orm import selectinload

stmt = select(Customer).options(selectinload(Customer.orders))
customers = session.scalars(stmt).all()
```

| 전략 | 쿼리 수 | 특징 |
|---|---|---|
| lazy (기본) | 1 + N | 접근 시점에 쿼리, 직렬화·루프에서 폭발 |
| `selectinload` | 1 + 1 | 부모 ID를 모아 IN 쿼리, 컬렉션에 적합 |
| `joinedload` | 1 | JOIN으로 함께 조회, 단일 행·다대일에 적합 |
| `subqueryload` | 2 | 서브쿼리 방식, 특수한 경우 |
| `raiseload` | - | 지연 로딩을 금지해 실수를 조기에 발견 |

`selectinload`는 컬렉션에, `joinedload`는 다대일 관계에 주로 씁니다. `joinedload`로 컬렉션을 조회하면 부모 행이 중복되어 결과가 부풀 수 있으므로 `unique()` 처리가 필요합니다.

```python
stmt = (
    select(Customer)
    .options(selectinload(Customer.orders))
    .order_by(Customer.id)
)
```

운영에서는 SQL 로그를 켜고 요청당 쿼리 수를 관찰합니다. 같은 모양의 쿼리가 반복되면 N+1을 의심합니다. `echo=True`는 개발에서만 사용하고, 운영에서는 구조화 로그와 APM으로 느린 쿼리를 봅니다.

## 핵심 개념 6: Alembic 마이그레이션

모델을 바꿨다고 운영 DB가 자동으로 바뀌지 않습니다. Alembic은 스키마 변경을 버전 파일로 남기고 적용·되돌리기를 관리합니다.

```bash
alembic init migrations
alembic revision --autogenerate -m "add order status index"
alembic upgrade head
alembic downgrade -1
```

- `env.py`에서 `target_metadata = Base.metadata`를 연결합니다.
- `--autogenerate`는 모델과 DB의 차이를 초안으로 만들 뿐, 항상 검토해야 합니다. 컬럼 이름 변경·타입 축소·데이터 이전은 자동으로 안전하게 처리되지 않습니다.
- 운영 적용 전에 백업과 롤백 계획을 세웁니다.
- 여러 인스턴스가 동시에 마이그레이션을 실행하지 않도록 배포 파이프라인에서 한 번만 실행합니다.
- 마이그레이션 파일은 코드와 함께 버전 관리합니다.

> [!CAUTION]
> `Base.metadata.create_all()`은 개발·테스트의 편의 도구입니다. 운영 스키마 변경을 `create_all()`로 처리하면 기존 테이블의 컬럼 변경이 반영되지 않습니다.

## 핵심 개념 7: SQLite로 저장소 테스트

SQLite 인메모리 DB는 빠르고 격리된 테스트에 적합합니다. 다만 연결마다 DB가 달라지지 않도록 `StaticPool`을 사용합니다.

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

engine = create_engine(
    "sqlite+pysqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
Base.metadata.create_all(engine)
TestingSession = sessionmaker(bind=engine, expire_on_commit=False)
```

- `StaticPool`은 모든 세션이 같은 인메모리 연결을 공유하게 합니다.
- `check_same_thread=False`는 테스트 클라이언트의 스레드에서도 접근하게 합니다.
- 테스트마다 테이블을 만들고 지우거나, 트랜잭션을 롤백하는 fixture를 씁니다.
- SQLite와 운영 PostgreSQL은 타입·동시성·SQL 문법이 다릅니다. 핵심 쿼리는 운영과 같은 DB에서 통합 테스트합니다.

▶ 오른쪽 IDE의 examples/02_orm_relationships.py 를 실행해 보세요. 지연 로딩과 `selectinload`의 쿼리 수 차이를 직접 확인할 수 있습니다.

## 실무에서는

**조회는 Core, 쓰기는 ORM**이라는 식으로 기계적으로 나누기보다, 팀의 일관성을 우선합니다. 한 기능 안에서 ORM으로 객체를 다루고, 복잡한 목록·집계만 Core로 내려가는 방식이 흔합니다.

**세션 수명을 요청과 맞춥니다.** FastAPI 의존성에서 세션을 열고 `yield` 뒤에 닫습니다. 백그라운드 작업은 요청 세션을 재사용하지 말고 새 세션을 엽니다.

**인덱스를 쿼리와 함께 설계합니다.** FK, 자주 필터링하는 상태·날짜, 정렬 기준에 인덱스를 둡니다. 인덱스는 읽기를 빠르게 하지만 쓰기와 저장 공간을 늘립니다.

**대량 작업은 청크로 나눕니다.** 수십만 건을 한 트랜잭션에 넣으면 로그와 잠금이 커집니다. `bulk_insert_mappings`나 Core insert를 청크 단위로 실행합니다.

**N+1을 테스트로 잡습니다.** 쿼리 수를 세는 이벤트 리스너를 테스트에 넣으면, 목록 API가 고객 수에 비례해 쿼리를 늘리는 회귀를 막을 수 있습니다.

**흔한 실수**를 정리합니다.

- f-string으로 SQL을 조립합니다.
- 세션을 닫지 않거나 전역으로 공유합니다.
- `commit()`을 곳곳에서 호출해 트랜잭션 경계를 흐립니다.
- 관계를 루프에서 접근해 N+1을 만듭니다.
- `create_all()`을 운영 마이그레이션으로 씁니다.
- SQLite 테스트만 믿고 PostgreSQL의 동작을 가정합니다.
- `expire_on_commit=True` 상태에서 커밋 후 객체에 접근해 추가 쿼리를 유발합니다.

## 정리

- Engine은 앱 전체, Session은 요청·유스케이스 단위로 관리합니다.
- Core는 명시적 SQL과 대량·집계에, ORM은 도메인 객체와 관계에 적합합니다.
- 쓰기 작업은 하나의 트랜잭션으로 묶고, 외부 호출은 트랜잭션 밖에 둡니다.
- N+1은 `selectinload`·`joinedload`로 해결하고, 쿼리 수를 테스트로 관찰합니다.
- 스키마 변경은 Alembic으로 버전 관리하고, 운영 적용 전에 검토합니다.
- SQLite 인메모리와 `StaticPool`로 저장소 계층을 빠르게 테스트합니다.

## 다음 강의 예고

다음 강의 [비동기 백엔드](/courses/python/10-web-backend-libraries/04-async-backend)에서는 async DB 드라이버, Redis 캐시, 작업 큐와 스케줄링을 다룹니다. 동기 세션을 비동기 코드에 섞을 때 생기는 문제와 해결도 함께 봅니다.

## 더 읽을거리

- [SQLAlchemy 2.0 문서](https://docs.sqlalchemy.org/en/20/)
- [SQLAlchemy ORM — Relationship Loading](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html)
- [Alembic 문서](https://alembic.sqlalchemy.org/)
- [SQLAlchemy — Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)
- [Use The Index, Luke](https://use-the-index-luke.com/)
