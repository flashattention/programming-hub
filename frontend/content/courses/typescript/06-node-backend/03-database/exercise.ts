// 실습: node:sqlite 주문 저장소와 마이그레이션
//
// 아래 네 함수를 완성하세요.
//
// 1. migrate(db)
//    - orders 테이블: id TEXT PK, customer_id TEXT NOT NULL, amount INTEGER NOT NULL,
//      status TEXT NOT NULL, created_at TEXT NOT NULL
//    - order_items 테이블: order_id TEXT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
//      sku TEXT NOT NULL, quantity INTEGER NOT NULL, PRIMARY KEY (order_id, sku)
//    - orders(customer_id) 인덱스를 만들고 PRAGMA user_version 을 1 로 설정합니다.
//    - 이미 버전 1 이상이면 아무것도 하지 않습니다(멱등).
//
// 2. createOrder(db, input)
//    - amount 가 0 이하이거나 items 가 비어 있으면 Error 를 던집니다.
//    - orders 1행과 order_items N행을 하나의 트랜잭션으로 저장합니다.
//    - 실패하면 전부 롤백되어야 합니다.
//    - 저장한 주문을 items 와 함께 돌려줍니다.
//
// 3. getOrder(db, id)
//    - 주문과 items 를 조회합니다. 없으면 undefined.
//
// 4. updateStatus(db, id, next)
//    - 허용 전이: paid → shipped | cancelled, shipped → cancelled, cancelled → 없음
//    - 주문이 없으면 Error("주문을 찾을 수 없습니다")
//    - 허용되지 않은 전이는 Error("허용되지 않은 상태 전이") 를 던집니다.
//    - 갱신된 주문을 돌려줍니다.
//
// 5. revenueByCustomer(db)
//    - paid·shipped 주문의 금액을 고객별로 합산해 [{ customerId, total }] 로,
//      total 내림차순으로 돌려줍니다. cancelled 는 제외합니다.

import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";

export type OrderStatus = "paid" | "shipped" | "cancelled";
export type OrderItem = { sku: string; quantity: number };

export type OrderInput = {
  id: string;
  customerId: string;
  amount: number;
  createdAt: string;
  items: OrderItem[];
};

export type Order = Omit<OrderInput, "items"> & {
  status: OrderStatus;
  items: OrderItem[];
};

export function migrate(db: DatabaseSync): void {
  // TODO: 테이블·인덱스·user_version 을 만드세요.
  void db;
}

export function createOrder(db: DatabaseSync, input: OrderInput): Order {
  // TODO: 검증 후 트랜잭션으로 저장하세요.
  void db;
  return { ...input, status: "paid" };
}

export function getOrder(db: DatabaseSync, id: string): Order | undefined {
  // TODO: 주문과 items 를 조회하세요.
  void db;
  void id;
  return undefined;
}

export function updateStatus(db: DatabaseSync, id: string, next: OrderStatus): Order {
  // TODO: 상태 전이 규칙을 적용하세요.
  void db;
  void id;
  void next;
  throw new Error("아직 구현되지 않았습니다");
}

export function revenueByCustomer(db: DatabaseSync): Array<{ customerId: string; total: number }> {
  // TODO: 고객별 매출을 집계하세요.
  void db;
  return [];
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const db = new DatabaseSync(":memory:");
db.exec("PRAGMA foreign_keys = ON");

migrate(db);
migrate(db);
const version = db.prepare("PRAGMA user_version").get() as { user_version: number };
assert.equal(version.user_version, 1, "마이그레이션 후 user_version 은 1 이어야 합니다");
const tables = (db.prepare("SELECT name FROM sqlite_master WHERE type = 'table'").all() as Array<{ name: string }>).map(
  (row) => row.name,
);
assert.ok(tables.includes("orders") && tables.includes("order_items"), "orders·order_items 테이블이 있어야 합니다");

const created = createOrder(db, {
  id: "A-1001",
  customerId: "C-01",
  amount: 36000,
  createdAt: "2026-12-01T09:00:00Z",
  items: [
    { sku: "KB-01", quantity: 2 },
    { sku: "MS-01", quantity: 1 },
  ],
});
assert.equal(created.status, "paid", "새 주문의 상태는 paid 입니다");
assert.equal(created.items.length, 2, "저장한 items 를 함께 돌려줘야 합니다");

const loaded = getOrder(db, "A-1001");
assert.equal(loaded?.amount, 36000, "저장한 주문을 다시 읽을 수 있어야 합니다");
assert.deepEqual(
  loaded?.items.map((item) => item.sku).sort(),
  ["KB-01", "MS-01"],
  "items 가 모두 저장되어야 합니다",
);
assert.equal(getOrder(db, "Z-1"), undefined, "없는 주문은 undefined 입니다");

assert.throws(() => createOrder(db, { ...created, id: "A-1002", items: [] }), /items/);
assert.throws(() => createOrder(db, { ...created, id: "A-1003", amount: 0 }), /amount/);

assert.throws(
  () =>
    createOrder(db, {
      id: "A-1004",
      customerId: "C-02",
      amount: 1000,
      createdAt: "2026-12-01T11:00:00Z",
      items: [
        { sku: "DUP", quantity: 1 },
        { sku: "DUP", quantity: 2 },
      ],
    }),
  "items 기본키 위반은 예외가 되어야 합니다",
);
const afterRollback = db.prepare("SELECT COUNT(*) AS n FROM orders WHERE id = ?").get("A-1004") as { n: number };
assert.equal(afterRollback.n, 0, "실패한 주문은 롤백되어 남지 않아야 합니다");

const shipped = updateStatus(db, "A-1001", "shipped");
assert.equal(shipped.status, "shipped", "paid → shipped 는 허용됩니다");
assert.throws(() => updateStatus(db, "A-1001", "paid"), /허용되지 않은 상태 전이/);
assert.throws(() => updateStatus(db, "Z-9", "shipped"), /주문을 찾을 수 없습니다/);

createOrder(db, {
  id: "A-1005",
  customerId: "C-02",
  amount: 12500,
  createdAt: "2026-12-02T10:00:00Z",
  items: [{ sku: "MS-01", quantity: 1 }],
});
createOrder(db, {
  id: "A-1006",
  customerId: "C-02",
  amount: 8000,
  createdAt: "2026-12-02T11:00:00Z",
  items: [{ sku: "KB-02", quantity: 1 }],
});
updateStatus(db, "A-1006", "cancelled");

assert.deepEqual(
  revenueByCustomer(db),
  [
    { customerId: "C-01", total: 36000 },
    { customerId: "C-02", total: 12500 },
  ],
  "매출은 paid·shipped 만 고객별로 합산해야 합니다",
);

db.close();
console.log("✅ 모든 테스트 통과!");
