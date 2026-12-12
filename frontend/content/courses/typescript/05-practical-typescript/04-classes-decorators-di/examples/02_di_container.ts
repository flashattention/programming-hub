// 의존성 주입 컨테이너: 토큰과 수명 관리
export {};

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
class ConsoleLogger implements Logger {
  info(message: string): void {
    console.log("[info]", message);
  }
}

interface OrderRepository {
  find(id: string): { id: string; amount: number } | undefined;
}
class InMemoryOrderRepository implements OrderRepository {
  readonly #orders = new Map([
    ["A-1001", { id: "A-1001", amount: 36000 }],
    ["A-1002", { id: "A-1002", amount: 8500 }],
  ]);

  find(id: string) {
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

  find(id: string): { id: string; amount: number } | undefined {
    this.logger.info(`주문 조회: ${id}`);
    return this.repository.find(id);
  }
}

const LoggerToken = Symbol("Logger") as Token<Logger>;
const OrderRepositoryToken = Symbol("OrderRepository") as Token<OrderRepository>;
const OrderServiceToken = Symbol("OrderService") as Token<OrderService>;

const container = new Container();
container
  .register(LoggerToken, () => new ConsoleLogger(), { singleton: true })
  .register(OrderRepositoryToken, () => new InMemoryOrderRepository(), { singleton: true })
  .register(
    OrderServiceToken,
    (c) => new OrderService(c.resolve(LoggerToken), c.resolve(OrderRepositoryToken)),
  );

const service1 = container.resolve(OrderServiceToken);
const service2 = container.resolve(OrderServiceToken);
console.log("서비스 수명(transient):", service1 !== service2);
console.log("리포지토리 수명(singleton):", container.resolve(OrderRepositoryToken) === container.resolve(OrderRepositoryToken));
console.log("조회:", service1.find("A-1001"));
console.log("없는 주문:", service1.find("A-9999"));

// 등록되지 않은 토큰은 명확히 실패합니다.
const UnknownToken = Symbol("Unknown") as Token<number>;
try {
  container.resolve(UnknownToken);
} catch (error) {
  if (error instanceof Error) console.log("오류:", error.message);
}

// 테스트에서는 가짜 구현을 같은 토큰에 등록해 교체합니다.
class MemoryLogger implements Logger {
  readonly messages: string[] = [];
  info(message: string): void {
    this.messages.push(message);
  }
}

const testContainer = new Container();
testContainer
  .register(LoggerToken, () => {
    const logger = new MemoryLogger();
    (globalThis as unknown as { lastLogger?: MemoryLogger }).lastLogger = logger;
    return logger;
  }, { singleton: true })
  .register(OrderRepositoryToken, () => new InMemoryOrderRepository(), { singleton: true })
  .register(OrderServiceToken, (c) => new OrderService(c.resolve(LoggerToken), c.resolve(OrderRepositoryToken)));

const testService = testContainer.resolve(OrderServiceToken);
testService.find("A-1002");
console.log("테스트 로그:", (globalThis as unknown as { lastLogger?: MemoryLogger }).lastLogger?.messages);
