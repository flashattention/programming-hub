---
title: "데이터베이스 — rusqlite 실전"
summary: "rusqlite 로 SQLite 에 스키마를 만들고 파라미터 바인딩·조회·트랜잭션·UPSERT 를 실행하며, 오류를 도메인 오류로 매핑하는 법을 배웁니다. sqlx·Diesel·SeaORM 의 선택 기준과 커넥션 풀·마이그레이션·인덱스 같은 운영 주제도 정리합니다."
duration: 65
level: 중급
tags: [rust, sqlite, rusqlite, sql, transaction, sqlx, database]
requiresKey: false
objectives:
  - "rusqlite Connection 으로 스키마를 만들고 params! 로 안전하게 값을 바인딩할 수 있다"
  - "query_row·query_map·OptionalExtension 으로 단일 값과 여러 행을 조회할 수 있다"
  - "트랜잭션으로 여러 SQL 을 원자적으로 실행하고 실패 시 롤백할 수 있다"
  - "QueryReturnedNoRows·ConstraintViolation 등 rusqlite 오류를 도메인 오류로 매핑할 수 있다"
  - "sqlx·Diesel·SeaORM·rusqlite 를 동기/비동기·검증 방식·생태계 기준으로 비교할 수 있다"
---

## 왜 필요한가요?

Rust 서비스에서 데이터는 결국 어딘가에 저장됩니다. 파일로 저장하면 동시 쓰기에서 깨지고, 메모리에만 두면 재시작과 함께 사라집니다. 데이터베이스는 동시성, 내구성, 질의를 한 번에 해결합니다.

Rust 에서 데이터베이스를 다루는 방법은 크게 두 갈래입니다. **동기 드라이버**(rusqlite, postgres, mysql)를 직접 쓰거나, **비동기 추상화**(sqlx, SeaORM, diesel-async)를 쓰는 것입니다. 이 선택은 런타임 구조와 배포 방식에 영향을 줍니다. SQLite 를 임베디드로 쓰면 서버가 필요 없고 파일 하나로 끝나지만, 쓰기 동시성이 제한됩니다. PostgreSQL 을 쓰면 확장성은 좋지만 운영 부담이 생깁니다.

이번 강의는 **rusqlite** 로 시작합니다. 이유는 세 가지입니다. 첫째, SQL 을 그대로 쓰므로 데이터베이스가 어떻게 동작하는지 배우기 좋습니다. 둘째, 메모리 데이터베이스로 테스트가 빠르고 결정적입니다. 셋째, 나중에 sqlx 로 옮겨도 SQL 과 스키마 지식이 그대로 쓰입니다. ORM 이 감춰 주는 것을 먼저 이해하면, ORM 이 만든 쿼리가 왜 느린지도 판단할 수 있습니다.

현업에서 자주 만나는 문제도 함께 다룹니다. 트랜잭션 없이 두 테이블을 갱신해 데이터가 어긋나는 문제, 문자열 포매팅으로 SQL 을 만들어 생기는 주입 취약점, `unwrap` 으로 "없는 행"과 "DB 장애"를 구분하지 못하는 문제입니다. 이 강의를 마치면 작은 저장소 계층을 스스로 설계할 수 있습니다.

## 핵심 개념 1: Connection 과 스키마

rusqlite 는 SQLite C 라이브러리를 감싼 동기 드라이버입니다. `Connection` 이 데이터베이스 연결 하나를 나타냅니다.

```rust
use rusqlite::{Connection, Result};

let conn = Connection::open_in_memory()?;      // 테스트용 메모리 DB
let conn = Connection::open("shop.db")?;       // 파일 DB
```

스키마는 `execute_batch` 로 여러 문장을 한 번에 실행합니다.

```rust
conn.execute_batch(
    "
    PRAGMA foreign_keys = ON;

    CREATE TABLE customers (
        id    INTEGER PRIMARY KEY,
        name  TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE
    );

    CREATE TABLE orders (
        id          INTEGER PRIMARY KEY,
        customer_id INTEGER NOT NULL REFERENCES customers(id),
        total_cents INTEGER NOT NULL CHECK (total_cents >= 0),
        status      TEXT NOT NULL DEFAULT 'pending'
    );
    ",
)?;
```

