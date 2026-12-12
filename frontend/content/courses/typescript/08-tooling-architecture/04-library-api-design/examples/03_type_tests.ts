// 라이브러리 공개 API 의 타입 계약을 타입 레벨 테스트로 고정합니다.
//
// - 브랜드 타입으로 ID 혼용을 막습니다.
// - 판별 유니온으로 상태별 필드를 구분합니다.
// - Equal/Expect 로 공개 시그니처가 바뀌지 않았는지 검사합니다.
import assert from "node:assert/strict";

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type Brand<T, Name extends string> = T & { readonly __brand: Name };
type UserId = Brand<string, "UserId">;
type OrderId = Brand<string, "OrderId">;

type OrderStatus = "paid" | "shipped" | "cancelled";

type Order = {
  readonly id: OrderId;
  readonly userId: UserId;
  readonly amount: number;
  readonly status: OrderStatus;
};

type CreateOrderInput = {
  readonly userId: UserId;
  readonly amount: number;
};

type Payment = { kind: "card"; last4: string } | { kind: "transfer"; bank: string };

function asUserId(value: string): UserId {
  if (!value.startsWith("user_")) throw new Error("userId 는 user_ 로 시작해야 합니다");
  return value as UserId;
}

function createOrder(input: CreateOrderInput): Order {
  if (!Number.isInteger(input.amount) || input.amount <= 0) {
    throw new Error("amount 는 0보다 큰 정수여야 합니다");
  }
  return Object.freeze({
    id: `order_${input.userId.slice(5)}_1` as OrderId,
    userId: input.userId,
    amount: input.amount,
    status: "paid" as const,
  });
}

function describePayment(payment: Payment): string {
  switch (payment.kind) {
    case "card":
      return `카드 ****${payment.last4}`;
    case "transfer":
      return `계좌 이체 ${payment.bank}`;
    default: {
      const exhaustive: never = payment;
      return exhaustive;
    }
  }
}

// ---- 타입 레벨 계약
type _t1 = Expect<Equal<ReturnType<typeof createOrder>, Order>>;
type _t2 = Expect<Equal<Parameters<typeof createOrder>[0], CreateOrderInput>>;
type _t3 = Expect<Equal<Order["status"], "paid" | "shipped" | "cancelled">>;
type _t4 = Expect<Equal<Payment["kind"], "card" | "transfer">>;

// @ts-expect-error 일반 string 은 UserId 가 아닙니다
const plain: UserId = "user_1";
// @ts-expect-error amount 는 number 여야 합니다
const wrongAmount: CreateOrderInput = { userId: asUserId("user_1"), amount: "1000" };
const mutated: Order = { ...createOrder({ userId: asUserId("user_1"), amount: 1000 }) };
// @ts-expect-error status 는 readonly 입니다
mutated.status = "cancelled";

const order = createOrder({ userId: asUserId("user_42"), amount: 36000 });
console.log("order:", order);
assert.equal(order.amount, 36000);
assert.equal(Object.isFrozen(order), true, "공개 객체는 불변으로 반환하는 편이 안전합니다");
assert.equal(describePayment({ kind: "card", last4: "1234" }), "카드 ****1234");
assert.equal(describePayment({ kind: "transfer", bank: "국민" }), "계좌 이체 국민");

assert.throws(() => asUserId("42"), /user_/, "브랜드 타입 생성 함수는 런타임 검증도 해야 합니다");
assert.throws(() => createOrder({ userId: asUserId("user_1"), amount: 0 }), /0보다 큰 정수/);

// 위 @ts-expect-error 줄은 타입 검사를 통과해야 합니다. 실행 시에는 사용하지 않습니다.
void plain;
void wrongAmount;

console.log("✅ 모든 테스트 통과!");
