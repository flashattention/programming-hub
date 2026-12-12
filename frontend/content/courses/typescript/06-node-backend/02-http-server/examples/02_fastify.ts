// Fastify 로 같은 주문 API 만들기: JSON Schema 검증, 훅, inject
import Fastify from "fastify";

type Order = {
  id: string;
  customerId: string;
  amount: number;
  status: "paid" | "cancelled";
};

const fastify = Fastify({ logger: false });
const orders = new Map<string, Order>([
  ["A-1001", { id: "A-1001", customerId: "C-01", amount: 36000, status: "paid" }],
]);

// 1. Fastify 는 JSON Schema 로 본문을 검증하고 직렬화합니다.
//    검증 실패는 자동으로 400 이 되며, 오류 메시지에 어떤 필드가 틀렸는지 담깁니다.
const createOrderSchema = {
  body: {
    type: "object",
    required: ["customerId", "amount"],
    additionalProperties: false,
    properties: {
      customerId: { type: "string", minLength: 1 },
      amount: { type: "integer", minimum: 1 },
    },
  },
  response: {
    201: {
      type: "object",
      properties: {
        data: {
          type: "object",
          properties: {
            id: { type: "string" },
            customerId: { type: "string" },
            amount: { type: "number" },
            status: { type: "string" },
          },
        },
      },
    },
  },
} as const;

// 2. onRequest 훅은 라우팅 전에 실행됩니다. 요청 ID 전파·인증·레이트 리밋에 적합합니다.
fastify.addHook("onRequest", async (request, reply) => {
  reply.header("x-request-id", request.id);
});

fastify.addHook("onResponse", async (request, reply) => {
  console.log(`${request.method} ${request.url} → ${reply.statusCode}`);
});

fastify.get("/health", async () => ({ ok: true }));

fastify.get<{ Params: { id: string } }>("/orders/:id", async (request, reply) => {
  const order = orders.get(request.params.id);
  if (!order) {
    return reply.code(404).send({ error: { code: "NOT_FOUND", message: "주문을 찾을 수 없습니다" } });
  }
  return { data: order };
});

fastify.post<{ Body: { customerId: string; amount: number } }>(
  "/orders",
  { schema: createOrderSchema },
  async (request, reply) => {
    const id = `A-${1002 + orders.size}`;
    const order: Order = { id, ...request.body, status: "paid" };
    orders.set(id, order);
    reply.code(201).header("location", `/orders/${id}`);
    return { data: order };
  },
);

// 3. setErrorHandler 는 예상치 못한 예외를 한 곳에서 응답으로 바꿉니다.
fastify.setErrorHandler((error: Error & { validation?: unknown }, request, reply) => {
  if (error.validation) {
    return reply.code(400).send({
      error: { code: "VALIDATION_ERROR", message: error.message },
    });
  }
  request.log.error(error);
  return reply.code(500).send({
    error: { code: "INTERNAL", message: "잠시 후 다시 시도해 주세요", requestId: request.id },
  });
});

fastify.setNotFoundHandler((request, reply) => {
  reply.code(404).send({ error: { code: "NOT_FOUND", path: request.url } });
});

// 4. inject() 는 실제 포트를 열지 않고 요청을 주입합니다. 테스트가 빠르고 병렬로 돌 수 있습니다.
const health = await fastify.inject({ method: "GET", url: "/health" });
console.log("GET /health:", health.statusCode, health.json());

const created = await fastify.inject({
  method: "POST",
  url: "/orders",
  payload: { customerId: "C-02", amount: 12500 },
});
console.log("POST /orders:", created.statusCode, created.headers.location, created.json());

const invalid = await fastify.inject({
  method: "POST",
  url: "/orders",
  payload: { customerId: "", amount: -1 },
});
console.log("잘못된 입력:", invalid.statusCode, invalid.json());

const missing = await fastify.inject({ method: "GET", url: "/orders/Z-9999" });
console.log("없는 주문:", missing.statusCode, missing.json());

await fastify.close();
