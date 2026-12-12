// 에이전트가 도구를 고르는 과정과, 위험한 도구의 확인 절차를 결정적으로 시뮬레이션합니다.
//
// 실제 LLM 은 설명을 읽고 도구를 선택합니다. 여기서는 키워드 점수로 그 판단을 흉내 냅니다.
// 중요한 것은 "설명이 명확해야 선택이 안정적"이고, "되돌릴 수 없는 도구는 확인을 받아야" 한다는 점입니다.
import assert from "node:assert/strict";
import { z } from "zod";

type ToolName = "lookup_order" | "list_orders" | "refund_order";

type ToolSpec = {
  name: ToolName;
  description: string;
  keywords: string[];
  dangerous: boolean;
};

const tools: ToolSpec[] = [
  {
    name: "lookup_order",
    description: "주문 ID 하나의 상태와 금액을 조회합니다. 변경 없이 읽기만 합니다.",
    keywords: ["조회", "상태", "알려", "ord_"],
    dangerous: false,
  },
  {
    name: "list_orders",
    description: "고객의 주문 목록을 조회합니다. 상태 필터와 개수 제한을 지원합니다.",
    keywords: ["목록", "고객", "보여", "여러"],
    dangerous: false,
  },
  {
    name: "refund_order",
    description: "결제된 주문을 환불합니다. 되돌릴 수 없으며 confirm 과 사유가 필요합니다.",
    keywords: ["환불", "취소", "돌려"],
    dangerous: true,
  },
];

type Order = { id: string; customerId: string; amount: number; status: "paid" | "refunded" };
const orders = new Map<string, Order>([
  ["ord_1", { id: "ord_1", customerId: "cust_1", amount: 32000, status: "paid" }],
  ["ord_2", { id: "ord_2", customerId: "cust_1", amount: 120000, status: "paid" }],
]);

function weight(keyword: string): number {
  if (keyword === "환불" || keyword === "취소" || keyword === "목록") return 3;
  if (keyword === "조회" || keyword === "보여" || keyword === "알려") return 2;
  return 1;
}

function selectTools(goal: string): { tool: ToolSpec; score: number }[] {
  return tools
    .map((tool) => ({
      tool,
      score:
        tool.keywords.reduce((sum, keyword) => sum + (goal.includes(keyword) ? weight(keyword) : 0), 0) +
        (goal.includes("주문") ? 1 : 0),
    }))
    .filter((entry) => entry.score > 0)
    .sort((a, b) => b.score - a.score || a.tool.name.localeCompare(b.tool.name));
}

type Plan =
  | { kind: "unsupported"; message: string }
  | { kind: "confirmation_required"; tool: ToolName; prompt: string }
  | { kind: "call"; tool: ToolName };

function plan(goal: string, confirmed: boolean): Plan {
  const [best] = selectTools(goal);
  if (!best) {
    return { kind: "unsupported", message: "사용 가능한 도구가 없습니다. 지원 범위를 안내하세요." };
  }
  if (best.tool.dangerous && !confirmed) {
    return {
      kind: "confirmation_required",
      tool: best.tool.name,
      prompt: "환불은 되돌릴 수 없습니다. 대상 주문과 사유를 확인한 뒤 confirm: true 로 다시 요청하세요.",
    };
  }
  return { kind: "call", tool: best.tool.name };
}

const LookupInput = z.object({ orderId: z.string().min(1) });
const ListInput = z.object({
  customerId: z.string().min(1),
  status: z.enum(["paid", "refunded"]).optional(),
  limit: z.number().int().min(1).max(20).default(10),
});
const RefundInput = z.object({
  orderId: z.string().min(1),
  reason: z.string().min(5),
  confirm: z.boolean(),
  approvalCode: z.string().min(3).optional(),
});

type ToolResult = { ok: true; data: unknown } | { ok: false; code: string; message: string };

