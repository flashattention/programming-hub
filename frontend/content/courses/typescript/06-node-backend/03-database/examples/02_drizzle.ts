// Drizzle ORM + node:sqlite (sqlite-proxy) 로 타입 안전한 쿼리
import { DatabaseSync } from "node:sqlite";
import { and, eq, sql } from "drizzle-orm";
import { drizzle } from "drizzle-orm/sqlite-proxy";
import { index, integer, sqliteTable, text } from "drizzle-orm/sqlite-core";

// 1. 스키마를 TypeScript 로 정의합니다. 여기서 타입과 실제 테이블이 함께 나옵니다.
const customers = sqliteTable("customers", {
  id: text("id").primaryKey(),
  name: text("name").notNull(),
});

const orders = sqliteTable(
  "orders",
  {
    id: text("id").primaryKey(),
    customerId: text("customer_id")
      .notNull()
      .references(() => customers.id),
    amount: integer("amount").notNull(),
    status: text("status", { enum: ["paid", "shipped", "cancelled"] }).notNull(),
  },
  (table) => [index("idx_orders_customer").on(table.customerId)],
);

type Order = typeof orders.$inferSelect;
type NewOrder = typeof orders.$inferInsert;

// 2. sqlite-proxy 는 드라이버에 독립적인 어댑터입니다. node:sqlite 를 그대로 연결합니다.
const sqlite = new DatabaseSync(":memory:");
sqlite.exec("PRAGMA foreign_keys = ON");

const db = drizzle(
  async (query, params, method) => {
    const statement = sqlite.prepare(query);
    if (method === "run") {
      const result = statement.run(...params);
      return { rows: [result.lastInsertRowid] };
    }
    if (method === "get") {
      const row = statement.get(...params);
      return { rows: row ? Object.values(row) : [] };
    }
    return { rows: statement.all(...params).map((row) => Object.values(row)) };
  },
  { schema: { customers, orders } },
);

// 3. 마이그레이션 도구를 쓰지 않는 예제이므로 스키마를 직접 만듭니다.
await db.run(sql`CREATE TABLE customers (id TEXT PRIMARY KEY, name TEXT NOT NULL)`);
await db.run(sql`
  CREATE TABLE orders (
    id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers(id),
    amount INTEGER NOT NULL,
    status TEXT NOT NULL
  )
`);

// 4. insert().returning() 은 삽입된 행을 타입과 함께 돌려줍니다.
await db.insert(customers).values([
  { id: "C-01", name: "김민수" },
  { id: "C-02", name: "이하늘" },
]);

const created: Order[] = await db
  .insert(orders)
  .values({ id: "A-1001", customerId: "C-01", amount: 36000, status: "paid" })
  .returning();
console.log("생성:", created);

// 5. where·and 로 조건을 조합합니다. 컬럼 이름 오타는 컴파일 오류가 됩니다.
const paid = await db
  .select({ id: orders.id, amount: orders.amount })
  .from(orders)
  .where(and(eq(orders.status, "paid"), eq(orders.customerId, "C-01")));
console.log("결제 완료:", paid);

// 6. 조인과 집계도 SQL 로 내려갑니다.
const summary = await db
  .select({
    customer: customers.name,
    total: sql<number>`sum(${orders.amount})`,
    count: sql<number>`count(${orders.id})`,
  })
  .from(orders)
  .innerJoin(customers, eq(customers.id, orders.customerId))
  .groupBy(customers.id)
  .orderBy(sql`sum(${orders.amount}) desc`);
console.log("고객별 합계:", summary);

// 7. 트랜잭션은 콜백으로 묶습니다. 예외가 나면 자동으로 롤백됩니다.
await db.transaction(async (tx) => {
  await tx.insert(orders).values({ id: "A-1002", customerId: "C-02", amount: 12500, status: "paid" });
  await tx.insert(orders).values({ id: "A-1003", customerId: "C-02", amount: 8000, status: "shipped" });
});

try {
  await db.transaction(async (tx) => {
    await tx.insert(orders).values({ id: "A-1004", customerId: "C-01", amount: 5000, status: "paid" });
    throw new Error("결제 승인 실패");
  });
} catch (error) {
  console.log("롤백:", error instanceof Error ? error.message : error);
}

const count = await db.select({ n: sql<number>`count(*)` }).from(orders);
console.log("최종 주문 수:", count[0]?.n);

// 8. 타입은 스키마에서 나옵니다. status 는 유니온이므로 잘못된 값은 컴파일에서 막힙니다.
const invalid: NewOrder = {
  id: "A-1005",
  customerId: "C-01",
  amount: 1000,
  // @ts-expect-error status 는 paid | shipped | cancelled 만 허용합니다
  status: "refunded",
};
void invalid;

sqlite.close();