SQLite 의 타입은 동적이지만, 컬럼에 선언한 타입은 **선호 타입(affinity)** 으로 쓰입니다. `INTEGER PRIMARY KEY` 는 rowid 별칭이 되어 자동 증가합니다. `TEXT NOT NULL UNIQUE` 는 빈 문자열은 허용하지만 중복은 막습니다. `CHECK` 제약은 애플리케이션 검증을 한 번 더 단단하게 만듭니다.

`PRAGMA foreign_keys = ON` 은 **연결마다** 설정해야 합니다. SQLite 는 기본적으로 외래 키를 강제하지 않습니다. 커넥션 풀을 쓰면 새 연결마다 설정해야 하므로, 풀의 `on_acquire` 훅이나 연결 초기화 함수에 넣습니다.

> [!NOTE]
> `:memory:` 데이터베이스는 연결이 닫히면 사라집니다. 테스트마다 새 `Connection` 을 만들면 서로 영향을 주지 않아 병렬 테스트에 안전합니다. 여러 연결이 같은 메모리 DB 를 공유하려면 `file:memdb1?mode=memory&cache=shared` 같은 URI 를 씁니다.

## 핵심 개념 2: 파라미터 바인딩과 조회

SQL 에 값을 넣을 때 문자열을 이어 붙이면 **SQL 주입**에 노출됩니다. rusqlite 는 플레이스홀더와 `params!` 매크로로 값을 바인딩합니다.

```rust
use rusqlite::params;

conn.execute(
    "INSERT INTO customers (id, name, email) VALUES (?1, ?2, ?3)",
    params![1, "김서연", "seoyeon@example.com"],
)?;
```

`?1`·`?2` 는 위치 기반이고, `?` 만 써도 순서대로 매핑됩니다. 이름 기반은 `:name` 과 `named_params!` 를 씁니다. 값은 `ToSql` 을 구현한 타입이면 되고, 조회 결과는 `FromSql` 로 꺼냅니다.

```rust
let name: String = conn.query_row(
    "SELECT name FROM customers WHERE id = ?1",
    params![1],
    |row| row.get(0),
)?;
```

여러 행은 `prepare` 로 문장을 만든 뒤 `query_map` 으로 이터레이터를 얻습니다.

```rust
let mut stmt = conn.prepare(
    "SELECT o.id, c.name, o.total_cents
     FROM orders o JOIN customers c ON c.id = o.customer_id
     ORDER BY o.id",
)?;

let rows = stmt.query_map([], |row| {
    Ok((row.get::<_, i64>(0)?, row.get::<_, String>(1)?, row.get::<_, i64>(2)?))
})?;

for row in rows {
    let (id, customer, total) = row?;
    println!("{id} {customer} {total}");
}
```

`query_map` 의 클로저는 `rusqlite::Result<T>` 를 돌려줘야 합니다. 인덱스 대신 컬럼 이름으로 꺼낼 수도 있습니다. `row.get::<_, i64>("id")` 는 이름 조회를 지원하지만, 인덱스보다 약간 느릴 수 있습니다.

자주 쓰는 메서드를 정리하면 다음과 같습니다.

| 메서드 | 용도 | 반환 |
|---|---|---|
| `execute` | INSERT·UPDATE·DELETE | 변경된 행 수 |
| `execute_batch` | 여러 문장 | 없음 |
| `query_row` | 정확히 한 행 | `Result<T>` |
| `prepare` + `query_map` | 여러 행 | 이터레이터 |
| `query_row(...).optional()` | 0 또는 1행 | `Result<Option<T>>` |
| `last_insert_rowid` | 방금 넣은 rowid | `i64` |

`query_row` 는 0행이면 `QueryReturnedNoRows`, 2행 이상이면 첫 행만 사용합니다. "없을 수 있음"을 표현하려면 `OptionalExtension` 을 가져와 `.optional()` 을 붙입니다. `unwrap` 으로 None 을 처리하지 않는 것이 핵심입니다.

## 핵심 개념 3: 트랜잭션

트랜잭션은 여러 SQL 을 하나의 원자적 단위로 묶습니다. 계좌 이체처럼 "A 에서 빼고 B 에 더한다"는 두 문장이 모두 성공하거나 모두 실패해야 합니다.

```rust
let tx = conn.transaction()?;
tx.execute("UPDATE inventory SET qty = qty - ?1 WHERE sku = ?2", params![3, "KB-01"])?;
tx.execute("UPDATE inventory SET qty = qty + ?1 WHERE sku = ?2", params![3, "MS-02"])?;
tx.commit()?;
```

