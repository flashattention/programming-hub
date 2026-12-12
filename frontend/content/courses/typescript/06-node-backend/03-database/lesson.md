---
title: "데이터베이스"
summary: "메모리 Map을 실제 데이터베이스로 바꿉니다. node:sqlite로 SQL과 트랜잭션을 익히고, Drizzle로 타입 안전한 쿼리를 작성하며, user_version 마이그레이션과 인덱스·N+1 같은 운영 이슈를 다룹니다."
duration: 60
level: 중급
tags: [typescript, database, sqlite, drizzle, sql, migration]
requiresKey: false
objectives:
  - "node:sqlite의 준비된 문·제약 조건·트랜잭션으로 데이터를 안전하게 읽고 쓸 수 있다"
  - "Drizzle 스키마에서 타입을 추론하고 select·join·집계·transaction을 작성할 수 있다"
  - "user_version 기반 마이그레이션을 멱등하게 설계하고 스키마 변경을 배포할 수 있다"
  - "인덱스와 EXPLAIN QUERY PLAN으로 쿼리 계획을 확인하고 N+1 문제를 판단할 수 있다"
  - "Drizzle·Prisma·Kysely의 차이와 SQLite·PostgreSQL 선택 기준을 설명할 수 있다"
---

## 왜 필요한가요?

앞 강의의 주문 API는 `Map`에 데이터를 저장했습니다. 프로세스가 재시작하면 주문이 사라지고, 두 서버 인스턴스가 서로 다른 주문을 보게 됩니다. 데이터베이스는 이 두 문제를 해결합니다. 영속성과 공유 상태입니다.

```ts
// 메모리 저장소: 재시작하면 사라지고, 인스턴스마다 다릅니다.
const orders = new Map<string, Order>();
orders.set(order.id, order);
```

데이터베이스를 도입하면 새로운 문제가 생깁니다. 스키마를 어떻게 바꿀지, 트랜잭션 경계를 어디에 둘지, 어떤 쿼리가 느린지, 타입은 어떻게 유지할지입니다. SQL을 몰라도 ORM으로 CRUD는 만들 수 있지만, **인덱스가 없어서 느린 쿼리**와 **부분만 저장된 주문**은 ORM이 해결해 주지 않습니다.

이번 강의는 SQLite로 시작합니다. 별도 서버가 필요 없고 Node 22에 `node:sqlite`가 내장되어 있어, SQL의 기본기를 실제로 실행하며 익히기에 적합합니다. 여기서 배운 트랜잭션·제약·인덱스·마이그레이션은 PostgreSQL에서도 그대로 통합니다.

## 핵심 개념 1: 관계형 모델과 제약 조건

주문 데이터를 세 테이블로 나눕니다.

| 테이블 | 역할 | 키 |
|---|---|---|
| `customers` | 고객 | `id` 기본키 |
| `orders` | 주문 헤더(금액·상태) | `id` 기본키, `customer_id` 외래키 |
| `order_items` | 주문 항목(상품·수량) | (`order_id`, `sku`) 복합 기본키 |

```sql
CREATE TABLE orders (
  id          TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL REFERENCES customers(id),
  amount      INTEGER NOT NULL CHECK (amount >= 0),
  status      TEXT NOT NULL CHECK (status IN ('paid', 'shipped', 'cancelled')),
  created_at  TEXT NOT NULL
);
```

제약 조건은 애플리케이션 버그를 데이터베이스에서 한 번 더 막습니다. TypeScript의 유니온 타입은 런타임에 사라지지만, `CHECK` 제약은 마지막 방어선으로 남습니다.

- `NOT NULL` — 누락된 필드를 막습니다.
- `UNIQUE` — 중복을 막습니다. 이메일·주문 번호에 사용합니다.
- `FOREIGN KEY` — 존재하지 않는 고객의 주문을 막습니다. SQLite에서는 `PRAGMA foreign_keys = ON`이 필요합니다.
- `CHECK` — 값의 범위·상태를 제한합니다.
- `ON DELETE CASCADE` — 부모 삭제 시 자식도 정리합니다. 다만 주문 이력을 지우는 정책은 신중해야 합니다.

금액을 `REAL`이 아니라 `INTEGER`(원 단위)로 저장하는 이유도 중요합니다. 부동소수점은 `0.1 + 0.2 !== 0.3`처럼 오차가 생깁니다. 통화는 최소 단위 정수로 저장하고, 표시할 때만 나눕니다.

## 핵심 개념 2: node:sqlite