function execute(name: ToolName, args: unknown): ToolResult {
  if (name === "lookup_order") {
    const parsed = LookupInput.safeParse(args);
    if (!parsed.success) return { ok: false, code: "INVALID_INPUT", message: parsed.error.message };
    const order = orders.get(parsed.data.orderId);
    return order ? { ok: true, data: order } : { ok: false, code: "NOT_FOUND", message: "주문이 없습니다" };
  }
  if (name === "list_orders") {
    const parsed = ListInput.safeParse(args);
    if (!parsed.success) return { ok: false, code: "INVALID_INPUT", message: parsed.error.message };
    const items = [...orders.values()]
      .filter((order) => order.customerId === parsed.data.customerId)
      .filter((order) => !parsed.data.status || order.status === parsed.data.status)
      .slice(0, parsed.data.limit);
    return { ok: true, data: { items } };
  }
  const parsed = RefundInput.safeParse(args);
  if (!parsed.success) return { ok: false, code: "INVALID_INPUT", message: parsed.error.message };
  const input = parsed.data;
  if (!input.confirm) return { ok: false, code: "CONFIRM_REQUIRED", message: "confirm: true 가 필요합니다" };
  const order = orders.get(input.orderId);
  if (!order) return { ok: false, code: "NOT_FOUND", message: "주문이 없습니다" };
  if (order.status === "refunded") return { ok: false, code: "ALREADY_REFUNDED", message: "이미 환불되었습니다" };
  if (order.amount > 50000 && !input.approvalCode) {
    return { ok: false, code: "APPROVAL_REQUIRED", message: "5만원 초과 환불은 approvalCode 가 필요합니다" };
  }
  const refunded: Order = { ...order, status: "refunded" };
  orders.set(order.id, refunded);
  return { ok: true, data: refunded };
}

const goals = [
  "ord_1 주문 상태를 조회해 줘",
  "고객 cust_1 의 주문 목록을 보여 줘",
  "ord_2 주문을 환불해 줘",
  "배송지를 서울로 바꿔 줘",
];
for (const goal of goals) {
  const ranked = selectTools(goal).map((entry) => `${entry.tool.name}:${entry.score}`);
  console.log(`"${goal}" → ${ranked.join(", ") || "도구 없음"}`);
}

assert.equal(selectTools(goals[0]!)[0]?.tool.name, "lookup_order");
assert.equal(selectTools(goals[1]!)[0]?.tool.name, "list_orders");
assert.equal(selectTools(goals[2]!)[0]?.tool.name, "refund_order");

assert.deepEqual(plan(goals[3]!, false), {
  kind: "unsupported",
  message: "사용 가능한 도구가 없습니다. 지원 범위를 안내하세요.",
});

const needsConfirm = plan(goals[2]!, false);
console.log("확인 필요:", needsConfirm);
assert.equal(needsConfirm.kind, "confirmation_required");
assert.equal(plan(goals[2]!, true).kind, "call");

const refused = execute("refund_order", { orderId: "ord_1", reason: "단순 변심", confirm: false });
assert.deepEqual(refused, { ok: false, code: "CONFIRM_REQUIRED", message: "confirm: true 가 필요합니다" });

const refunded = execute("refund_order", { orderId: "ord_1", reason: "단순 변심", confirm: true });
console.log("환불:", refunded);
assert.equal(refunded.ok, true);
assert.equal(execute("refund_order", { orderId: "ord_1", reason: "단순 변심", confirm: true }).ok, false);

const high = execute("refund_order", { orderId: "ord_2", reason: "배송 지연", confirm: true });
assert.deepEqual(high, { ok: false, code: "APPROVAL_REQUIRED", message: "5만원 초과 환불은 approvalCode 가 필요합니다" });

const approved = execute("refund_order", { orderId: "ord_2", reason: "배송 지연", confirm: true, approvalCode: "MGR-1" });
assert.equal(approved.ok, true);

const invalid = execute("refund_order", { orderId: "ord_2", reason: "짧", confirm: true });
assert.equal(invalid.ok, false);
if (!invalid.ok) assert.equal(invalid.code, "INVALID_INPUT");

const listed = execute("list_orders", { customerId: "cust_1", status: "refunded" });
assert.equal(listed.ok, true);
if (listed.ok) {
  const data = listed.data as { items: Order[] };
  assert.deepEqual(data.items.map((order) => order.id), ["ord_1", "ord_2"]);
}

console.log("✅ 모든 테스트 통과!");