`transaction()` 은 `&mut Connection` 을 필요로 합니다. `tx.commit()` 을 부르면 COMMIT, `tx` 가 스코프를 벗어나 그냥 drop 되면 ROLLBACK 입니다. 그래서 중간에 `?` 로 반환해도 부분 반영이 되지 않습니다.

```rust
fn transfer(conn: &mut Connection, from: &str, to: &str, qty: i64) -> Result<bool> {
    if qty <= 0 {
        return Ok(false);
    }
    let tx = conn.transaction()?;
    let from_qty: Option<i64> = tx
        .query_row("SELECT qty FROM inventory WHERE sku = ?1", params![from], |r| r.get(0))
        .optional()?;
    let Some(from_qty) = from_qty else { return Ok(false); };
    if from_qty < qty {
        return Ok(false); // tx drop → 롤백
    }
    // ... UPDATE 두 번, tx.commit()
    Ok(true)
}
```

```mermaid
sequenceDiagram
    participant H as 핸들러
    participant C as Connection
    participant D as SQLite
    H->>C: transaction()
    C->>D: BEGIN
    H->>D: UPDATE ... -qty
    H->>D: UPDATE ... +qty
    alt 모두 성공
        H->>C: commit()
        C->>D: COMMIT
    else 오류 또는 조기 반환
        H->>C: drop(tx)
        C->>D: ROLLBACK
    end
```

SQLite 의 기본 트랜잭션은 **DEFERRED** 입니다. 첫 읽기에서 공유 락을, 첫 쓰기에서 예약 락을 잡습니다. 그래서 읽고 나서 쓰는 트랜잭션이 동시에 여러 개 있으면 `SQLITE_BUSY` 가 날 수 있습니다. 즉시 쓰기 락을 잡으려면 `BEGIN IMMEDIATE` 를 씁니다. rusqlite 는 `TransactionBehavior::Immediate` 로 지정합니다.

```rust
use rusqlite::TransactionBehavior;

let tx = conn.transaction_with_behavior(TransactionBehavior::Immediate)?;
```

`busy_timeout` 도 함께 설정하면 락 대기 시간을 줄일 수 있습니다.

```rust
conn.busy_timeout(std::time::Duration::from_secs(5))?;
```

> [!WARNING]
> 트랜잭션 안에서 외부 API 를 호출하거나 오래 걸리는 계산을 하지 않습니다. 락을 오래 잡으면 다른 요청이 대기하고, SQLite 에서는 쓰기 전체가 막힙니다. 필요한 데이터를 먼저 읽고, 외부 작업을 한 뒤, 짧은 트랜잭션으로 저장합니다.

## 핵심 개념 4: UPSERT, 준비된 문장, 제약 오류

같은 키가 있으면 갱신하고 없으면 삽입하는 **UPSERT** 는 SQLite 에서 `ON CONFLICT` 로 씁니다.

```rust
conn.execute(
    "INSERT INTO products (sku, name, price) VALUES (?1, ?2, ?3)
     ON CONFLICT(sku) DO UPDATE SET name = excluded.name, price = excluded.price",
    params![sku, name, price],
)?;
```

`excluded` 는 삽입하려던 새 값을 가리킵니다. "있으면 카운트 증가"처럼 상대 값을 쓰려면 `qty = qty + excluded.qty` 로 적습니다. 이때 `qty` 는 기존 행, `excluded.qty` 는 새 값입니다.

반복문에서 SQL 을 실행할 때는 `prepare` 로 문장을 한 번만 만들고 재사용합니다.

```rust
let mut stmt = conn.prepare("INSERT INTO products (sku, name, price) VALUES (?1, ?2, ?3)")?;
for product in products {
    stmt.execute(params![product.sku, product.name, product.price])?;
}
```

문장 준비에는 SQL 파싱과 계획 수립 비용이 듭니다. 수천 건을 넣을 때 매번 `execute` 로 문자열을 넘기면 그 비용이 반복됩니다. 준비된 문장을 재사용하면 상당히 빨라집니다. 여러 건을 한 번에 넣을 때는 트랜잭션으로 묶어야 커밋 비용도 줄어듭니다.

오류는 종류를 구분해 처리합니다.

