// zod 스키마를 단일 진실로 삼아 타입과 런타임 검증을 함께 만듭니다.
//
// - 스키마에서 타입을 추론합니다.
// - 경계(JSON.parse 결과)에서 safeParse 로 검증합니다.
// - 도메인 상태 전이를 판별 유니온 Result 로 표현합니다.
import assert from "node:assert/strict";
import { z } from "zod";

const OrderStatus = z.enum(["pending", "paid", "cancelled"]);

const OrderSchema = z.object({
  id: z.string().min(1),
  customerId: z.string().min(1),
  amount: z.number().int().positive(),
  status: OrderStatus,
  createdAt: z.string().min(1),
});

// 생성 입력은 공개 필드만 받고, 알 수 없는 키는 거부합니다.
const CreateOrderSchema = OrderSchema.pick({ customerId: true, amount: true }).strict();

type Order = z.infer<typeof OrderSchema>;
type CreateOrder = z.infer<typeof CreateOrderSchema>;

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;
type _t1 = Expect<Equal<Order["status"], "pending" | "paid" | "cancelled">>;
type _t2 = Expect<Equal<CreateOrder, { customerId: string; amount: number }>>;

function parseCreateOrder(body: unknown):
  | { ok: true; value: CreateOrder }
  | { ok: false; issues: { path: string; message: string }[] } {
  const result = CreateOrderSchema.safeParse(body);
  if (result.success) return { ok: true, value: result.data };
  return {
    ok: false,
    issues: result.error.issues.map((issue) => ({
      path: issue.path.join(".") || "(root)",
      message: issue.message,
    })),
  };
}

type PaymentResult =
  | { ok: true; order: Order }
  | { ok: false; reason: "not_found" | "invalid_state" };

function pay(order: Order | undefined): PaymentResult {
  if (!order) return { ok: false, reason: "not_found" };
  if (order.status !== "pending") return { ok: false, reason: "invalid_state" };
  return { ok: true, order: { ...order, status: "paid" } };
}

const valid = parseCreateOrder({ customerId: "cust_1", amount: 12000 });
console.log("valid:", valid);
assert.equal(valid.ok, true);

const negative = parseCreateOrder({ customerId: "cust_1", amount: -100 });
console.log("negative:", negative);
assert.equal(negative.ok, false);
if (!negative.ok) {
  assert.equal(negative.issues.some((issue) => issue.path === "amount"), true, "amount 오류를 찾아야 합니다");
}

const extraKey = parseCreateOrder({ customerId: "cust_1", amount: 12000, status: "paid" });
console.log("extra key:", extraKey);
assert.equal(extraKey.ok, false, "strict 스키마는 알 수 없는 키를 거부해야 합니다");

const raw: unknown = JSON.parse(
  '{"id":"ord_1","customerId":"cust_1","amount":12000,"status":"pending","createdAt":"2026-12-13T09:00:00Z"}',
);
const order = OrderSchema.parse(raw);
assert.equal(order.status, "pending");

const paid = pay(order);
assert.equal(paid.ok, true);
if (paid.ok) {
  assert.equal(paid.order.status, "paid");
  const again = pay(paid.order);
  assert.deepEqual(again, { ok: false, reason: "invalid_state" });
}

assert.deepEqual(pay(undefined), { ok: false, reason: "not_found" });

// 경계에서 검증하지 않으면 잘못된 JSON 이 도메인 깊숙이 들어옵니다.
const bad = OrderSchema.safeParse({ ...order, status: "refunded" });
assert.equal(bad.success, false, "알 수 없는 상태는 경계에서 거부해야 합니다");

console.log("✅ 모든 테스트 통과!");
