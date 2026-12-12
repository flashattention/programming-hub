// 상속보다 조합: 작은 인터페이스와 합성으로 기능 만들기
export {};

interface Clock {
  now(): Date;
}

interface IdGenerator {
  next(): string;
}

interface OrderRepository {
  save(order: { id: string; createdAt: string; amount: number }): void;
}

class SystemClock implements Clock {
  now(): Date {
    return new Date("2026-12-13T09:00:00Z");
  }
}

class SequenceIdGenerator implements IdGenerator {
  #value = 0;
  next(): string {
    this.#value += 1;
    return `A-${1000 + this.#value}`;
  }
}

class MemoryOrderRepository implements OrderRepository {
  readonly orders: Array<{ id: string; createdAt: string; amount: number }> = [];
  save(order: { id: string; createdAt: string; amount: number }): void {
    this.orders.push(order);
  }
}

// 작은 인터페이스들을 조합해 서비스를 만듭니다. 상속 계층이 필요 없습니다.
class CreateOrder {
  constructor(
    private readonly clock: Clock,
    private readonly ids: IdGenerator,
    private readonly repository: OrderRepository,
  ) {}

  execute(amount: number): { id: string; createdAt: string; amount: number } {
    if (amount <= 0) throw new Error("금액은 양수여야 합니다");
    const order = {
      id: this.ids.next(),
      createdAt: this.clock.now().toISOString(),
      amount,
    };
    this.repository.save(order);
    return order;
  }
}

// 테스트용 고정 구현
const fixedClock: Clock = { now: () => new Date("2026-01-01T00:00:00Z") };
let counter = 0;
const fixedIds: IdGenerator = { next: () => `TEST-${++counter}` };
const repository = new MemoryOrderRepository();
const createOrder = new CreateOrder(fixedClock, fixedIds, repository);

console.log("주문 1:", createOrder.execute(36000));
console.log("주문 2:", createOrder.execute(8500));
console.log("저장된 주문 수:", repository.orders.length);

// 실제 구현으로 교체해도 CreateOrder 는 바뀌지 않습니다.
const realCreateOrder = new CreateOrder(new SystemClock(), new SequenceIdGenerator(), repository);
console.log("실제 구현:", realCreateOrder.execute(129000));

// 상속으로 기능을 재사용하면 기반 클래스 변경이 모든 하위 클래스에 영향을 줍니다.
// 조합은 필요한 인터페이스만 주입하므로 결합도가 낮습니다.

// @ts-expect-error — Clock 인터페이스에 now 가 없습니다
const brokenClock: Clock = { now: () => "2026-01-01" };
void brokenClock;
