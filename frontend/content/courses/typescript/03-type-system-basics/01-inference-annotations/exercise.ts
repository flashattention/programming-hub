// 실습: 타입 추론과 애너테이션
//
// 쇼핑몰 주문 모듈의 타입이 너무 넓게 추론되어 있습니다. 네 곳을 고치세요.
//
// 1. ORDER_STATUSES
//    OrderStatus 가 string 이 아니라 "pending" | "paid" | "shipped" | "delivered" 가 되도록 하세요.
//    (배열은 그대로 두고 타입만 좁히면 됩니다)
//
// 2. PAYMENT_CONFIG
//    모든 값이 리터럴 타입으로 남고, 읽기 전용이 되도록 하세요.
//
// 3. createLineItem(sku, quantity)
//    반환 객체의 kind 가 string 이 아니라 "item" 이어야 합니다. (반환 타입을 적거나 as const)
//
// 4. nextStatus(status)  — 런타임
//    ORDER_STATUSES 순서상 다음 상태를 돌려줍니다. 마지막 상태("delivered")면 그대로 돌려줍니다.
//    예: nextStatus("pending") → "paid", nextStatus("delivered") → "delivered"
//
// 5. totalByStatus(orders, status)  — 런타임
//    status 가 일치하는 주문의 amount 합계를 돌려줍니다. (콜백 매개변수에는 타입을 적지 않아도 됩니다)
//
// 채점: 맨 아래 타입 테스트(Expect<Equal<…>>, @ts-expect-error)가 타입 검사를 통과하고,
//       assert 가 모두 성공해야 합니다.

import assert from "node:assert/strict";

// TODO: OrderStatus 가 리터럴 유니온이 되도록 고치세요.
const ORDER_STATUSES = ["pending", "paid", "shipped", "delivered"];
type OrderStatus = (typeof ORDER_STATUSES)[number];

// TODO: 리터럴 타입 + 읽기 전용으로 고정하세요.
const PAYMENT_CONFIG = { provider: "toss", currency: "KRW", maxRetries: 3 };

// TODO: kind 가 "item" 리터럴 타입이 되게 하세요.
function createLineItem(sku: string, quantity: number) {
  return { kind: "item", sku, quantity };
}

type Order = { id: string; status: OrderStatus; amount: number };

function nextStatus(status: OrderStatus): OrderStatus {
  // TODO: ORDER_STATUSES 에서 status 의 위치를 찾아 다음 값을 돌려주세요. 없으면(마지막이면) status 그대로.
  return status;
}

function totalByStatus(orders: readonly Order[], status: OrderStatus): number {
  // TODO: filter 와 reduce 로 status 가 같은 주문의 amount 합계를 구하세요.
  return 0;
}

console.log(nextStatus("pending"), createLineItem("KB-0087", 2));

// ---- 자가 채점 (이 아래는 수정하지 마세요)
type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends (<T>() => T extends Y ? 1 : 2) ? true : false;
type Expect<T extends true> = T;

// 1. 상태 목록에서 끌어낸 유니온 (as const 가 없으면 string 이 됩니다)
type _t1 = Expect<Equal<OrderStatus, "pending" | "paid" | "shipped" | "delivered">>;
// 2. 설정 객체: 리터럴 타입 + 읽기 전용
type _t2 = Expect<Equal<typeof PAYMENT_CONFIG, { readonly provider: "toss"; readonly currency: "KRW"; readonly maxRetries: 3 }>>;
// @ts-expect-error  PAYMENT_CONFIG 는 읽기 전용이어야 합니다 (이 줄이 오류가 아니면 실패)
const _assignCheck = () => { PAYMENT_CONFIG.maxRetries = 10; };
// 3. kind 는 넓혀지지 않은 "item"
const sampleItem = createLineItem("KB-0087", 1);
type _t3 = Expect<Equal<typeof sampleItem.kind, "item">>;
type _t4 = Expect<Equal<typeof sampleItem.quantity, number>>;

// 4. nextStatus
assert.equal(nextStatus("pending"), "paid", "pending 다음은 paid 입니다");
assert.equal(nextStatus("paid"), "shipped", "paid 다음은 shipped 입니다");
assert.equal(nextStatus("shipped"), "delivered", "shipped 다음은 delivered 입니다");
assert.equal(nextStatus("delivered"), "delivered", "마지막 상태는 그대로 돌려줘야 합니다");

// 5. totalByStatus
const orders: Order[] = [
  { id: "A-1001", status: "paid", amount: 36000 },
  { id: "A-1002", status: "pending", amount: 8500 },
  { id: "A-1003", status: "paid", amount: 129000 },
  { id: "A-1004", status: "shipped", amount: 54000 },
];
assert.equal(totalByStatus(orders, "paid"), 165000, "paid 주문의 합계는 165000 입니다");
assert.equal(totalByStatus(orders, "shipped"), 54000, "shipped 주문의 합계는 54000 입니다");
assert.equal(totalByStatus(orders, "delivered"), 0, "해당 상태의 주문이 없으면 0 입니다");
assert.equal(totalByStatus([], "paid"), 0, "주문이 없으면 0 입니다");
assert.equal(PAYMENT_CONFIG.maxRetries, 3, "설정 값은 바뀌지 않아야 합니다");
console.log("✅ 모든 테스트 통과!");
