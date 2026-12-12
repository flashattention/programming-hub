// node:test 로 단위 테스트 작성하기
import assert from "node:assert/strict";
import { beforeEach, describe, it, test } from "node:test";

// 1. 테스트 대상은 순수 함수로 분리합니다. IO 가 없어 빠르고 결정적입니다.
type Order = { id: string; amount: number; status: "paid" | "cancelled" };

function netRevenue(orders: Order[]): number {
  return orders.reduce((sum, order) => (order.status === "paid" ? sum + order.amount : sum), 0);
}

function applyDiscount(amount: number, rate: number): number {
  if (rate < 0 || rate > 1) throw new RangeError("할인율은 0과 1 사이여야 합니다");
  return Math.round(amount * (1 - rate));
}

describe("netRevenue", () => {
  it("결제된 주문만 합산한다", () => {
    const orders: Order[] = [
      { id: "A-1", amount: 1000, status: "paid" },
      { id: "A-2", amount: 500, status: "cancelled" },
      { id: "A-3", amount: 2500, status: "paid" },
    ];
    assert.equal(netRevenue(orders), 3500);
  });

  it("빈 배열은 0 이다", () => {
    assert.equal(netRevenue([]), 0);
  });
});

// 2. 경계값은 테이블로 만들어 빠짐없이 확인합니다.
const discountCases: Array<{ amount: number; rate: number; expected: number }> = [
  { amount: 10000, rate: 0, expected: 10000 },
  { amount: 10000, rate: 0.1, expected: 9000 },
  { amount: 9999, rate: 0.15, expected: 8499 },
  { amount: 10000, rate: 1, expected: 0 },
];

for (const { amount, rate, expected } of discountCases) {
  test(`applyDiscount(${amount}, ${rate}) = ${expected}`, () => {
    assert.equal(applyDiscount(amount, rate), expected);
  });
}

test("잘못된 할인율은 RangeError", () => {
  assert.throws(() => applyDiscount(1000, 1.5), RangeError);
  assert.throws(() => applyDiscount(1000, -0.1), /할인율/);
});

// 3. beforeEach 로 상태를 초기화합니다. 테스트 간 순서 의존성을 없앱니다.
describe("장바구니", () => {
  let items: string[];

  beforeEach(() => {
    items = [];
  });

  it("상품을 추가한다", () => {
    items.push("KB-01");
    assert.deepEqual(items, ["KB-01"]);
  });

  it("각 테스트는 독립적이다", () => {
    assert.deepEqual(items, []);
  });
});

// 4. 비동기 코드는 async 테스트로 검증합니다. 끝나지 않는 Promise 는 타임아웃으로 실패합니다.
async function fetchOrder(id: string): Promise<Order> {
  await new Promise((resolve) => setTimeout(resolve, 1));
  if (id !== "A-1") throw new Error("not found");
  return { id, amount: 1000, status: "paid" };
}

test("비동기 조회", async () => {
  const order = await fetchOrder("A-1");
  assert.equal(order.status, "paid");
  await assert.rejects(() => fetchOrder("Z-9"), /not found/);
});

// node:test 는 실행 결과를 TAP 형식으로 출력하고, 실패가 있으면 종료 코드를 0 이 아니게 합니다.
console.log("테스트 파일 실행 완료");