```rust
use rusqlite::{Error, ErrorCode};

match conn.execute("INSERT INTO products (sku, name, price) VALUES ('X','X',0)", []) {
    Err(Error::SqliteFailure(err, _)) if err.code == ErrorCode::ConstraintViolation => {
        // CHECK·UNIQUE·FOREIGN KEY 위반
    }
    Err(Error::QueryReturnedNoRows) => { /* 조회 결과 없음 */ }
    Err(other) => return Err(other.into()),
    Ok(_) => {}
}
```

`QueryReturnedNoRows` 는 오류라기보다 "결과 없음"인 경우가 많습니다. 조회 API 에서는 `.optional()` 로 `None` 으로 바꾸고, 정말 예상 밖일 때만 오류로 올립니다. `ConstraintViolation` 은 사용자 입력 오류(409 또는 422)로 매핑할 수 있습니다.

## 핵심 개념 5: 어떤 라이브러리를 고를까

Rust 데이터베이스 생태계는 목적에 따라 나뉩니다.

| 라이브러리 | 실행 방식 | 쿼리 검증 | 적합한 상황 |
|---|---|---|---|
| rusqlite | 동기 | 런타임 | 임베디드 SQLite, CLI, 테스트 |
| sqlx | 비동기 | 컴파일 타임(선택) | tokio 서비스, PostgreSQL/MySQL/SQLite |
| Diesel | 동기 DSL | 컴파일 타임 | 타입 안전한 쿼리 빌더, 기존 동기 서비스 |
| SeaORM | 비동기 ORM | 런타임 | 엔티티 중심 개발, 빠른 CRUD |
| diesel-async | 비동기 | 컴파일 타임 | Diesel 을 async 런타임에서 |

**sqlx** 는 `query!` 매크로로 SQL 을 컴파일할 때 실제 DB 에 준비해 결과 타입을 검사합니다. 오타나 컬럼 타입 불일치를 빌드에서 잡을 수 있지만, 빌드 환경에 DB 가 필요합니다. CI 에서는 `DATABASE_URL` 을 두거나 `cargo sqlx prepare` 로 만든 오프라인 메타데이터를 커밋합니다.

**Diesel** 은 DSL 로 쿼리를 작성해 컴파일 타임에 검증합니다. 스키마 파일과 모델이 강하게 결합되어 리팩터링이 안전하지만, 복잡한 SQL 은 `sql_query` 로 내려가야 합니다. 전통적으로 동기이며, async 런타임에서는 `diesel-async` 를 함께 씁니다.

**SeaORM** 은 엔티티와 관계를 정의하고 `find`·`insert` 같은 메서드로 CRUD 를 작성합니다. 생산성이 높지만, 생성되는 SQL 을 확인하지 않으면 N+1 이나 불필요한 조인이 생깁니다. `tracing` 으로 쿼리 로그를 켜 두는 것이 좋습니다.

**rusqlite** 는 SQLite 전용이며 동기입니다. 서버 없이 동작하고 배포가 단순해 CLI·데스크톱·테스트에 적합합니다. tokio 서비스에서 무거운 SQLite 작업을 한다면 `tokio::task::spawn_blocking` 으로 감싸 이벤트 루프를 막지 않아야 합니다.

선택 기준을 요약하면 다음과 같습니다.

```mermaid
flowchart TD
    A["데이터 저장이 필요한가?"] --> B{"서버 없이<br/>파일 하나로 충분한가?"}
    B -->|예| C["rusqlite"]
    B -->|아니오| D{"동기 코드베이스인가?"}
    D -->|예| E["Diesel"]
    D -->|아니오| F{"SQL 을 직접 쓰고<br/>컴파일 검증을 원하는가?"}
    F -->|예| G["sqlx"]
    F -->|아니오| H["SeaORM"]
```

어떤 도구를 고르든 **SQL 과 인덱스는 알아야 합니다.** ORM 이 만든 쿼리가 느릴 때 결국 `EXPLAIN QUERY PLAN` 을 읽어야 하기 때문입니다.

## 핵심 개념 6: 풀, 마이그레이션, 운영

서비스는 요청마다 연결을 새로 열지 않습니다. 연결 생성 비용과 DB 의 최대 연결 수 때문에 **커넥션 풀**을 씁니다.

- **sqlx**: `PgPool`·`SqlitePool` 이 내장되어 있습니다.
- **rusqlite**: `r2d2` + `r2d2_sqlite`, `deadpool-sqlite`, `bb8` 등을 조합합니다.
- **Diesel**: `r2d2-diesel` 또는 `deadpool`.

