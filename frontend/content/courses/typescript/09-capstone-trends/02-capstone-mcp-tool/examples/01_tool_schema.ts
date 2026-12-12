// MCP 도구의 입력 스키마와 환불 정책을 먼저 설계합니다.
//
// 에이전트가 호출할 도구는 "이름·설명·입력 스키마·권한"이 모두 계약입니다.
// 이 예제는 SDK 없이 스키마 검증과 정책 판단만 분리해 보여 줍니다.
import assert from "node:assert/strict";
import { z } from "zod";

type Order = {
  id: string;
  customerId: string;
  amount: number;
  status: "paid" | "refunded";
};

const RefundInput = z.object({
  orderId: z.string().min(1),
  reason: z.string().min(5).max(200),
  confirm: z.boolean(),
  approvalCode: z.string().min(3).optional(),
});

type RefundInput = z.infer<typeof RefundInput>;

const orders = new Map<string, Order>([
  ["ord_1", { id: "ord_1", customerId: "cust_1", amount: 32000, status: "paid" }],
  ["ord_2", { id: "ord_2", customerId: "cust_1", amount: 120000, status: "paid" }],
  ["ord_3", { id: "ord_3", customerId: "cust_2", amount: 8000, status: "refunded" }],
]);

type Decision =
  | { allowed: true; order: Order }
  | { allowed: false; code: "INVALID_INPUT" | "NOT_FOUND" | "ALREADY_REFUNDED" | "CONFIRM_REQUIRED" | "APPROVAL_REQUIRED"; message: string; details?: string[] };

const AUTO_APPROVAL_LIMIT = 50000;

function validateRefund(raw: unknown): Decision {
  const parsed = RefundInput.safeParse(raw);
  if (!parsed.success) {
    return {
      allowed: false,
      code: "INVALID_INPUT",
      message: "환불 입력이 올바르지 않습니다",
      details: parsed.error.issues.map((issue) => `${issue.path.join(".")}: ${issue.message}`),
    };
  }
  const input = parsed.data;
  if (!input.confirm) {
    return { allowed: false, code: "CONFIRM_REQUIRED", message: "되돌릴 수 없는 작업이므로 confirm: true 가 필요합니다" };
  }
  const order = orders.get(input.orderId);
  if (!order) return { allowed: false, code: "NOT_FOUND", message: `주문 ${input.orderId} 을 찾을 수 없습니다` };
  if (order.status === "refunded") {
    return { allowed: false, code: "ALREADY_REFUNDED", message: "이미 환불된 주문입니다" };
  }
  if (order.amount > AUTO_APPROVAL_LIMIT && !input.approvalCode) {
    return {
      allowed: false,
      code: "APPROVAL_REQUIRED",
      message: `${AUTO_APPROVAL_LIMIT}원 초과 환불은 approvalCode 가 필요합니다`,
    };
  }
  return { allowed: true, order };
}

const cases: { label: string; input: unknown }[] = [
  { label: "정상 소액", input: { orderId: "ord_1", reason: "고객 단순 변심", confirm: true } },
  { label: "확인 없음", input: { orderId: "ord_1", reason: "고객 단순 변심", confirm: false } },
  { label: "없는 주문", input: { orderId: "ord_9", reason: "고객 단순 변심", confirm: true } },
  { label: "이미 환불", input: { orderId: "ord_3", reason: "고객 단순 변심", confirm: true } },
  { label: "고액 미승인", input: { orderId: "ord_2", reason: "고객 요청", confirm: true } },
  { label: "고액 승인", input: { orderId: "ord_2", reason: "고객 요청", confirm: true, approvalCode: "MGR-77" } },
  { label: "사유 부족", input: { orderId: "ord_1", reason: "환불", confirm: true } },
];

for (const item of cases) {
  const decision = validateRefund(item.input);
  console.log(item.label, "→", decision.allowed ? "허용" : `${decision.code}: ${decision.message}`);
}

assert.equal(validateRefund(cases[0]?.input).allowed, true);
assert.equal(validateRefund(cases[4]?.input).allowed, false);
assert.equal(validateRefund(cases[5]?.input).allowed, true);

// 같은 입력을 두 번 보내도 결과가 같아야 합니다. 도구는 멱등하게 설계합니다.
const first = validateRefund(cases[0]?.input);
const second = validateRefund(cases[0]?.input);
assert.deepEqual(first, second);

console.log("✅ 모든 테스트 통과!");
