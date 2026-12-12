// 목·스파이·가짜 객체로 외부 의존성 분리하기
import assert from "node:assert/strict";
import { mock, test } from "node:test";

type Order = { id: string; customerId: string; amount: number; createdAt: string };

// 1. 의존성을 인터페이스로 좁힙니다. 서비스는 DB·메일 구현을 모릅니다.
type Clock = { now(): Date };
type OrderRepo = { save(order: Order): Promise<void>; find(id: string): Promise<Order | undefined> };
type Notifier = { send(email: string, message: string): Promise<void> };

// 2. 스파이는 호출 인자를 기록하는 함수입니다. 직접 만들어 원리를 이해합니다.
function createSpy<Args extends unknown[], Result>(fn: (...args: Args) => Result) {
  const calls: Args[] = [];
  const wrapped = (...args: Args): Result => {
    calls.push(args);
    return fn(...args);
  };
  return Object.assign(wrapped, { calls });
}

// 3. 가짜 시계는 시간을 고정해 결정적인 테스트를 만듭니다.
function createFakeClock(iso: string): Clock & { advance(ms: number): void } {
  let current = new Date(iso);
  return {
    now: () => new Date(current),
    advance(ms) {
      current = new Date(current.getTime() + ms);
    },
  };
}

function createOrderService(deps: { repo: OrderRepo; notifier: Notifier; clock: Clock; nextId: () => string }) {
  return {
    async place(customerId: string, amount: number, email: string): Promise<Order> {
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

test("스파이는 호출 횟수와 인자를 기록한다", () => {
  const add = createSpy((a: number, b: number) => a + b);
  assert.equal(add(1, 2), 3);
  assert.equal(add(10, 5), 15);
  assert.equal(add.calls.length, 2);
  assert.deepEqual(add.calls[1], [10, 5]);
});

test("서비스는 저장·알림을 한 번씩 호출하고 시계 시간을 쓴다", async () => {
  const saved: Order[] = [];
  const save = createSpy(async (order: Order) => {
    saved.push(order);
  });
  const send = createSpy(async (_email: string, _message: string) => {});
  const clock = createFakeClock("2026-12-01T09:00:00.000Z");
  let seq = 0;

  const service = createOrderService({
    repo: { save, find: async () => undefined },
    notifier: { send },
    clock,
    nextId: () => `A-${++seq}`,
  });

  const order = await service.place("C-01", 36000, "buyer@example.com");

  assert.equal(order.id, "A-1");
  assert.equal(order.createdAt, "2026-12-01T09:00:00.000Z");
  assert.equal(save.calls.length, 1);
  assert.deepEqual(send.calls[0], ["buyer@example.com", "주문 A-1이 접수되었습니다"]);
  assert.equal(saved[0]?.amount, 36000);
});

test("저장이 실패하면 알림을 보내지 않는다", async () => {
  const send = createSpy(async (_email: string, _message: string) => {});
  const service = createOrderService({
    repo: {
      save: async () => {
        throw new Error("disk full");
      },
      find: async () => undefined,
    },
    notifier: { send },
    clock: createFakeClock("2026-12-01T09:00:00.000Z"),
    nextId: () => "A-1",
  });

  await assert.rejects(() => service.place("C-01", 1000, "buyer@example.com"), /disk full/);
  assert.equal(send.calls.length, 0);
});

// 4. node:test 의 mock.fn 은 같은 역할을 내장 제공합니다.
test("mock.fn 으로 호출 기록하기", () => {
  const format = mock.fn((amount: number) => `${amount.toLocaleString("ko-KR")}원`);
  assert.equal(format(36000), "36,000원");
  assert.equal(format.mock.callCount(), 1);
  assert.deepEqual(format.mock.calls[0]?.arguments, [36000]);
});