`node:sqlite`는 Node 22에 내장된 동기 SQLite 드라이버입니다. 별도 네이티브 모듈을 설치하지 않아도 됩니다. 이름처럼 API가 동기이므로, 트랜잭션과 짧은 쿼리를 다루기 쉽습니다.

```ts
import { DatabaseSync } from "node:sqlite";

const db = new DatabaseSync(":memory:");
db.exec("PRAGMA foreign_keys = ON");

const insert = db.prepare("INSERT INTO customers (id, name) VALUES (?, ?)");
insert.run("C-01", "김민수");

const row = db.prepare("SELECT * FROM customers WHERE id = ?").get("C-01");
console.log(row);   // { id: 'C-01', name: '김민수' }
```

`prepare`는 SQL을 미리 컴파일합니다. 같은 모양의 쿼리를 반복할 때 재사용하면 파싱 비용이 줄고, 값은 자리표시자로 바인딩되어 SQL 주입을 막습니다.

```ts
// 문자열 보간은 주입 위험이 있습니다.
db.exec(`SELECT * FROM customers WHERE name = '${name}'`);

// 자리표시자를 쓰면 값이 데이터로만 처리됩니다.
db.prepare("SELECT * FROM customers WHERE name = ?").all(name);
```

조회 결과는 열 이름을 키로 하는 객체입니다. `node:sqlite`는 결과 타입을 제네릭으로 추론하지 않으므로, 행 타입을 정의하고 단언합니다.

```ts
type OrderRow = { id: string; amount: number; status: string };
const rows = db.prepare("SELECT id, amount, status FROM orders").all() as unknown as OrderRow[];
```

### 트랜잭션

주문 생성은 `orders` 1행과 `order_items` N행을 함께 써야 합니다. 중간에 실패하면 **하나도 저장되지 않아야** 합니다.

```ts
db.exec("BEGIN");
try {
  db.prepare("INSERT INTO orders (...) VALUES (...)").run(/* ... */);
  for (const item of items) {
    db.prepare("INSERT INTO order_items (...) VALUES (...)").run(/* ... */);
  }
  db.exec("COMMIT");
} catch (error) {
  db.exec("ROLLBACK");
  throw error;
}
```

트랜잭션은 "전부 또는 전무(all-or-nothing)"를 보장합니다. 또한 여러 쓰기를 한 번에 커밋하면 fsync 횟수가 줄어 빨라집니다.

주의할 점은 **트랜잭션 안에서 오래 기다리지 않는 것**입니다. 외부 API 호출이나 파일 업로드를 트랜잭션 안에 넣으면 잠금이 길어져 다른 쓰기가 막힙니다. 검증·외부 호출을 먼저 끝내고, DB 쓰기만 짧게 묶으세요.

### 인덱스와 쿼리 계획

인덱스는 책의 색인과 같습니다. `WHERE customer_id = ?`로 자주 조회한다면 `customer_id` 인덱스가 있어야 전체 테이블 스캔을 피할 수 있습니다.

```sql
CREATE INDEX idx_orders_customer ON orders(customer_id);
```

정말 사용되는지는 `EXPLAIN QUERY PLAN`으로 확인합니다.

```ts
const plan = db.prepare("EXPLAIN QUERY PLAN SELECT * FROM orders WHERE customer_id = ?").all("C-01");
console.log(plan);   // detail: 'SEARCH orders USING INDEX idx_orders_customer ...'
```

인덱스에도 비용이 있습니다. 쓰기마다 인덱스도 갱신해야 하고 디스크를 차지합니다. 모든 컬럼에 인덱스를 만들면 쓰기가 느려집니다. **실제 쿼리 패턴을 기준으로** 만들고, 사용되지 않는 인덱스는 제거하세요.

복합 인덱스는 컬럼 순서가 중요합니다. `(status, created_at)` 인덱스는 `status` 단독 조건과 `status + created_at` 조건에 쓰이지만, `created_at` 단독 조건에는 쓰이지 않습니다. 왼쪽부터 매칭된다는 규칙을 기억하세요.

## 핵심 개념 3: Drizzle로 타입 안전하게

Drizzle은 스키마를 TypeScript로 정의하고, 쿼리 결과 타입을 추론합니다. SQL에 가까운 API를 제공하면서도 컴파일 타임 검사를 더합니다.

```ts
import { sqliteTable, text, integer } from "drizzle-orm/sqlite-core";

const orders = sqliteTable("orders", {
  id: text("id").primaryKey(),
  customerId: text("customer_id").notNull(),
  amount: integer("amount").notNull(),
  status: text("status", { enum: ["paid", "shipped", "cancelled"] }).notNull(),
});

type Order = typeof orders.$inferSelect;
type NewOrder = typeof orders.$inferInsert;
```

