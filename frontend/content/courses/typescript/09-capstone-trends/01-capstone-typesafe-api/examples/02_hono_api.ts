// Hono + zod 로 타입 안전한 주문 API 를 만들고 app.request 로 테스트합니다.
//
// - 입력은 zValidator 로 검증하고, 실패하면 일관된 오류 봉투를 돌려줍니다.
// - 도메인 상태 전이는 409 Conflict 로 구분합니다.
// - export 한 AppType 은 클라이언트 타입 추론에 사용됩니다.
import { Hono } from "hono";
import { zValidator } from "@hono/zod-validator";
import { z } from "zod";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";

export const OrderStatus = z.enum(["pending", "paid", "cancelled"]);

export const OrderSchema = z.object({
  id: z.string(),
  customerId: z.string().min(1),
  amount: z.number().int().positive(),
  status: OrderStatus,
  createdAt: z.string(),
});

export const CreateOrderSchema = OrderSchema.pick({ customerId: true, amount: true }).strict();

export type Order = z.infer<typeof OrderSchema>;
export type CreateOrderInput = z.infer<typeof CreateOrderSchema>;

export type ErrorBody = { error: { code: string; message: string; details?: string[] } };

export function errorBody(code: string, message: string, details?: string[]): ErrorBody {
  return { error: { code, message, ...(details ? { details } : {}) } };
}

export class OrderStore {
  private orders = new Map<string, Order>();
  private sequence = 0;

  create(input: CreateOrderInput): Order {
    this.sequence += 1;
    const order: Order = {
      id: `ord_${this.sequence}`,
      customerId: input.customerId,
      amount: input.amount,
      status: "pending",
      createdAt: "2026-12-13T09:00:00Z",
    };
    this.orders.set(order.id, order);
    return order;
  }

  get(id: string): Order | undefined {
    return this.orders.get(id);
  }

  list(status?: Order["status"]): Order[] {
    return [...this.orders.values()].filter((order) => !status || order.status === status);
  }

  pay(id: string): Order | "not_found" | "invalid_state" {
    const order = this.orders.get(id);
    if (!order) return "not_found";
    if (order.status !== "pending") return "invalid_state";
    const paid: Order = { ...order, status: "paid" };
    this.orders.set(id, paid);
    return paid;
  }
}

export function createOrderApp(store = new OrderStore()) {
  return new Hono()
    .post(
      "/orders",
      zValidator("json", CreateOrderSchema, (result, c) => {
        if (!result.success) {
          const details = result.error.issues.map((issue) => `${issue.path.join(".")}: ${issue.message}`);
          return c.json(errorBody("VALIDATION_ERROR", "입력이 올바르지 않습니다", details), 400);
        }
      }),
      (c) => {
        const order = store.create(c.req.valid("json"));
        return c.json(order, 201);
      },
    )
    .get(
      "/orders",
      zValidator("query", z.object({ status: OrderStatus.optional() }), (result, c) => {
        if (!result.success) return c.json(errorBody("VALIDATION_ERROR", "status 값이 올바르지 않습니다"), 400);
      }),
      (c) => c.json({ items: store.list(c.req.valid("query").status) }),
    )
    .get("/orders/:id", (c) => {
      const order = store.get(c.req.param("id"));
      if (!order) return c.json(errorBody("NOT_FOUND", "주문을 찾을 수 없습니다"), 404);
      return c.json(order);
    })
    .post("/orders/:id/pay", (c) => {
      const result = store.pay(c.req.param("id"));
      if (result === "not_found") return c.json(errorBody("NOT_FOUND", "주문을 찾을 수 없습니다"), 404);
      if (result === "invalid_state") {
        return c.json(errorBody("CONFLICT", "pending 상태에서만 결제할 수 있습니다"), 409);
      }
      return c.json(result);
    });
}

export type AppType = ReturnType<typeof createOrderApp>;

async function main(): Promise<void> {
  const app = createOrderApp();

  const invalid = await app.request("/orders", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ customerId: "", amount: -1 }),
  });
  console.log("잘못된 입력:", invalid.status, await invalid.json());
  assert.equal(invalid.status, 400);

  const created = await app.request("/orders", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ customerId: "cust_1", amount: 12000 }),
  });
  const order = (await created.json()) as Order;
  console.log("생성:", created.status, order);
  assert.equal(created.status, 201);
  assert.equal(order.status, "pending");

  const paid = await app.request(`/orders/${order.id}/pay`, { method: "POST" });
  console.log("결제:", paid.status, await paid.json());
  assert.equal(paid.status, 200);

  const conflict = await app.request(`/orders/${order.id}/pay`, { method: "POST" });
  console.log("중복 결제:", conflict.status, await conflict.json());
  assert.equal(conflict.status, 409);

  const missing = await app.request("/orders/ord_999");
  console.log("없는 주문:", missing.status, await missing.json());
  assert.equal(missing.status, 404);

  const query = await app.request("/orders?status=paid");
  const list = (await query.json()) as { items: Order[] };
  console.log("paid 목록:", list.items.map((item) => item.id));
  assert.equal(list.items.length, 1);

  console.log("✅ 모든 테스트 통과!");
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await main();
}
