// 실습: 테스트 가능한 주문 서비스와 스파이
//
// 아래 두 가지를 완성하세요.
//
// 1. createSpy(fn)
//    - fn 을 감싼 함수를 돌려주고, 호출될 때마다 인자 배열을 calls 에 기록합니다.
//    - 반환값은 fn 의 반환값과 같아야 합니다.
//
// 2. createOrderService(deps)
//    - placeOrder({ customerId, amount, email }) 를 가진 객체를 돌려줍니다.
//    - amount 가 0 이하이면 RangeError("amount 는 0보다 커야 합니다") 를 던지고,
//      저장·알림을 호출하지 않습니다.
//    - 주문 ID 는 deps.nextId(), createdAt 은 deps.clock.now().toISOString() 입니다.
//    - deps.repo.save(order) 를 먼저 호출하고, 성공하면
//      deps.notifier.send(email, `주문 ${id}이 접수되었습니다`) 를 호출합니다.
//    - 저장이 실패하면 예외를 그대로 전파하고 알림은 보내지 않습니다.

import assert from "node:assert/strict";

export type Order = {
  id: string;
  customerId: string;
  amount: number;
  createdAt: string;
};

export type Clock = { now(): Date };
export type OrderRepository = { save(order: Order): Promise<void> };
export type Notifier = { send(email: string, message: string): Promise<void> };

export type OrderServiceDeps = {
  repo: OrderRepository;
  notifier: Notifier;
  clock: Clock;
  nextId: () => string;
};

export type OrderService = {
  placeOrder(input: { customerId: string; amount: number; email: string }): Promise<Order>;
};

export function createSpy<Args extends unknown[], Result>(
  fn: (...args: Args) => Result,
): ((...args: Args) => Result) & { calls: Args[] } {
  const calls: Args[] = [];
  const wrapped = (...args: Args): Result => {
    calls.push(args);
    return fn(...args);
  };
  return Object.assign(wrapped, { calls });
}

export function createOrderService(deps: OrderServiceDeps): OrderService {
  return {
    async placeOrder({ customerId, amount, email }) {
      if (amount <= 0) throw new RangeError("amount 는 0보다 커야 합니다");

      const order: Order = {
        id: deps.nextId(),
        customerId,
        amount,
        createdAt: deps.clock.now().toISOString(),
      };

      await deps.repo.save(order);
      await deps.notifier.send(email, `주문 ${order.id}이 접수되었습니다`);
      return order;
    },
  };
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const add = createSpy((a: number, b: number) => a + b);
assert.equal(add(2, 3), 5, "스파이는 원래 함수의 반환값을 그대로 돌려줘야 합니다");
assert.equal(add(10, 20), 30, "여러 번 호출할 수 있어야 합니다");
assert.deepEqual(add.calls, [[2, 3], [10, 20]], "호출 인자를 순서대로 기록해야 합니다");

const saved: Order[] = [];
const save = createSpy(async (order: Order) => {
  saved.push(order);
});
const notifications: Array<{ email: string; message: string }> = [];
const send = createSpy(async (email: string, message: string) => {
  notifications.push({ email, message });
});

let tick = 0;
const clock: Clock = { now: () => new Date(Date.UTC(2026, 11, 1, 9, 0, tick++)) };
let sequence = 0;
const service = createOrderService({
  repo: { save },
  notifier: { send },
  clock,
  nextId: () => `A-${++sequence}`,
});

const first = await service.placeOrder({ customerId: "C-01", amount: 36000, email: "buyer@example.com" });
assert.equal(first.id, "A-1", "nextId() 결과를 ID 로 써야 합니다");
assert.equal(first.createdAt, "2026-12-01T09:00:00.000Z", "clock.now() 를 ISO 문자열로 써야 합니다");
assert.equal(save.calls.length, 1, "저장은 정확히 한 번 호출되어야 합니다");
assert.equal(saved[0]?.amount, 36000, "저장된 주문 금액이 맞아야 합니다");
assert.deepEqual(
  notifications[0],
  { email: "buyer@example.com", message: "주문 A-1이 접수되었습니다" },
  "알림 메시지 형식이 맞아야 합니다",
);

await assert.rejects(
  () => service.placeOrder({ customerId: "C-01", amount: 0, email: "buyer@example.com" }),
  /amount/,
  "0원 주문은 RangeError 로 거부해야 합니다",
);
assert.equal(save.calls.length, 1, "검증 실패 시 저장을 호출하면 안 됩니다");
assert.equal(send.calls.length, 1, "검증 실패 시 알림을 보내면 안 됩니다");

const failingService = createOrderService({
  repo: {
    save: async () => {
      throw new Error("disk full");
    },
  },
  notifier: { send },
  clock,
  nextId: () => "A-99",
});
await assert.rejects(
  () => failingService.placeOrder({ customerId: "C-02", amount: 1000, email: "x@example.com" }),
  /disk full/,
  "저장 실패는 그대로 전파되어야 합니다",
);
assert.equal(send.calls.length, 1, "저장 실패 후 알림을 보내면 안 됩니다");

const second = await service.placeOrder({ customerId: "C-02", amount: 12500, email: "second@example.com" });
assert.equal(second.id, "A-2", "두 번째 주문 ID 는 A-2 입니다");
assert.notEqual(second.createdAt, first.createdAt, "시계가 진행되면 createdAt 도 달라집니다");

console.log("✅ 모든 테스트 통과!");