`$inferSelect`는 조회 결과, `$inferInsert`는 삽입 입력 타입입니다. `status`는 문자열 유니온으로 추론되어 잘못된 값을 컴파일에서 막습니다.

```ts
const created = await db
  .insert(orders)
  .values({ id: "A-1001", customerId: "C-01", amount: 36000, status: "paid" })
  .returning();

const paid = await db
  .select({ id: orders.id, amount: orders.amount })
  .from(orders)
  .where(and(eq(orders.status, "paid"), eq(orders.customerId, "C-01")));
```

드라이버 연결은 어댑터로 분리됩니다. 이 강의 환경에는 `better-sqlite3`가 없으므로 `sqlite-proxy`로 `node:sqlite`를 연결합니다.

```ts
const db = drizzle(async (query, params, method) => {
  const statement = sqlite.prepare(query);
  if (method === "run") return { rows: [statement.run(...params).lastInsertRowid] };
  if (method === "get") {
    const row = statement.get(...params);
    return { rows: row ? Object.values(row) : [] };
  }
  return { rows: statement.all(...params).map((row) => Object.values(row)) };
}, { schema: { orders } });
```

실무에서는 `drizzle-orm/better-sqlite3`나 `drizzle-orm/node-postgres`처럼 드라이버에 맞는 어댑터를 씁니다. 중요한 것은 **스키마 정의와 쿼리 타입이 드라이버와 독립적**이라는 점입니다.

Drizzle의 트랜잭션은 콜백으로 묶습니다. 예외가 나면 자동 롤백됩니다.

```ts
await db.transaction(async (tx) => {
  await tx.insert(orders).values(order);
  await tx.insert(orderItems).values(items);
});
```

### ORM 선택: Drizzle vs Prisma vs Kysely

| 항목 | Drizzle | Prisma | Kysely |
|---|---|---|---|
| 스타일 | SQL 친화적 DSL | 스키마 파일 + 생성 클라이언트 | 쿼리 빌더 |
| 타입 | 스키마에서 추론 | 생성된 타입 | DB 타입에서 생성 |
| 마이그레이션 | drizzle-kit | Prisma Migrate | 별도 도구 |
| 학습 곡선 | SQL을 알면 낮음 | 스키마 언어 필요 | SQL 지식 필요 |
| 강점 | 번들 크기·엣지 런타임 | 성숙한 도구·관계 모델링 | 유연한 동적 쿼리 |

ORM은 SQL을 대체하지 않습니다. ORM이 만든 SQL을 읽을 줄 알아야 느린 쿼리를 찾습니다. `db.toSQL()`이나 로그로 실제 쿼리를 확인하는 습관을 들이세요.

## 핵심 개념 4: 마이그레이션

스키마는 한 번 만들고 끝나지 않습니다. 컬럼 추가, 인덱스 변경, 데이터 백필이 계속 일어납니다. 마이그레이션은 이 변경을 **순서 있는 불변 기록**으로 관리합니다.

```ts
type Migration = { version: number; name: string; sql: string };

const migrations: Migration[] = [
  { version: 1, name: "create_orders", sql: `CREATE TABLE orders (...)` },
  {
    version: 2,
    name: "add_paid_at_and_index",
    sql: `
      ALTER TABLE orders ADD COLUMN paid_at TEXT;
      UPDATE orders SET paid_at = created_at WHERE status = 'paid';
      CREATE INDEX idx_orders_status_created ON orders(status, created_at);
    `,
  },
];
```

적용 여부는 `PRAGMA user_version`으로 기록합니다. SQLite가 제공하는 정수 한 개짜리 메타데이터입니다.

```ts
function currentVersion(db: DatabaseSync): number {
  return (db.prepare("PRAGMA user_version").get() as { user_version: number }).user_version;
}

function applyMigrations(db: DatabaseSync, list: Migration[]): string[] {
  const applied: string[] = [];
  for (const migration of [...list].sort((a, b) => a.version - b.version)) {
    if (migration.version <= currentVersion(db)) continue;
    db.exec("BEGIN");
    try {
      db.exec(migration.sql);
      db.exec(`PRAGMA user_version = ${migration.version}`);
      db.exec("COMMIT");
      applied.push(`v${migration.version} ${migration.name}`);
    } catch (error) {
      db.exec("ROLLBACK");
      throw error;
    }
  }
  return applied;
}
```

규칙은 다음과 같습니다.

