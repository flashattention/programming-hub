// 실습: 주문 HTTP API 완성하기
//
// createApp(deps) 를 완성하세요. 서버를 실제로 띄우지 않고 app.request() 로 채점합니다.
//
// 요구 사항
// 1. 모든 응답에 x-request-id 헤더를 붙입니다. 요청 헤더에 값이 있으면 그 값을,
//    없으면 crypto.randomUUID() 로 만든 값을 씁니다.
// 2. GET /health → 200 { ok: true }
// 3. GET /orders → 200 { data: Order[] }
// 4. GET /orders/:id → 있으면 200 { data: Order }, 없으면 404 { error: { code: "NOT_FOUND", ... } }
// 5. POST /orders → zod 로 { customerId: 1자 이상, amount: 1 이상 정수 } 를 검증합니다.
//    - 성공: deps.newId() 로 ID 를 만들고 status "paid" 로 저장한 뒤
//            201, location 헤더, { data: order } 를 반환합니다.
//    - 실패: 400 { error: { code: "VALIDATION_ERROR", issues: [{ path, message }] } }
// 6. 저장소에서 던진 예외는 500 { error: { code: "INTERNAL", requestId } } 로 바꿉니다.
// 7. 없는 경로는 404 { error: { code: "NOT_FOUND" } } 로 응답합니다.

import assert from "node:assert/strict";
import { zValidator } from "@hono/zod-validator";
import { Hono } from "hono";
import { z } from "zod";

export type Order = {
  id: string;
  customerId: string;
  amount: number;
  status: "paid" | "cancelled";
};

export type OrderRepo = {
  find(id: string): Promise<Order | undefined>;
  list(): Promise<Order[]>;
  save(order: Order): Promise<void>;
};

export type AppDeps = {
  repo: OrderRepo;
  newId: () => string;
};

type AppEnv = { Variables: { requestId: string } };

const CreateOrderSchema = z.object({
  customerId: z.string().min(1),
  amount: z.number().int().positive(),
});