풀 크기는 "많을수록 좋다"가 아닙니다. DB 의 `max_connections` 를 넘으면 연결이 거부되고, 애플리케이션 스레드 수와도 맞아야 합니다. 대략적인 출발점은 CPU 코어 수의 2~4배지만, 실제로는 부하 테스트로 정합니다.

스키마 변경은 **마이그레이션**으로 관리합니다. SQL 파일을 번호순으로 두고 적용 이력을 테이블에 남깁니다.

```text
migrations/
  0001_create_customers.sql
  0002_add_orders.sql
  0003_add_order_status_index.sql
```

sqlx 는 `sqlx migrate add`·`sqlx migrate run`, Diesel 은 `diesel migration generate`·`diesel migration run` 을 제공합니다. rusqlite 는 `rusqlite_migration` 같은 크레이트를 쓰거나 직접 `schema_migrations` 테이블을 관리합니다. 중요한 원칙은 **이미 적용된 마이그레이션을 수정하지 않는 것**입니다. 운영 DB 에는 적용되었지만 개발 DB 에는 다른 내용이 들어가 불일치가 생깁니다. 변경은 새 마이그레이션으로 추가합니다.

SQLite 운영 팁은 다음과 같습니다.

- `PRAGMA journal_mode = WAL;` 로 읽기와 쓰기 동시성을 높입니다. WAL 은 읽기와 쓰기가 서로를 막지 않습니다.
- `PRAGMA busy_timeout = 5000;` 으로 락 대기 시간을 둡니다.
- `PRAGMA foreign_keys = ON;` 을 연결마다 설정합니다.
- `PRAGMA synchronous = NORMAL;` 은 WAL 과 함께 쓰는 일반적인 절충입니다. 전원 손실 내구성이 최우선이면 `FULL` 을 검토합니다.
- 정기적으로 `VACUUM` 또는 `PRAGMA optimize` 를 실행해 공간과 통계를 정리합니다.

인덱스는 조회 조건과 정렬에 맞춥니다.

```sql
CREATE INDEX idx_orders_customer_created
    ON orders (customer_id, created_at DESC);
```

복합 인덱스는 **앞쪽 컬럼부터** 사용됩니다. `(customer_id, created_at)` 인덱스는 `WHERE customer_id = ?` 와 `ORDER BY created_at` 에 도움이 되지만, `WHERE created_at > ?` 만으로는 잘 쓰이지 않습니다. `EXPLAIN QUERY PLAN` 으로 `SCAN` 대신 `SEARCH` 가 나오는지 확인합니다.

## 핵심 개념 7: 테스트와 저장소 계층

데이터베이스 코드는 저장소(repository) 계층으로 분리합니다. 핸들러는 SQL 을 모르고, 저장소는 HTTP 를 모릅니다.

```rust
pub struct OrderRepo<'a> {
    conn: &'a Connection,
}

impl<'a> OrderRepo<'a> {
    pub fn insert(&self, order: &NewOrder) -> rusqlite::Result<i64> {
        self.conn.execute(
            "INSERT INTO orders (customer_id, total_cents, status) VALUES (?1, ?2, ?3)",
            params![order.customer_id, order.total_cents, "pending"],
        )?;
        Ok(self.conn.last_insert_rowid())
    }

    pub fn total_of(&self, customer_id: i64) -> rusqlite::Result<i64> {
        self.conn.query_row(
            "SELECT COALESCE(SUM(total_cents), 0) FROM orders WHERE customer_id = ?1",
            params![customer_id],
            |row| row.get(0),
        )
    }
}
```

`COALESCE(SUM(...), 0)` 는 행이 없을 때 NULL 대신 0을 돌려줍니다. `SUM` 은 빈 집합에서 NULL 이므로, 그대로 `i64` 로 꺼내면 `InvalidColumnType` 오류가 납니다. 이런 세부가 저장소 테스트에서 드러납니다.

테스트는 메모리 DB 로 시작합니다.

```rust
fn test_db() -> rusqlite::Result<Connection> {
    let conn = Connection::open_in_memory()?;
    conn.execute_batch(include_str!("schema.sql"))?;
    Ok(conn)
}

#[test]
fn total_is_zero_without_orders() -> rusqlite::Result<()> {
    let conn = test_db()?;
    let repo = OrderRepo { conn: &conn };
    assert_eq!(repo.total_of(42)?, 0);
    Ok(())
}
```

시간·랜덤·외부 API 에 의존하지 않으므로 빠르고 안정적입니다. 트랜잭션 롤백, 제약 위반, 빈 결과, 중복 키를 모두 테스트합니다.

