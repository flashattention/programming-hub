// 실습: 유틸리티 타입 직접 구현하기
//
// 아래 일곱 타입을 직접 구현하세요. 내장 Partial·Pick·Omit 등을 쓰지 말고
// 매핑된 타입·조건부 타입·infer 로 만드세요.
//
// 1. MyPartial<T>    — 모든 프로퍼티를 선택적으로
// 2. MyRequired<T>   — 모든 프로퍼티를 필수로
// 3. MyPick<T, K>    — T 에서 K 키만 골라내기 (K extends keyof T)
// 4. MyOmit<T, K>    — T 에서 K 키를 제거 (K extends keyof any)
// 5. MyRecord<K, T>  — K 의 모든 키를 T 값으로 갖는 객체
// 6. MyReturnType<T> — 함수 타입 T 의 반환 타입
// 7. MyAwaited<T>    — Promise 를 재귀적으로 벗긴 타입

import assert from "node:assert/strict";

type Order = {
  id: string;
  customerId: string;
  amount: number;
  status: "paid" | "shipped";
  internalNote: string;
  readonly createdAt: string;
};
type Status = Order["status"];

// TODO: { [K in keyof T]?: T[K] }
type MyPartial<T> = any;

// TODO: { [K in keyof T]-?: T[K] }
type MyRequired<T> = any;

// TODO: { [P in K]: T[P] }
type MyPick<T, K extends keyof T> = any;

// TODO: MyPick<T, Exclude<keyof T, K>>
type MyOmit<T, K extends keyof any> = any;

// TODO: { [P in K]: T }
type MyRecord<K extends keyof any, T> = any;

// TODO: T extends (...args: any[]) => infer R ? R : never
type MyReturnType<T> = any;

// TODO: T extends PromiseLike<infer U> ? MyAwaited<U> : T
type MyAwaited<T> = any;

// ---- 자가 채점 (이 아래는 수정하지 마세요)
type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type _t1 = Expect<Equal<MyPartial<Order>, { id?: string; customerId?: string; amount?: number; status?: "paid" | "shipped"; internalNote?: string; readonly createdAt?: string }>>;
type _t2 = Expect<Equal<MyRequired<{ id?: string; note?: string }>, { id: string; note: string }>>;
type _t3 = Expect<Equal<MyPick<Order, "id" | "amount">, { id: string; amount: number }>>;
type _t4 = Expect<
  Equal<
    MyOmit<Order, "internalNote">,
    { id: string; customerId: string; amount: number; status: "paid" | "shipped"; readonly createdAt: string }
  >
>;
type _t5 = Expect<Equal<MyRecord<Status, number>, { paid: number; shipped: number }>>;

function createOrder(customerId: string, amount: number) {
  return { id: "A-1001", customerId, amount };
}
async function loadOrder(): Promise<{ id: string; amount: number }> {
  return { id: "A-1002", amount: 8500 };
}

type Created = MyReturnType<typeof createOrder>;
type Loaded = MyAwaited<Promise<Promise<{ id: string }>>>;
type _t6 = Expect<Equal<Created, { id: string; customerId: string; amount: number }>>;
type _t7 = Expect<Equal<Loaded, { id: string }>>;

const order: Order = {
  id: "A-1001",
  customerId: "C-01",
  amount: 36000,
  status: "paid",
  internalNote: "선물 포장",
  createdAt: "2026-12-01T09:00:00Z",
};

const patch: MyPartial<Order> = { amount: 41000 };
assert.equal(patch.amount, 41000, "MyPartial 은 일부 필드만 허용해야 합니다");
assert.equal(patch.id, undefined, "선택 필드는 생략할 수 있어야 합니다");

const required: MyRequired<{ id?: string; note?: string }> = { id: "A-1", note: "" };
assert.equal(required.id, "A-1", "MyRequired 는 선택 필드를 필수로 만들어야 합니다");

const summary: MyPick<Order, "id" | "status"> = { id: order.id, status: order.status };
assert.equal(summary.status, "paid", "MyPick 은 지정한 키만 남겨야 합니다");

const publicOrder: MyOmit<Order, "internalNote"> = {
  id: order.id,
  customerId: order.customerId,
  amount: order.amount,
  status: order.status,
  createdAt: order.createdAt,
};
assert.equal(publicOrder.amount, 36000, "MyOmit 은 지정한 키를 제거해야 합니다");
// @ts-expect-error — internalNote 는 제거되었습니다
publicOrder.internalNote;

const counts: MyRecord<Status, number> = { paid: 2, shipped: 1 };
assert.equal(counts.paid, 2, "MyRecord 는 모든 키를 요구해야 합니다");

const created = createOrder("C-02", 8500);
const createdTyped: Created = created;
assert.equal(createdTyped.customerId, "C-02", "MyReturnType 은 함수의 반환 타입이어야 합니다");

const loaded = await loadOrder();
const loadedTyped: Loaded = loaded;
assert.equal(loadedTyped.id, "A-1002", "MyAwaited 는 Promise 를 벗겨야 합니다");

const badCounts = () => {
  // @ts-expect-error — shipped 키가 빠졌습니다
  const incomplete: MyRecord<Status, number> = { paid: 2 };
  return incomplete;
};
void badCounts;

console.log("✅ 모든 테스트 통과!");