export function createApp(deps: AppDeps): Hono<AppEnv> {
  const app = new Hono<AppEnv>();

  app.use("*", async (c, next) => {
    const requestId = c.req.header("x-request-id") ?? crypto.randomUUID();
    c.set("requestId", requestId);
    c.header("x-request-id", requestId);
    await next();
  });

  app.get("/health", (c) => c.json({ ok: true }));

  app.get("/orders", async (c) => {
    const orders = await deps.repo.list();
    return c.json({ data: orders });
  });

  app.get("/orders/:id", async (c) => {
    const order = await deps.repo.find(c.req.param("id"));
    if (!order) {
      return c.json({ error: { code: "NOT_FOUND", message: "주문을 찾을 수 없습니다" } }, 404);
    }
    return c.json({ data: order });
  });

  app.post(
    "/orders",
    zValidator("json", CreateOrderSchema, (result, c) => {
      if (!result.success) {
        return c.json(
          {
            error: {
              code: "VALIDATION_ERROR",
              issues: result.error.issues.map((issue) => ({
                path: issue.path.join("."),
                message: issue.message,
              })),
            },
          },
          400,
        );
      }
    }),
    async (c) => {
      const body = c.req.valid("json");
      const order: Order = {
        id: deps.newId(),
        customerId: body.customerId,
        amount: body.amount,
        status: "paid",
      };
      await deps.repo.save(order);
      c.header("location", `/orders/${order.id}`);
      return c.json({ data: order }, 201);
    },
  );

  app.onError((error, c) => {
    console.error("요청 처리 실패:", error.message);
    return c.json(
      {
        error: {
          code: "INTERNAL",
          message: "잠시 후 다시 시도해 주세요",
          requestId: c.get("requestId"),
        },
      },
      500,
    );
  });

  app.notFound((c) => c.json({ error: { code: "NOT_FOUND", message: "경로를 찾을 수 없습니다" } }, 404));

  return app;
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const store = new Map<string, Order>();
let shouldFail = false;

const repo: OrderRepo = {
  async find(id) {
    if (shouldFail) throw new Error("db down");
    return store.get(id);
  },
  async list() {
    if (shouldFail) throw new Error("db down");
    return [...store.values()];
  },
  async save(order) {
    store.set(order.id, order);
  },
};

const app = createApp({ repo, newId: () => "A-9001" });

const health = await app.request("/health");
assert.equal(health.status, 200, "GET /health 는 200 이어야 합니다");
assert.ok(health.headers.get("x-request-id"), "모든 응답에 x-request-id 가 있어야 합니다");

const created = await app.request("/orders", {
  method: "POST",
  headers: { "content-type": "application/json", "x-request-id": "req-test" },
  body: JSON.stringify({ customerId: "C-77", amount: 21000 }),
});
assert.equal(created.status, 201, "유효한 주문 생성은 201 이어야 합니다");
assert.equal(created.headers.get("x-request-id"), "req-test", "들어온 요청 ID 를 그대로 돌려줘야 합니다");
assert.equal(created.headers.get("location"), "/orders/A-9001", "location 헤더에 새 주문 경로가 있어야 합니다");
const createdBody = (await created.json()) as { data: Order };
assert.equal(createdBody.data.id, "A-9001", "newId() 결과를 주문 ID 로 써야 합니다");
assert.equal(createdBody.data.status, "paid", "새 주문의 상태는 paid 입니다");
assert.equal(store.get("A-9001")?.customerId, "C-77", "저장소에 주문이 저장되어야 합니다");

const invalid = await app.request("/orders", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ customerId: "", amount: -5 }),
});
assert.equal(invalid.status, 400, "검증 실패는 400 이어야 합니다");
const invalidBody = (await invalid.json()) as { error: { code: string; issues: Array<{ path: string }> } };
assert.equal(invalidBody.error.code, "VALIDATION_ERROR", "검증 오류 코드를 담아야 합니다");
assert.ok(
  invalidBody.error.issues.some((issue) => issue.path === "amount"),
  "amount 필드 오류 경로가 포함되어야 합니다",
);

const missing = await app.request("/orders/Z-1");
assert.equal(missing.status, 404, "없는 주문은 404 여야 합니다");
const missingBody = (await missing.json()) as { error: { code: string } };
assert.equal(missingBody.error.code, "NOT_FOUND", "없는 주문의 오류 코드는 NOT_FOUND 입니다");

const list = await app.request("/orders");
assert.equal(list.status, 200, "목록 조회는 200 이어야 합니다");
const listBody = (await list.json()) as { data: Order[] };
assert.equal(listBody.data.length, 1, "저장된 주문 한 건이 목록에 나와야 합니다");

shouldFail = true;
const failed = await app.request("/orders/Z-1", { headers: { "x-request-id": "req-fail" } });
assert.equal(failed.status, 500, "저장소 예외는 500 이어야 합니다");
const failedBody = (await failed.json()) as { error: { code: string; requestId: string } };
assert.equal(failedBody.error.code, "INTERNAL", "내부 오류 코드를 반환해야 합니다");
assert.equal(failedBody.error.requestId, "req-fail", "오류 응답에 요청 ID 가 포함되어야 합니다");
assert.equal(failed.headers.get("x-request-id"), "req-fail", "오류 응답에도 요청 ID 헤더가 있어야 합니다");
shouldFail = false;

const notFound = await app.request("/unknown");
assert.equal(notFound.status, 404, "등록되지 않은 경로는 404 여야 합니다");
const notFoundBody = (await notFound.json()) as { error: { code: string } };
assert.equal(notFoundBody.error.code, "NOT_FOUND", "notFound 응답에도 오류 코드가 있어야 합니다");

console.log("✅ 모든 테스트 통과!");