▶ 오른쪽 IDE의 `examples/01_in_memory.rs` 를 실행해 보세요. 스키마 생성, 바인딩, 단일·다중 행 조회, CHECK 제약을 확인합니다.

▶ `examples/02_transactions.rs` 에서는 커밋과 롤백이 실제 값에 어떻게 반영되는지 봅니다.

▶ `examples/03_prepared_errors.rs` 에서는 준비된 문장, UPSERT, OptionalExtension, 오류 코드 매핑을 다룹니다.

## 실무에서는

- **SQL 은 상수로 두고 값만 바인딩합니다.** `format!` 으로 테이블명을 넣어야 한다면 허용 목록으로 검증합니다. 컬럼명·정렬 방향은 바인딩할 수 없으므로 특히 주의합니다.
- **`SELECT *` 를 피합니다.** 컬럼이 추가되면 역직렬화가 깨지고, 필요 없는 데이터를 읽습니다. 명시적 컬럼 목록이 계약입니다.
- **N+1 을 경계합니다.** 목록을 읽고 각 항목마다 추가 쿼리를 보내면 행 수만큼 왕복이 생깁니다. JOIN 이나 `IN (...)` 으로 묶습니다.
- **쓰기는 짧게, 읽기는 인덱스로.** 트랜잭션 안에서 이메일 발송·HTTP 호출을 하지 않습니다. 긴 읽기는 WAL 에서 쓰기를 막지 않지만, 긴 쓰기 트랜잭션은 전체 쓰기를 막습니다.
- **오류를 사용자 메시지로 그대로 노출하지 않습니다.** SQL 오류에는 테이블·컬럼 이름이 들어 있습니다. 내부 로그에 원문을, 응답에는 일반 문구를 씁니다.
- **마이그레이션을 배포 파이프라인에 넣습니다.** 애플리케이션 시작 시 자동 적용은 편리하지만, 여러 인스턴스가 동시에 뜨면 경합합니다. 별도 단계나 리더 한 대에서 실행합니다.
- **백업과 복구를 테스트합니다.** SQLite 는 파일 복사만으로 백업되는 것처럼 보이지만, WAL 모드에서는 `VACUUM INTO` 나 백업 API 를 쓰는 편이 안전합니다.

## 정리

- rusqlite 의 `Connection` 으로 스키마를 만들고, `params!` 로 값을 바인딩해 SQL 주입을 막습니다.
- `query_row`·`query_map`·`.optional()` 로 결과를 다루고, `QueryReturnedNoRows` 와 "없음"을 구분합니다.
- 트랜잭션은 `&mut Connection` 에서 시작하고, `commit` 하지 않으면 drop 시 롤백됩니다. 실패 경로에서 부분 반영을 막습니다.
- UPSERT 는 `ON CONFLICT ... DO UPDATE` 로, 반복 실행은 준비된 문장으로 비용을 줄입니다.
- `ConstraintViolation` 같은 오류 코드를 도메인 오류로 매핑해 상태 코드와 메시지를 정합니다.
- sqlx 는 비동기·컴파일 타임 검증, Diesel 은 타입 안전 DSL, SeaORM 은 엔티티 ORM, rusqlite 는 임베디드 SQLite 에 적합합니다.
- 풀 크기·마이그레이션·WAL·인덱스는 운영의 기본이며, 저장소 계층을 메모리 DB 로 테스트합니다.

## 다음 강의 예고

데이터를 저장하고 나면 "무슨 일이 일어났는지"를 알아야 합니다. 다음 강의 [로깅과 관측](/courses/rust/07-ecosystem/06-observability) 에서는 tracing 의 span 과 event 로 요청 흐름을 추적하고, 구조화 로그·메트릭·OpenTelemetry 로 운영 가시성을 확보하는 법을 배웁니다.

## 더 읽을거리

- [rusqlite — Documentation](https://docs.rs/rusqlite/latest/rusqlite/)
- [SQLite — Transaction](https://www.sqlite.org/lang_transaction.html)
- [SQLite — Write-Ahead Logging](https://www.sqlite.org/wal.html)
- [sqlx — Getting started](https://docs.rs/sqlx/latest/sqlx/)
- [Diesel — Getting started](https://diesel.rs/guides/getting-started)
- [SeaORM — Documentation](https://www.sea-ql.org/SeaORM/)
