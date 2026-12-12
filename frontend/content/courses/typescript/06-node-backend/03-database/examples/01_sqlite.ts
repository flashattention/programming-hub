// node:sqlite 로 주문 스키마 만들고 쿼리하기
import { DatabaseSync } from "node:sqlite";

const db = new DatabaseSync(":memory:");
db.exec("PRAGMA foreign_keys = ON");

// 1. 스키마. 금액은 부동소수점 오차를 피하려고 정수(원)로 저장합니다.
db.exec(`
  CREATE TABLE customers (
    id   TEXT PRIMARY KEY,
    name TEXT NOT NULL
  );
  CREATE TABLE orders (
    id          TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    amount      INTEGER NOT NULL CHECK (amount >= 0),
    status      TEXT NOT NULL CHECK (status IN ('paid', 'shipped', 'cancelled')),
    created_at  TEXT NOT NULL
  );
  CREATE TABLE order_items (
    order_id TEXT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    sku      TEXT NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (order_id, sku)
  );
`);

// 2. 준비된 문(statement)은 재사용할 수 있고, 값은 ? 자리표시자로 바인딩합니다.
const insertCustomer = db.prepare("INSERT INTO customers (id, name) VALUES (?, ?)");
const insertOrder = db.prepare(
  "INSERT INTO orders (id, customer_id, amount, status, created_at) VALUES (?, ?, ?, ?, ?)",
);
const insertItem = db.prepare("INSERT INTO order_items (order_id, sku, quantity) VALUES (?, ?, ?)");

// 3. 여러 쓰기는 트랜잭션으로 묶습니다. 중간에 실패하면 전부 되돌립니다.
db.exec("BEGIN");
try {
  insertCustomer.run("C-01", "김민수");
  insertCustomer.run("C-02", "이하늘");
  insertOrder.run("A-1001", "C-01", 36000, "paid", "2026-12-01T09:00:00Z");
  insertItem.run("A-1001", "KB-01", 2);
  insertItem.run("A-1001", "MS-01", 1);
  insertOrder.run("A-1002", "C-02", 12500, "shipped", "2026-12-01T10:30:00Z");
  insertItem.run("A-1002", "MS-01", 1);
  insertOrder.run("A-1003", "C-01", 8000, "cancelled", "2026-12-02T08:15:00Z");
  db.exec("COMMIT");
  console.log("시드 완료");
} catch (error) {
  db.exec("ROLLBACK");
  throw error;
}

// 4. 조회 결과는 열 이름을 키로 하는 객체입니다. 타입은 직접 정의해 단언합니다.
type OrderRow = { id: string; customer: string; amount: number; status: string };
const orders = db
  .prepare(
    `SELECT o.id, c.name AS customer, o.amount, o.status
       FROM orders o
       JOIN customers c ON c.id = o.customer_id
      ORDER BY o.created_at`,
  )
  .all() as unknown as OrderRow[];

for (const row of orders) {
  console.log(`${row.id} ${row.customer} ${row.amount}원 (${row.status})`);
}

// 5. 집계는 SQL 에서 합니다. 애플리케이션으로 전부 가져와 합산하면 데이터가 늘수록 느려집니다.
type RevenueRow = { status: string; total: number; count: number };
const revenue = db
  .prepare("SELECT status, SUM(amount) AS total, COUNT(*) AS count FROM orders GROUP BY status ORDER BY total DESC")
  .all() as unknown as RevenueRow[];
console.log("상태별 매출:", revenue);

// 6. RETURNING 으로 INSERT 결과를 바로 받을 수 있습니다.
const returned = db
  .prepare("INSERT INTO orders (id, customer_id, amount, status, created_at) VALUES (?, ?, ?, ?, ?) RETURNING id, amount")
  .get("A-1004", "C-02", 21000, "paid", "2026-12-02T11:00:00Z");
console.log("RETURNING:", returned);

// 7. 인덱스가 없으면 customer_id 조건은 전체 스캔입니다.
const before = db.prepare("EXPLAIN QUERY PLAN SELECT * FROM orders WHERE customer_id = ?").all("C-01");
console.log("인덱스 전:", (before[0] as { detail?: string }).detail);
db.exec("CREATE INDEX idx_orders_customer ON orders(customer_id)");
const after = db.prepare("EXPLAIN QUERY PLAN SELECT * FROM orders WHERE customer_id = ?").all("C-01");
console.log("인덱스 후:", (after[0] as { detail?: string }).detail);

// 8. 제약 조건은 잘못된 데이터를 막습니다. CHECK 위반은 예외로 보고됩니다.
try {
  db.prepare("INSERT INTO orders (id, customer_id, amount, status, created_at) VALUES (?, ?, ?, ?, ?)").run(
    "A-9999",
    "C-01",
    -100,
    "paid",
    "2026-12-02T12:00:00Z",
  );
} catch (error) {
  console.log("CHECK 위반:", error instanceof Error ? error.message : error);
}

db.close();
