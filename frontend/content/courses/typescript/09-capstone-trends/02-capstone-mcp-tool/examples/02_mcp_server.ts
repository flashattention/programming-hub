// MCP 서버에 주문 도구 3개를 등록하고, 인메모리 전송으로 실제 호출을 테스트합니다.
//
// - lookup_order: 읽기 전용 조회
// - list_orders: 상태 필터와 개수 제한
// - refund_order: 되돌릴 수 없는 작업, confirm 과 승인 코드 필요
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { InMemoryTransport } from "@modelcontextprotocol/sdk/inMemory.js";
import { z } from "zod";
import assert from "node:assert/strict";

const OrderSchema = z.object({
  id: z.string(),
  customerId: z.string(),
  amount: z.number(),
  status: z.enum(["paid", "refunded"]),
});

type Order = z.infer<typeof OrderSchema>;
type CallResult = {
  content: { type: string; text?: string }[];
  structuredContent?: unknown;
  isError?: boolean;
};

class OrderRepo {
  private orders: Map<string, Order>;

  constructor(seed: Order[]) {
    this.orders = new Map(seed.map((order) => [order.id, order]));
  }

  get(id: string): Order | undefined {
    return this.orders.get(id);
  }

  list(status?: Order["status"], limit = 10): Order[] {
    return [...this.orders.values()]
      .filter((order) => !status || order.status === status)
      .slice(0, limit);
  }

  refund(id: string): Order | "not_found" | "already_refunded" {
    const order = this.orders.get(id);
    if (!order) return "not_found";
    if (order.status === "refunded") return "already_refunded";
    const refunded: Order = { ...order, status: "refunded" };
    this.orders.set(id, refunded);
    return refunded;
  }
}

const repo = new OrderRepo([
  { id: "ord_1", customerId: "cust_1", amount: 32000, status: "paid" },
  { id: "ord_2", customerId: "cust_1", amount: 120000, status: "paid" },
  { id: "ord_3", customerId: "cust_2", amount: 8000, status: "refunded" },
]);

const server = new McpServer({ name: "order-tools", version: "1.0.0" });

const text = (value: unknown) => [{ type: "text" as const, text: JSON.stringify(value) }];
const failure = (message: string) => ({ content: [{ type: "text" as const, text: message }], isError: true });

server.registerTool(
  "lookup_order",
  {
    title: "주문 조회",
    description: "주문 ID로 고객·금액·상태를 조회합니다. 데이터를 변경하지 않는 읽기 전용 도구입니다.",
    inputSchema: { orderId: z.string().min(1).describe("주문 ID. 예: ord_1") },
    outputSchema: OrderSchema.shape,
    annotations: { readOnlyHint: true },
  },
  async ({ orderId }) => {
    const order = repo.get(orderId);
    if (!order) return failure(`주문 ${orderId} 을 찾을 수 없습니다`);
    return { content: text(order), structuredContent: order };
  },
);

server.registerTool(
  "list_orders",
  {
    title: "주문 목록",
    description: "주문 목록을 최근 순으로 조회합니다. status 로 paid/refunded 를 필터링할 수 있습니다.",
    inputSchema: {
      status: z.enum(["paid", "refunded"]).optional(),
      limit: z.number().int().min(1).max(20).default(10),
    },
    outputSchema: { orders: z.array(OrderSchema) },
    annotations: { readOnlyHint: true },
  },
  async ({ status, limit }) => {
    const orders = repo.list(status, limit ?? 10);
    return { content: text({ orders }), structuredContent: { orders } };
  },
);

