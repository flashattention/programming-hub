// Hono 로 주문 API 만들기: 라우팅, 미들웨어, zod 검증, 에러 처리
import { Hono } from "hono";
import { zValidator } from "@hono/zod-validator";
import { z } from "zod";

type Order = {
  id: string;
  customerId: string;
  amount: number;
  status: "paid" | "cancelled";
};

type AppEnv = { Variables: { requestId: string } };

const orders = new Map<string, Order>([
  ["A-1001", { id: "A-1001", customerId: "C-01", amount: 36000, status: "paid" }],
]);

const CreateOrderSchema = z.object({
  customerId: z.string().min(1),
  amount: z.number().int().positive(),
});

const app = new Hono<AppEnv>();

// 1. 미들웨어는 등록 순서대로 실행됩니다. next() 앞은 요청, 뒤는 응답 단계입니다.
app.use("*", async (c, next) => {
  const requestId = c.req.header("x-request-id") ?? crypto.randomUUID();
  c.set("requestId", requestId);
  c.header("x-request-id", requestId);
  const started = performance.now();
  await next();
  console.log(`${c.req.method} ${c.req.path} → ${c.res.status} (${Math.round(performance.now() - started)}ms)`);
});

app.get("/health", (c) => c.json({ ok: true, uptime: Math.round(process.uptime()) }));

app.get("/orders/:id", (c) => {
  const order = orders.get(c.req.param("id"));
  if (!order) return c.json({ error: { code: "NOT_FOUND", message: "주문을 찾을 수 없습니다" } }, 404);
  return c.json({ data: order });
});

app.get("/orders", (c) => c.json({ data: [...orders.values()] }));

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
    const id = `A-${1002 + orders.size}`;
    const order: Order = { id, ...body, status: "paid" };
    orders.set(id, order);
    c.header("location", `/orders/${id}`);
    return c.json({ data: order }, 201);
  },
);

// 2. 라우트에서 던진 예외는 onError 로 모입니다. 내부 메시지를 그대로 노출하지 않습니다.
app.onError((error, c) => {
  console.error("처리되지 않은 오류:", error.message);
  return c.json(
    { error: { code: "INTERNAL", message: "잠시 후 다시 시도해 주세요", requestId: c.get("requestId") } },
    500,
  );
});

app.notFound((c) => c.json({ error: { code: "NOT_FOUND", message: "경로를 찾을 수 없습니다" } }, 404));

// 3. 서버를 띄우지 않고 app.request() 로 요청을 보낼 수 있습니다.
const health = await app.request("/health");
console.log("GET /health:", health.status, await health.json());

const created = await app.request("/orders", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ customerId: "C-02", amount: 12500 }),
});
console.log("POST /orders:", created.status, "location:", created.headers.get("location"));
console.log("응답:", await created.json());

const invalid = await app.request("/orders", {
  method: "POST",
  headers: { "content-type": "application/json" },
  body: JSON.stringify({ customerId: "", amount: -1 }),
});
console.log("잘못된 입력:", invalid.status, await invalid.json());

const missing = await app.request("/orders/Z-9999");
console.log("없는 주문:", missing.status, await missing.json());
