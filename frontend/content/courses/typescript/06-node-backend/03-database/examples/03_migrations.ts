// user_version 기반 마이그레이션 러너
import { DatabaseSync } from "node:sqlite";

type Migration = {
  version: number;
  name: string;
  sql: string;
};

// 1. 마이그레이션은 순서가 있는 불변 목록입니다. 이미 배포된 파일은 절대 수정하지 않습니다.
const migrations: Migration[] = [
  {
    version: 1,
    name: "create_orders",
    sql: `
      CREATE TABLE orders (
        id         TEXT PRIMARY KEY,
        customer   TEXT NOT NULL,
        amount     INTEGER NOT NULL,
        status     TEXT NOT NULL,
        created_at TEXT NOT NULL
      );
    `,
  },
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

function currentVersion(db: DatabaseSync): number {
  const row = db.prepare("PRAGMA user_version").get() as { user_version: number };
  return row.user_version;
}

function applyMigrations(db: DatabaseSync, list: Migration[]): string[] {
  const applied: string[] = [];
  const sorted = [...list].sort((a, b) => a.version - b.version);

  for (const migration of sorted) {
    if (migration.version <= currentVersion(db)) continue;

    // 2. 스키마 변경과 버전 갱신을 한 트랜잭션으로 묶습니다.
    //    중간에 실패하면 테이블도 버전도 이전 상태로 돌아갑니다.
    db.exec("BEGIN");
    try {
      db.exec(migration.sql);
      // PRAGMA 는 바인딩을 지원하지 않으므로 숫자를 직접 넣습니다.
      // version 은 코드에 정의된 정수이므로 외부 입력이 아닙니다.
      db.exec(`PRAGMA user_version = ${migration.version}`);
      db.exec("COMMIT");
      applied.push(`v${migration.version} ${migration.name}`);
    } catch (error) {
      db.exec("ROLLBACK");
      throw new Error(`마이그레이션 v${migration.version} 실패: ${(error as Error).message}`);
    }
  }
  return applied;
}

const db = new DatabaseSync(":memory:");
db.exec("PRAGMA foreign_keys = ON");
db.exec("PRAGMA journal_mode = WAL");

console.log("시작 버전:", currentVersion(db));
console.log("1차 적용:", applyMigrations(db, migrations));
console.log("버전:", currentVersion(db));

// 3. 같은 목록을 다시 적용해도 아무 일도 일어나지 않아야 합니다(멱등).
console.log("2차 적용:", applyMigrations(db, migrations));

const insert = db.prepare(
  "INSERT INTO orders (id, customer, amount, status, created_at, paid_at) VALUES (?, ?, ?, ?, ?, ?)",
);
insert.run("A-1001", "김민수", 36000, "paid", "2026-12-01T09:00:00Z", "2026-12-01T09:00:00Z");
insert.run("A-1002", "이하늘", 12500, "shipped", "2026-12-01T10:30:00Z", "2026-12-01T10:30:00Z");
insert.run("A-1003", "김민수", 8000, "paid", "2026-12-02T08:15:00Z", "2026-12-02T08:15:00Z");

// 4. 조회 결과 타입은 직접 정의하고 단언합니다. 컬럼을 추가하면 타입도 함께 고쳐야 합니다.
type CustomerTotal = { customer: string; total: number; orders: number };
const totals = db
  .prepare(
    `SELECT customer, SUM(amount) AS total, COUNT(*) AS orders
       FROM orders
      WHERE status IN ('paid', 'shipped')
      GROUP BY customer
      ORDER BY total DESC`,
  )
  .all() as unknown as CustomerTotal[];
console.log("고객별 합계:", totals);

// 5. 스키마 버전과 인덱스가 실제로 반영됐는지 확인합니다.
const columns = db.prepare("PRAGMA table_info(orders)").all() as Array<{ name: string }>;
console.log("컬럼:", columns.map((column) => column.name).join(", "));

const plan = db
  .prepare("EXPLAIN QUERY PLAN SELECT * FROM orders WHERE status = ? ORDER BY created_at DESC")
  .all("paid") as Array<{ detail?: string }>;
console.log("쿼리 계획:", plan.map((row) => row.detail).join(" / "));

db.close();
