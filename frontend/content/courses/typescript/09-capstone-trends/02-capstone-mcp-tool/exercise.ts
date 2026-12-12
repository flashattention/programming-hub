// 실습: 주문 MCP 도구 3개 등록하기
//
// `registerOrderTools(server, repo)` 를 완성하세요.
//
// 1. lookup_order
//    - 설명: 주문 ID로 고객·금액·상태를 조회하는 읽기 전용 도구
//    - 입력: { orderId: string }
//    - 출력: Order
//    - 없는 주문이면 isError: true
//
// 2. list_orders
//    - 설명: 주문 목록을 조회하고 status 로 필터링
//    - 입력: { status?: "paid" | "refunded", limit?: number (1~20, 기본 10) }
//    - 출력: { orders: Order[] }
//
// 3. refund_order
//    - 설명: 결제된 주문을 환불. 되돌릴 수 없으므로 confirm 필요
//    - 입력: { orderId, reason(5자 이상), confirm: boolean, approvalCode?: string }
//    - 출력: Order
//    - confirm 이 false 면 isError
//    - 5만원 초과인데 approvalCode 가 없으면 isError
//    - 이미 환불된 주문이면 isError
//
// 도구 설명은 에이전트가 읽습니다. 무엇을 하는지, 부작용이 있는지 분명히 쓰세요.

import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { InMemoryTransport } from "@modelcontextprotocol/sdk/inMemory.js";
import { z } from "zod";
import assert from "node:assert/strict";

export const OrderSchema = z.object({
  id: z.string(),
  customerId: z.string(),
  amount: z.number(),
  status: z.enum(["paid", "refunded"]),
});

export type Order = z.infer<typeof OrderSchema>;

export class OrderRepo {
  private orders: Map<string, Order>;

  constructor(seed: Order[]) {
    this.orders = new Map(seed.map((order) => [order.id, order]));
  }

  get(id: string): Order | undefined {
    return this.orders.get(id);
  }

  list(status?: Order["status"], limit = 10): Order[] {
    return [...this.orders.values()].filter((order) => !status || order.status === status).slice(0, limit);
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

export function registerOrderTools(server: McpServer, repo: OrderRepo): void {
  // TODO: server.registerTool 로 세 도구를 등록하세요.
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
type CallResult = {
  content: { type: string; text?: string }[];
  structuredContent?: unknown;
  isError?: boolean;
};

const repo = new OrderRepo([
  { id: "ord_1", customerId: "cust_1", amount: 32000, status: "paid" },
  { id: "ord_2", customerId: "cust_1", amount: 120000, status: "paid" },
  { id: "ord_3", customerId: "cust_2", amount: 8000, status: "refunded" },
]);

const server = new McpServer({ name: "exercise-order-tools", version: "1.0.0" });
registerOrderTools(server, repo);

const [clientTransport, serverTransport] = InMemoryTransport.createLinkedPair();
await server.connect(serverTransport);
const client = new Client({ name: "exercise-test", version: "1.0.0" });
await client.connect(clientTransport);

const tools = await client.listTools();
assert.deepEqual(
  tools.tools.map((tool) => tool.name).sort(),
  ["list_orders", "lookup_order", "refund_order"],
  "세 도구가 모두 등록되어야 합니다",
);
assert.ok(tools.tools.every((tool) => (tool.description ?? "").length >= 10), "도구 설명은 10자 이상이어야 합니다");

const found = (await client.callTool({ name: "lookup_order", arguments: { orderId: "ord_1" } })) as CallResult;
assert.equal(found.isError, undefined, "조회는 성공해야 합니다");
assert.deepEqual(found.structuredContent, {
  id: "ord_1",
  customerId: "cust_1",
  amount: 32000,
  status: "paid",
});

const missing = (await client.callTool({ name: "lookup_order", arguments: { orderId: "ord_9" } })) as CallResult;
assert.equal(missing.isError, true, "없는 주문은 isError 여야 합니다");

const listed = (await client.callTool({ name: "list_orders", arguments: { status: "paid" } })) as CallResult;
const orders = (listed.structuredContent as { orders: Order[] }).orders;
assert.deepEqual(orders.map((order) => order.id), ["ord_1", "ord_2"], "paid 주문만 반환해야 합니다");

const noConfirm = (await client.callTool({
  name: "refund_order",
  arguments: { orderId: "ord_1", reason: "고객 단순 변심", confirm: false },
})) as CallResult;
assert.equal(noConfirm.isError, true, "confirm 없이는 환불할 수 없습니다");

const high = (await client.callTool({
  name: "refund_order",
  arguments: { orderId: "ord_2", reason: "배송 지연 보상", confirm: true },
})) as CallResult;
assert.equal(high.isError, true, "5만원 초과는 approvalCode 가 필요합니다");

const refunded = (await client.callTool({
  name: "refund_order",
  arguments: { orderId: "ord_2", reason: "배송 지연 보상", confirm: true, approvalCode: "MGR-77" },
})) as CallResult;
assert.equal(refunded.isError, undefined, "승인된 고액 환불은 성공해야 합니다");
assert.equal((refunded.structuredContent as Order).status, "refunded");

const again = (await client.callTool({
  name: "refund_order",
  arguments: { orderId: "ord_2", reason: "배송 지연 보상", confirm: true, approvalCode: "MGR-77" },
})) as CallResult;
assert.equal(again.isError, true, "이미 환불된 주문은 다시 환불할 수 없습니다");

const invalid = (await client.callTool({
  name: "refund_order",
  arguments: { orderId: "ord_1", reason: "짧", confirm: true },
})) as CallResult;
assert.equal(invalid.isError, true, "5자 미만 사유는 스키마에서 거부되어야 합니다");

console.log("✅ 모든 테스트 통과!");

await client.close();
await server.close();