- **이미 배포된 마이그레이션은 수정하지 않습니다.** 운영 DB에는 적용됐지만 개발 DB에는 다른 내용이 적용되는 불일치가 생깁니다.
- **한 마이그레이션은 하나의 목적**으로 둡니다. 스키마 변경과 대량 백필을 섞으면 실패 시 롤백 범위가 커집니다.
- **되돌리기보다 앞으로.** 다운 마이그레이션은 데이터 손실 위험이 있습니다. 새 컬럼을 추가하고 이중 쓰기 후 전환하는 방식이 안전합니다.
- **운영 적용 전 백업·락 시간 확인.** 큰 테이블의 인덱스 생성은 쓰기를 막을 수 있습니다.

도구를 쓴다면 Drizzle Kit, Prisma Migrate, Atlas 등이 같은 개념을 자동화합니다. 도구가 생성한 SQL을 반드시 읽어 보세요.

## 핵심 개념 5: N+1과 쿼리 설계

주문 목록을 가져온 뒤 각 주문의 항목을 조회하면 쿼리가 1 + N번 실행됩니다. 주문 100개면 101번입니다.

```ts
const orders = db.prepare("SELECT * FROM orders").all();
for (const order of orders) {
  const items = db.prepare("SELECT * FROM order_items WHERE order_id = ?").all(order.id);   // N번
}
```

해결 방법은 조인 또는 `IN` 조회 후 메모리에서 묶는 것입니다.

```ts
const rows = db.prepare(`
  SELECT o.id, o.amount, i.sku, i.quantity
    FROM orders o
    LEFT JOIN order_items i ON i.order_id = o.id
`).all();
```

조인은 행 수가 늘어나므로, 중첩 구조로 만들 때는 애플리케이션에서 그룹화합니다. 항목이 아주 많으면 페이지 크기를 제한하세요.

```mermaid
flowchart LR
    A["주문 목록 1회"] --> B{"각 주문마다<br/>항목 조회?"}
    B -->|"예"| C["1 + N 쿼리<br/>왕복 증가"]
    B -->|"아니오"| D["JOIN 또는 IN 1회"]
    D --> E["메모리에서 그룹화"]
    C --> F["지연·커넥션 점유"]
```

쿼리 설계 체크리스트는 다음과 같습니다.

| 질문 | 확인 |
|---|---|
| 필요한 컬럼만 선택했는가 | `SELECT *`는 전송량·캐시에 불리 |
| 인덱스를 타는가 | `EXPLAIN QUERY PLAN` |
| 페이지네이션인가 | `LIMIT/OFFSET`보다 키셋 페이지네이션 |
| 집계를 DB에서 하는가 | 애플리케이션 합산은 데이터가 늘면 느려짐 |
| 트랜잭션이 짧은가 | 외부 호출을 안에 두지 않음 |

`OFFSET`이 커지면 DB가 앞의 행을 버리기 위해 읽어야 합니다. `WHERE created_at < ? ORDER BY created_at DESC LIMIT 20` 같은 키셋 방식이 안정적입니다.

## 핵심 개념 6: SQLite와 PostgreSQL

SQLite는 파일 하나에 데이터를 저장하고, 서버 프로세스가 없으며, 읽기가 매우 빠릅니다. 동시 쓰기는 한 번에 하나만 가능합니다(WAL 모드에서 읽기와 쓰기 병행은 가능). 단일 서버·내장·테스트·프로토타입에 적합합니다.

PostgreSQL은 다중 클라이언트 동시 쓰기, 풍부한 타입(JSONB, 배열, 범위), 강력한 인덱스(GIN, GiST), 복제·파티셔닝을 제공합니다. 여러 인스턴스가 같은 데이터를 쓰는 서비스라면 사실상 표준입니다.

| 기준 | SQLite | PostgreSQL |
|---|---|---|
| 배포 | 파일·내장 | 서버 프로세스 |
| 동시 쓰기 | 단일 writer | 다중 writer |
| 운영 | 백업 파일 복사 | 백업·복제·모니터링 |
| 타입 | 동적 타입(제약으로 보완) | 풍부한 정적 타입 |
| 적합 | 로컬·테스트·엣지·소규모 | 다중 인스턴스 서비스 |

SQLite에서 PostgreSQL로 옮길 때 주의할 점은 `AUTOINCREMENT`·`INTEGER PRIMARY KEY` 차이, `TEXT` 타임스탬프 대신 `timestamptz`, `RETURNING` 지원 범위, 동시성 모델입니다. ORM을 쓴다면 스키마 정의를 DB별로 분리해야 합니다.

