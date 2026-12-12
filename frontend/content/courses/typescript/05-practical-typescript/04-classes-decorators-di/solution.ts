// 실습: 의존성 주입 컨테이너
//
// 아래 두 가지를 완성하세요.
//
// 1. Container
//    - register(token, factory, { singleton }) : 등록하고 this 를 돌려줍니다.
//      singleton 기본값은 false.
//    - resolve(token) : 등록된 팩토리를 실행해 인스턴스를 만듭니다.
//      singleton 이면 처음 만든 인스턴스를 재사용합니다.
//      등록되지 않은 토큰이면 Error 를 던집니다.
//    - 팩토리는 container 를 받으므로 다른 의존성을 resolve 할 수 있습니다.
//
// 2. buildContainer()
//    - LoggerToken → MemoryLogger (singleton)
//    - OrderRepositoryToken → InMemoryOrderRepository (singleton)
//    - OrderServiceToken → new OrderService(logger, repository) (transient)
//    - 등록을 마친 컨테이너를 돌려줍니다.

import assert from "node:assert/strict";

type Token<T> = symbol & { readonly __type?: T };
type Factory<T> = (container: Container) => T;

type Registration = {
  factory: Factory<unknown>;
  singleton: boolean;
};

class Container {
  readonly #registrations = new Map<symbol, Registration>();
  readonly #instances = new Map<symbol, unknown>();

  register<T>(token: Token<T>, factory: Factory<T>, options: { singleton?: boolean } = {}): this {
    this.#registrations.set(token, {
      factory: factory as Factory<unknown>,
      singleton: options.singleton ?? false,
    });
    return this;
  }

  resolve<T>(token: Token<T>): T {
    const registration = this.#registrations.get(token);
    if (!registration) throw new Error("등록되지 않은 토큰입니다");

    if (registration.singleton && this.#instances.has(token)) {
      return this.#instances.get(token) as T;
    }

    const instance = registration.factory(this);
    if (registration.singleton) this.#instances.set(token, instance);
    return instance as T;
  }
}

interface Logger {
  info(message: string): void;
}

class MemoryLogger implements Logger {
  readonly messages: string[] = [];
  info(message: string): void {
    this.messages.push(message);
  }
}

interface Order {
  id: string;
  amount: number;
}

interface OrderRepository {
  find(id: string): Order | undefined;
}

class InMemoryOrderRepository implements OrderRepository {
  readonly #orders = new Map<string, Order>([
    ["A-1001", { id: "A-1001", amount: 36000 }],
    ["A-1002", { id: "A-1002", amount: 8500 }],
  ]);

  find(id: string): Order | undefined {
    return this.#orders.get(id);
  }
}

class OrderService {
  readonly logger: Logger;
  readonly repository: OrderRepository;

  constructor(logger: Logger, repository: OrderRepository) {
    this.logger = logger;
    this.repository = repository;
  }

  find(id: string): Order | undefined {
    this.logger.info(`주문 조회: ${id}`);
    return this.repository.find(id);
  }
}

const LoggerToken = Symbol("Logger") as Token<Logger>;
const OrderRepositoryToken = Symbol("OrderRepository") as Token<OrderRepository>;
const OrderServiceToken = Symbol("OrderService") as Token<OrderService>;

function buildContainer(): Container {
  return new Container()
    .register(LoggerToken, () => new MemoryLogger(), { singleton: true })
    .register(OrderRepositoryToken, () => new InMemoryOrderRepository(), { singleton: true })
    .register(
      OrderServiceToken,
      (container) => new OrderService(container.resolve(LoggerToken), container.resolve(OrderRepositoryToken)),
    );
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const container = buildContainer();

const repo1 = container.resolve(OrderRepositoryToken);
const repo2 = container.resolve(OrderRepositoryToken);
assert.equal(repo1, repo2, "OrderRepository 는 singleton 이어야 합니다");

const service1 = container.resolve(OrderServiceToken);
const service2 = container.resolve(OrderServiceToken);
assert.notEqual(service1, service2, "OrderService 는 transient 여야 합니다");

const order = service1.find("A-1001");
assert.equal(order?.amount, 36000, "서비스가 리포지토리에서 주문을 찾아야 합니다");
assert.equal(service1.find("A-9999"), undefined, "없는 주문은 undefined 입니다");

const logger = container.resolve(LoggerToken);
assert.ok(logger instanceof MemoryLogger, "LoggerToken 은 MemoryLogger 여야 합니다");
assert.ok(logger.messages.length >= 2, "서비스 호출이 로거에 기록되어야 합니다");
assert.ok(logger.messages[0]?.includes("A-1001"), "로그에 주문 ID 가 포함되어야 합니다");

const logger2 = container.resolve(LoggerToken);
assert.equal(logger, logger2, "Logger 도 singleton 이어야 합니다");

const empty = new Container();
assert.throws(() => empty.resolve(LoggerToken), /등록되지 않은 토큰/, "등록되지 않은 토큰은 Error 여야 합니다");

const custom = new Container();
custom.register(LoggerToken, () => new MemoryLogger());
const custom1 = custom.resolve(LoggerToken);
const custom2 = custom.resolve(LoggerToken);
assert.notEqual(custom1, custom2, "singleton 을 지정하지 않으면 매번 새 인스턴스를 만듭니다");

console.log("✅ 모든 테스트 통과!");