server.registerTool(
  "refund_order",
  {
    title: "주문 환불",
    description:
      "결제된 주문을 환불합니다. 되돌릴 수 없으므로 confirm: true 가 필요하고, 5만원 초과는 approvalCode 가 필요합니다.",
    inputSchema: {
      orderId: z.string().min(1),
      reason: z.string().min(5).max(200).describe("환불 사유. 5자 이상"),
      confirm: z.boolean().describe("되돌릴 수 없는 작업임을 확인했는지"),
      approvalCode: z.string().min(3).optional().describe("5만원 초과 환불 시 관리자 승인 코드"),
    },
    outputSchema: OrderSchema.shape,
  },
  async ({ orderId, reason, confirm, approvalCode }) => {
    if (!confirm) return failure("환불은 되돌릴 수 없습니다. confirm: true 로 다시 호출하세요.");
    const order = repo.get(orderId);
    if (!order) return failure(`주문 ${orderId} 을 찾을 수 없습니다`);
    if (order.amount > 50000 && !approvalCode) {
      return failure(`${order.amount}원 환불에는 approvalCode 가 필요합니다`);
    }
    const result = repo.refund(orderId);
    if (result === "not_found") return failure(`주문 ${orderId} 을 찾을 수 없습니다`);
    if (result === "already_refunded") return failure("이미 환불된 주문입니다");
    return { content: text({ ...result, reason }), structuredContent: result };
  },
);

const [clientTransport, serverTransport] = InMemoryTransport.createLinkedPair();
await server.connect(serverTransport);
const client = new Client({ name: "contract-test", version: "1.0.0" });
await client.connect(clientTransport);

const tools = await client.listTools();
console.log("도구:", tools.tools.map((tool) => tool.name).sort());
assert.deepEqual(tools.tools.map((tool) => tool.name).sort(), ["list_orders", "lookup_order", "refund_order"]);
assert.ok(tools.tools.every((tool) => (tool.description ?? "").length > 10), "모든 도구에 설명이 있어야 합니다");

const lookup = (await client.callTool({ name: "lookup_order", arguments: { orderId: "ord_1" } })) as CallResult;
console.log("lookup_order:", lookup.structuredContent);
assert.equal(lookup.isError, undefined);
assert.deepEqual(lookup.structuredContent, {
  id: "ord_1",
  customerId: "cust_1",
  amount: 32000,
  status: "paid",
});

const missing = (await client.callTool({ name: "lookup_order", arguments: { orderId: "ord_9" } })) as CallResult;
console.log("없는 주문:", missing.content[0]?.text);
assert.equal(missing.isError, true);

const listResult = (await client.callTool({
  name: "list_orders",
  arguments: { status: "paid", limit: 5 },
})) as CallResult;
const listed = listResult.structuredContent as { orders: Order[] };
console.log("paid 주문:", listed.orders.map((order) => order.id));
assert.deepEqual(listed.orders.map((order) => order.id), ["ord_1", "ord_2"]);

const noConfirm = (await client.callTool({
  name: "refund_order",
  arguments: { orderId: "ord_1", reason: "고객 단순 변심", confirm: false },
})) as CallResult;
assert.equal(noConfirm.isError, true, "confirm 없이는 환불할 수 없습니다");

const approved = (await client.callTool({
  name: "refund_order",
  arguments: { orderId: "ord_2", reason: "배송 지연 보상", confirm: true, approvalCode: "MGR-77" },
})) as CallResult;
console.log("고액 환불:", approved.structuredContent);
assert.equal((approved.structuredContent as Order).status, "refunded");

const again = (await client.callTool({
  name: "refund_order",
  arguments: { orderId: "ord_2", reason: "배송 지연 보상", confirm: true, approvalCode: "MGR-77" },
})) as CallResult;
assert.equal(again.isError, true, "같은 주문을 두 번 환불할 수 없습니다");

const invalid = (await client.callTool({
  name: "refund_order",
  arguments: { orderId: "ord_1", reason: "짧음", confirm: true },
})) as CallResult;
assert.equal(invalid.isError, true, "스키마를 통과하지 못한 입력은 오류여야 합니다");

console.log("✅ 모든 테스트 통과!");

await client.close();
await server.close();