## 실무에서는

**연결은 프로세스 수명 동안 재사용.** 요청마다 DB 연결을 열면 비용이 큽니다. PostgreSQL은 풀을, SQLite는 `DatabaseSync` 인스턴스를 재사용합니다. 서버 종료 시 `close()`로 정리하세요.

**트랜잭션 경계는 유스케이스 단위.** "주문 생성"처럼 함께 성공해야 하는 작업을 하나의 트랜잭션으로 묶습니다. HTTP 요청 전체를 감싸면 외부 호출까지 잠금이 늘어납니다.

**읽기 모델과 쓰기 모델 분리.** 목록·대시보드는 조인·집계 쿼리로, 쓰기는 정규화된 테이블로 처리합니다. 필요하면 읽기 전용 복제본을 사용합니다.

**마이그레이션은 배포 파이프라인에서 실행.** 애플리케이션 시작 시 자동 실행하면 여러 인스턴스가 동시에 적용할 수 있습니다. 리더 한 곳에서 실행하거나 advisory lock을 사용하세요.

**민감 데이터 암호화·마스킹.** 비밀번호는 해시(argon2/bcrypt), 카드·주민번호는 저장 자체를 피합니다. 로그에 쿼리 파라미터를 그대로 남기지 마세요.

**백업을 복원해 본다.** 백업 파일이 있다는 것과 복원이 된다는 것은 다릅니다. 정기적으로 복원 리허설을 합니다.

**관찰 가능성.** 느린 쿼리 로그, 커넥션 풀 사용률, 락 대기 시간을 수집합니다. SQLite라면 `PRAGMA busy_timeout`을 설정해 잠금 대기를 처리합니다.

## 실습 안내

▶ 오른쪽 IDE의 `examples/01_sqlite.ts` 를 실행해 보세요. 제약 조건이 있는 스키마를 만들고, 트랜잭션으로 시드하고, 조인·집계·RETURNING·인덱스 계획을 확인합니다. 이어서 `examples/02_drizzle.ts` 에서 스키마 추론과 Drizzle 쿼리를, `examples/03_migrations.ts` 에서 `user_version` 기반 마이그레이션의 멱등성을 확인하세요.

## 정리

- 데이터베이스는 영속성과 공유 상태를 제공하며, 스키마·트랜잭션·인덱스라는 새로운 책임을 추가합니다.
- `NOT NULL`·`UNIQUE`·`FOREIGN KEY`·`CHECK`는 타입이 사라진 런타임의 마지막 방어선입니다.
- `node:sqlite`는 준비된 문과 자리표시자로 SQL 주입을 막고, `BEGIN`/`COMMIT`/`ROLLBACK`으로 원자성을 보장합니다.
- Drizzle은 스키마에서 조회·삽입 타입을 추론하며, SQL에 가까운 쿼리를 제공합니다.
- 마이그레이션은 버전이 있는 불변 목록이며, `user_version`으로 적용 여부를 기록합니다.
- 인덱스는 읽기를 빠르게 하지만 쓰기 비용이 있으므로 실제 쿼리 계획을 보고 만듭니다.
- N+1은 조인·`IN` 조회로 줄이고, 집계는 DB에서 수행합니다.
- SQLite는 단일 writer·내장에, PostgreSQL은 다중 writer·풍부한 타입에 적합합니다.

실습 과제(`exercise.ts`)에서는 `migrate`·`createOrder`·`getOrder`·`updateStatus`·`revenueByCustomer`를 구현합니다. 마이그레이션 멱등성, 트랜잭션 롤백, 상태 전이 규칙, 고객별 매출 집계를 채점합니다.

## 다음 강의 예고

데이터를 저장했으니 이제 **깨뜨리지 않고 바꾸는 방법**이 필요합니다. [테스트](/courses/typescript/06-node-backend/04-testing)에서는 `node:test`로 단위·통합 테스트를 작성하고, 목·스파이·가짜 시계로 외부 의존성을 분리하며, 타입 테스트로 컴파일 단계의 계약을 검증합니다.

## 더 읽을거리

- [Node.js — SQLite](https://nodejs.org/api/sqlite.html)
- [SQLite — CREATE TABLE](https://www.sqlite.org/lang_createtable.html)
- [SQLite — EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html)
- [Drizzle ORM 문서](https://orm.drizzle.team/)
- [Prisma 문서](https://www.prisma.io/docs)
- [Kysely 문서](https://kysely.dev/)
- [Use The Index, Luke!](https://use-the-index-luke.com/)
