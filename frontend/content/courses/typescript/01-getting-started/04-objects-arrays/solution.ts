// 정답: 주문 목록 집계와 불변 업데이트
//
// 주문 목록(Order[])을 다루는 함수 다섯 개를 완성하세요.
// 모든 함수는 넘겨받은 배열과 그 안의 객체를 "변경하지 않아야" 합니다. 채점에서 확인합니다.
//
// 1. totalRevenue(orders)
//    status 가 "cancelled" 가 아닌 주문의 amount 합계
//
// 2. idsByCustomer(orders, customer)
//    해당 고객의 주문 id 배열 (원래 순서 유지)
//
// 3. markShipped(orders, id)
//    id 가 일치하는 주문의 status 만 "shipped" 로 바뀐 "새 배열"을 돌려줍니다.
//    - 원본 배열과 원본 객체는 그대로여야 합니다
//    - 바뀌지 않은 주문은 원래 객체를 그대로 담습니다(새로 만들지 않기)
//    - 일치하는 id 가 없으면 내용이 같은 배열을 돌려줍니다
//
// 4. topOrders(orders, n)
//    amount 가 큰 순서로 앞의 n 건. 원본 배열의 순서는 바뀌면 안 됩니다 (sort 가 아니라 toSorted)
//
// 5. summarize(orders)
//    { count: 주문 건수, cancelled: 취소 건수, largest: 가장 큰 amount(주문이 없으면 0) }

import assert from "node:assert/strict";

type Order = {
  id: string;
  customer: string;
  amount: number;
  status: "pending" | "paid" | "shipped" | "cancelled";
};

type Summary = { count: number; cancelled: number; largest: number };

function totalRevenue(orders: readonly Order[]): number {
  return orders
    .filter((order) => order.status !== "cancelled")
    .reduce((sum, order) => sum + order.amount, 0); // 초깃값 0 덕분에 빈 배열도 안전합니다
}

function idsByCustomer(orders: readonly Order[], customer: string): string[] {
  return orders.filter((order) => order.customer === customer).map((order) => order.id);
}

function markShipped(orders: readonly Order[], id: string): Order[] {
  // 대상이면 status 만 바꾼 새 객체, 아니면 원래 객체를 그대로 둡니다.
  return orders.map((order) => (order.id === id ? { ...order, status: "shipped" } : order));
}

function topOrders(orders: readonly Order[], n: number): Order[] {
  // toSorted 는 원본을 바꾸지 않고 정렬된 새 배열을 돌려줍니다.
  return orders.toSorted((a, b) => b.amount - a.amount).slice(0, n);
}

function summarize(orders: readonly Order[]): Summary {
  const count = orders.length;
  const cancelled = orders.filter((order) => order.status === "cancelled").length;
  const largest = orders.reduce((max, order) => Math.max(max, order.amount), 0);
  return { count, cancelled, largest };
}

const sample: Order[] = [
  { id: "A-1001", customer: "김하늘", amount: 36000, status: "paid" },
  { id: "A-1002", customer: "이도윤", amount: 8500, status: "pending" },
  { id: "A-1003", customer: "김하늘", amount: 129000, status: "cancelled" },
  { id: "A-1004", customer: "박서연", amount: 54000, status: "paid" },
  { id: "A-1005", customer: "김하늘", amount: 12000, status: "shipped" },
];

console.log("매출:", totalRevenue(sample));
console.log("김하늘 주문:", idsByCustomer(sample, "김하늘"));
console.log("상위 2건:", topOrders(sample, 2).map((o) => o.id));
console.log("요약:", summarize(sample));

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const snapshot = structuredClone(sample); // 원본이 바뀌었는지 비교할 사본
const originals = [...sample]; // 원래 객체들의 참조

assert.equal(totalRevenue(sample), 110500, "취소(cancelled)를 뺀 합계는 36000 + 8500 + 54000 + 12000 = 110500 이어야 합니다");
assert.equal(totalRevenue([]), 0, "주문이 없으면 매출은 0 입니다 (reduce 의 초깃값을 확인하세요)");
assert.equal(totalRevenue([{ id: "X", customer: "c", amount: 500, status: "cancelled" }]), 0, "취소된 주문만 있으면 0 입니다");

assert.deepEqual(idsByCustomer(sample, "김하늘"), ["A-1001", "A-1003", "A-1005"], "김하늘의 주문 id 세 개를 원래 순서대로 돌려줘야 합니다");
assert.deepEqual(idsByCustomer(sample, "박서연"), ["A-1004"], "박서연의 주문은 A-1004 하나입니다");
assert.deepEqual(idsByCustomer(sample, "없는고객"), [], "주문이 없는 고객은 빈 배열입니다");

const shipped = markShipped(sample, "A-1002");
assert.notEqual(shipped, sample, "markShipped 는 원본이 아닌 새 배열을 돌려줘야 합니다");
assert.equal(shipped.length, 5, "주문 건수는 그대로여야 합니다");
assert.equal(shipped[1]?.status, "shipped", "A-1002 의 status 가 \"shipped\" 로 바뀌어야 합니다");
assert.equal(shipped[1]?.amount, 8500, "status 외의 프로퍼티는 그대로여야 합니다 ({ ...order, status: \"shipped\" })");
assert.equal(sample[1]?.status, "pending", "원본 객체를 직접 수정하면 안 됩니다. 새 객체를 만드세요");
assert.notEqual(shipped[1], originals[1], "바뀐 주문은 새 객체여야 합니다");
assert.equal(shipped[0], originals[0], "바뀌지 않은 주문은 원래 객체를 그대로 담아야 합니다");
assert.equal(shipped[4], originals[4], "바뀌지 않은 주문은 원래 객체를 그대로 담아야 합니다");
assert.deepEqual(markShipped(sample, "없는주문"), sample, "일치하는 id 가 없으면 내용이 같은 배열이어야 합니다");

assert.deepEqual(topOrders(sample, 2).map((o) => o.id), ["A-1003", "A-1004"], "금액이 큰 순서로 2건은 A-1003(129000), A-1004(54000) 입니다");
assert.deepEqual(topOrders(sample, 10).map((o) => o.amount), [129000, 54000, 36000, 12000, 8500], "n 이 건수보다 크면 전체를 내림차순으로 돌려줍니다. 숫자 정렬에는 비교 함수 (a, b) => b.amount - a.amount 가 필요합니다");
assert.deepEqual(topOrders(sample, 0), [], "n 이 0 이면 빈 배열입니다");
assert.deepEqual(sample.map((o) => o.id), ["A-1001", "A-1002", "A-1003", "A-1004", "A-1005"], "원본 배열의 순서가 바뀌었습니다. sort 대신 toSorted 를 쓰세요");

assert.deepEqual(summarize(sample), { count: 5, cancelled: 1, largest: 129000 }, "summarize(sample) 은 { count: 5, cancelled: 1, largest: 129000 } 이어야 합니다");
assert.deepEqual(summarize([]), { count: 0, cancelled: 0, largest: 0 }, "주문이 없으면 모두 0 이어야 합니다");
assert.deepEqual(summarize(sample.slice(0, 2)), { count: 2, cancelled: 0, largest: 36000 }, "앞의 두 건만 요약하면 { count: 2, cancelled: 0, largest: 36000 } 입니다");

assert.deepEqual(sample, snapshot, "함수들이 원본 배열이나 객체를 변경했습니다. 스프레드·map·filter·toSorted 로 새 값을 만드세요");
console.log("✅ 모든 테스트 통과!");
