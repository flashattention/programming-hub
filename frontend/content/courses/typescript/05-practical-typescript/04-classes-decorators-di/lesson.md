---
title: "클래스 실무"
summary: "접근 제한자·추상 클래스·인터페이스 구현으로 역할을 나누고, 표준 데코레이터의 동작과 한계를 이해하며, 토큰 기반 의존성 주입으로 테스트 가능한 서비스 계층을 구성합니다. 상속보다 조합을 선택하는 기준과 컨테이너 남용을 피하는 법을 다룹니다."
duration: 60
level: 중급
tags: [typescript, classes, decorators, dependency-injection, composition]
requiresKey: false
objectives:
  - "private·#·protected·readonly 의 차이와 런타임 보호 수준을 구분할 수 있다"
  - "추상 클래스와 인터페이스 구현으로 공통 계약과 구현을 분리하고, 상속보다 조합을 선택할 수 있다"
  - "표준 데코레이터의 종류와 context 객체를 설명하고, 레거시 experimentalDecorators 와의 차이를 구분할 수 있다"
  - "토큰 기반 의존성 주입 컨테이너를 구현하고 singleton·transient 수명을 관리할 수 있다"
  - "서비스 로케이터·과도한 상속·컨테이너 남용을 피하는 판단 기준을 세울 수 있다"
---

## 왜 필요한가요?

주문 서비스가 결제 게이트웨이, 저장소, 로거에 의존한다고 합시다. 처음에는 함수 안에서 직접 생성합니다.

```ts
class OrderService {
  async checkout(orderId: string, amount: number) {
    const gateway = new CardGateway();
    const repository = new PostgresOrderRepository();
    const logger = new ConsoleLogger();
    const receipt = await gateway.charge(amount);
    repository.save({ orderId, amount, receiptId: receipt.id });
    logger.info(`주문 ${orderId} 결제 완료`);
  }
}
```

이 코드는 테스트하기 어렵습니다. 실제 카드에 청구하지 않고는 결제 흐름을 검증할 수 없고, 데이터베이스 없이는 저장을 확인할 수 없습니다. 게이트웨이를 바꾸려면 `OrderService` 를 수정해야 합니다.

의존성을 **밖에서 주입**하면 문제가 풀립니다.

```ts
class OrderService {
  constructor(
    private readonly gateway: PaymentGateway,
    private readonly repository: OrderRepository,
    private readonly logger: Logger,
  ) {}
}
```

테스트에서는 가짜 구현을, 운영에서는 실제 구현을 넣습니다. `OrderService` 는 인터페이스에만 의존하므로 결제 수단이 바뀌어도 수정할 필요가 없습니다. 이것이 **의존성 주입(dependency injection)** 이고, 클래스는 그 계약을 표현하는 도구입니다.

이번 강의는 클래스 문법 자체보다 **역할을 나누고 의존성을 연결하는 설계**에 초점을 둡니다. 접근 제한자, 추상 클래스, 데코레이터, DI 컨테이너를 차례로 보고, 마지막에는 직접 컨테이너를 구현합니다.

## 핵심 개념 1: 접근 제한자와 필드

TypeScript 클래스에는 네 가지 접근 제어가 있습니다.

| 문법 | 접근 범위 | 런타임 보호 | 비고 |
|---|---|---|---|
| `public` | 모든 곳 | 없음 | 기본값 |
| `protected` | 클래스와 하위 클래스 | 없음 | 상속 설계에 사용 |
| `private` | 클래스 내부 | 없음 | 컴파일 시점만 |
| `#field` | 클래스 내부 | 있음 | 진짜 비공개 |
| `readonly` | 재할당 금지 | 없음 | 얕은 불변 |

`private` 는 TypeScript 의 컴파일 시점 표시일 뿐, 실행 중에는 그냥 프로퍼티입니다. `#field` 는 JavaScript 의 진짜 비공개 필드로, 외부에서 접근하면 런타임 오류가 납니다.

```ts
class Order {
  private note = "선물 포장";
  #internalId = "INT-1";

  getNote(): string {
    return this.note;
  }
}

const order = new Order();
console.log((order as unknown as { note: string }).note);   // private 우회 가능
// @ts-expect-error — #internalId 는 외부에서 접근할 수 없습니다
order.#internalId;
```

`readonly` 는 재할당만 막고 객체 내부 변경은 막지 않습니다.

```ts
class Cart {
  readonly items: string[] = [];
}
const cart = new Cart();
cart.items.push("키보드");   // 가능
// @ts-expect-error — 프로퍼티 자체는 재할당할 수 없습니다
cart.items = [];
```

### 생성자 매개변수 프로퍼티

```ts
class User {
  constructor(private name: string, readonly id: string) {}
}
```

이 문법은 생성자 매개변수를 필드로 자동 선언합니다. 편리하지만 `erasableSyntaxOnly` 환경에서는 금지됩니다. 타입만 지워서는 필드 선언과 대입을 만들 수 없기 때문입니다. [tsconfig](/courses/typescript/05-practical-typescript/01-tsconfig)에서 본 것처럼, Node 의 타입 지우기 실행이나 일부 번들러를 염두에 둔다면 명시적 필드를 쓰세요.

```ts
class User {
  private name: string;
  readonly id: string;
  constructor(name: string, id: string) {
    this.name = name;
    this.id = id;
  }
}
```

## 핵심 개념 2: 추상 클래스와 인터페이스

`interface` 는 **모양**만 정의하고 구현을 강제하지 않습니다. `abstract class` 는 일부 구현을 공유하면서 하위 클래스가 반드시 구현해야 할 메서드를 지정합니다.

```ts
interface PaymentGateway {
  charge(amountCents: number): Promise<{ receiptId: string }>;
}

abstract class BaseGateway {
  abstract charge(amountCents: number): Promise<{ receiptId: string }>;

  async pay(amountCents: number): Promise<{ receiptId: string }> {
    if (amountCents <= 0) throw new Error("금액은 양수여야 합니다");
    return this.charge(amountCents);
  }
}
```

`pay` 는 공통 검증을 담당하는 **템플릿 메서드**이고, `charge` 는 하위 클래스가 구현합니다. 이 구조는 검증을 한 곳에 모으고 구현을 교체할 수 있게 합니다.

```ts
class CardGateway extends BaseGateway {
  async charge(amountCents: number) {
    return { receiptId: `CARD-${amountCents}` };
  }
}

class FakeGateway extends BaseGateway {
  readonly charges: number[] = [];
  async charge(amountCents: number) {
    this.charges.push(amountCents);
    return { receiptId: `FAKE-${this.charges.length}` };
  }
}
```

| 선택 | 사용 시점 |
|---|---|
| `interface` | 계약만 필요하고 구현 공유가 없을 때 |
| `abstract class` | 공통 구현·검증·상태를 공유할 때 |
| `implements` | 클래스가 인터페이스를 만족하는지 검사 |
| `extends` | 구현과 상태를 상속 |

`implements` 는 여러 인터페이스를 동시에 만족할 수 있지만, `extends` 는 하나의 클래스만 가능합니다. 상속은 강한 결합을 만들므로, 공통 구현이 정말 필요할 때만 사용합니다.

### 상속보다 조합

`OrderService` 가 결제·저장·알림을 모두 상속으로 해결하려 하면 계층이 깊어집니다. 대신 작은 인터페이스를 주입합니다.

```ts
class OrderService {
  #gateway: PaymentGateway;
  #notifier: Notifier;

  constructor(gateway: PaymentGateway, notifier: Notifier) {
    this.#gateway = gateway;
    this.#notifier = notifier;
  }

  async checkout(orderId: string, amountCents: number): Promise<string> {
    const receipt = await this.#gateway.pay(amountCents);
    this.#notifier.notify(`주문 ${orderId} 결제 완료`);
    return receipt.receiptId;
  }
}
```

조합은 각 의존성을 독립적으로 교체·테스트할 수 있고, 기반 클래스 변경이 전체 계층에 퍼지는 문제를 피합니다.

```mermaid
classDiagram
    class PaymentGateway {
        <<interface>>
        +charge(amountCents) Promise
    }
    class BaseGateway {
        <<abstract>>
        +charge(amountCents)*
        +pay(amountCents)
    }
    class CardGateway
    class FakeGateway
    class OrderService
    BaseGateway ..|> PaymentGateway
    CardGateway --|> BaseGateway
    FakeGateway --|> BaseGateway
    OrderService --> PaymentGateway
```

## 핵심 개념 3: 데코레이터

데코레이터는 클래스와 멤버에 메타프로그래밍을 추가하는 문법입니다. TypeScript 5.0 은 TC39 표준(stage 3) 데코레이터를 지원합니다.

```ts
function logged<This, Args extends unknown[], Return>(
  target: (this: This, ...args: Args) => Return,
  context: ClassMethodDecoratorContext<This, (this: This, ...args: Args) => Return>,
) {
  return function (this: This, ...args: Args): Return {
    console.log(`호출: ${String(context.name)}`);
    return target.apply(this, args);
  };
}

class OrderService {
  @logged
  find(id: string): string {
    return `주문 ${id}`;
  }
}
```

표준 데코레이터가 붙을 수 있는 대상은 다음과 같습니다.

| 대상 | 데코레이터가 받는 것 |
|---|---|
| 클래스 | 생성자와 `ClassDecoratorContext` |
| 메서드 | 함수와 `ClassMethodDecoratorContext` |
| getter/setter | 접근자와 컨텍스트 |
| 필드 | `undefined` 와 `ClassFieldDecoratorContext` |
| auto-accessor | `{ get, set }` 과 컨텍스트 |

컨텍스트에는 `kind`, `name`, `static`, `private`, `access`, `addInitializer` 가 있습니다. `addInitializer` 로 인스턴스 초기화 시점에 로직을 추가할 수 있습니다.

### 표준 데코레이터의 제약

- **매개변수 데코레이터가 없습니다.** 생성자 매개변수에 데코레이터를 붙이는 문법은 표준에 없습니다.
- **`emitDecoratorMetadata` 가 없습니다.** 런타임에 타입 메타데이터를 자동으로 만들지 않습니다.
- **레거시와 다릅니다.** NestJS·Angular 는 `experimentalDecorators: true` 와 `emitDecoratorMetadata: true` 를 사용하는 레거시 데코레이터에 의존합니다. 표준 데코레이터와 동시에 켤 수 없으며, 프레임워크 설정을 따라야 합니다.
- **실행 환경 지원이 필요합니다.** Node 는 데코레이터를 기본 지원하지 않으므로, tsx·esbuild·SWC·Babel 등의 변환 설정이 필요합니다. 이 저장소의 실행 환경에서는 데코레이터 예제를 실행하지 않고 본문 개념으로만 다룹니다.

데코레이터는 로깅·권한·트랜잭션·캐시 같은 횡단 관심사를 깔끔하게 분리합니다. 하지만 마법이 많아지면 호출 흐름을 추적하기 어려워집니다. 특히 DI 프레임워크의 데코레이터는 컴파일 설정과 런타임 리플렉션에 의존하므로, 팀의 빌드 환경을 먼저 확인해야 합니다.

## 핵심 개념 4: 의존성 주입

의존성 주입은 세 가지 방식이 있습니다.

| 방식 | 예 | 특징 |
|---|---|---|
| 생성자 주입 | `new Service(dep)` | 가장 명시적, 테스트 쉬움 |
| 세터/프로퍼티 주입 | `service.dep = dep` | 선택적 의존성, 초기화 순서 주의 |
| 인터페이스 주입 | 프레임워크가 주입 | 유연하지만 마법 많음 |

생성자 주입을 기본으로 권장합니다. 의존성이 시그니처에 드러나고, 객체가 항상 완전한 상태로 만들어집니다.

규모가 커지면 의존성 그래프를 관리할 **컨테이너**가 필요합니다. 토큰으로 의존성을 등록하고, 팩토리에서 다른 의존성을 resolve 합니다.

```ts
type Token<T> = symbol & { readonly __type?: T };
type Factory<T> = (container: Container) => T;

class Container {
  #registrations = new Map<symbol, { factory: Factory<unknown>; singleton: boolean }>();
  #instances = new Map<symbol, unknown>();

  register<T>(token: Token<T>, factory: Factory<T>, options: { singleton?: boolean } = {}): this {
    this.#registrations.set(token, { factory, singleton: options.singleton ?? false });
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
```

토큰은 `Symbol` 로 만들어 다른 토큰과 충돌하지 않게 합니다. `Token<T>` 의 `__type` 은 런타임에 없고 타입 추론만을 위한 표식입니다.

```ts
const LoggerToken = Symbol("Logger") as Token<Logger>;
const OrderServiceToken = Symbol("OrderService") as Token<OrderService>;

const container = new Container()
  .register(LoggerToken, () => new ConsoleLogger(), { singleton: true })
  .register(OrderServiceToken, (c) => new OrderService(c.resolve(LoggerToken)));

const service = container.resolve(OrderServiceToken);
```

### 수명(lifetime)

| 수명 | 의미 | 예 |
|---|---|---|
| singleton | 컨테이너당 하나 | 로거, 설정, DB 풀 |
| transient | resolve 마다 새로 생성 | 요청 스코프 서비스, 상태 있는 객체 |
| scoped | 요청·트랜잭션당 하나 | 요청 컨텍스트, 트랜잭션 |

수명을 잘못 정하면 상태가 새거나 자원이 낭비됩니다. 로거를 transient 로 만들면 로그 버퍼가 분리되고, 요청 서비스를 singleton 으로 만들면 사용자 데이터가 섞입니다.

```mermaid
flowchart TD
    A["Composition Root"] --> B["Container"]
    B --> C["Logger (singleton)"]
    B --> D["Repository (singleton)"]
    B --> E["OrderService (transient)"]
    E --> C
    E --> D
    C --> F["Console / Memory"]
    D --> G["Postgres / InMemory"]
```

### 컴포지션 루트

의존성 연결은 애플리케이션 시작 지점 한 곳에서 합니다.

```ts
const container = new Container()
  .register(LoggerToken, () => new ConsoleLogger(), { singleton: true })
  .register(OrderRepositoryToken, () => new PostgresOrderRepository(), { singleton: true })
  .register(OrderServiceToken, (c) =>
    new OrderService(c.resolve(LoggerToken), c.resolve(OrderRepositoryToken)),
  );
```

이 지점을 **컴포지션 루트(composition root)** 라고 합니다. 컨테이너를 전역으로 두고 필요한 곳에서 `resolve` 하는 **서비스 로케이터** 패턴은 의존성이 숨겨지고 테스트가 어려워지므로 피합니다. 서비스는 생성자로 의존성을 받고, 컨테이너는 최상위에서만 사용하세요.

## 핵심 개념 5: 판단 기준

**클래스가 필요한가?** 상태와 정체성, 생명주기, 여러 메서드가 공유하는 불변식이 있으면 클래스가 적합합니다. 단순한 변환·계산은 함수가 낫습니다. 모든 것을 클래스로 만들면 불필요한 `this` 와 상속 계층이 생깁니다.

**상속 깊이.** 2단계를 넘어가면 조합을 고려하세요. 기반 클래스 변경이 하위 클래스 전체에 영향을 주고, 다중 상속이 필요한 순간 설계가 무너집니다.

**인터페이스는 경계에.** 저장소·게이트웨이·시계·ID 생성기처럼 교체 가능성이 있는 의존성에 인터페이스를 둡니다. 내부 구현 세부까지 모두 인터페이스로 만들면 코드가 장황해집니다.

**컨테이너는 작게.** DI 컨테이너는 의존성 그래프가 복잡할 때 가치가 있습니다. 서비스가 5개뿐이라면 컴포지션 루트에서 직접 `new` 하는 편이 읽기 쉽습니다. 프레임워크 컨테이너를 쓴다면 생명주기와 순환 의존성을 문서화하세요.

**순환 의존성.** A 가 B 를, B 가 A 를 필요로 하면 컨테이너가 무한 재귀에 빠질 수 있습니다. 인터페이스를 분리하거나, 이벤트로 느슨하게 연결하거나, 팩토리/지연 주입으로 끊습니다.

▶ 오른쪽 IDE의 `examples/01_classes.ts` 를 실행해 보세요. 추상 클래스의 템플릿 메서드, `#` 필드, 인터페이스 구현과 가짜 게이트웨이를 확인합니다. 이어서 `examples/02_di_container.ts` 에서 토큰·수명·테스트 교체를, `examples/03_composition.ts` 에서 작은 인터페이스 조합을 실행해 보세요.

## 실무에서는

**테스트 더블.** 저장소·결제·메일을 인터페이스로 두고, 테스트에서 메모리 구현을 주입합니다. 네트워크 없이 빠르고 결정적인 테스트가 됩니다.

**프레임워크 DI.** NestJS 는 생성자 매개변수 데코레이터와 메타데이터로 의존성을 해석합니다. Angular 도 자체 DI 를 가집니다. 이들은 레거시 데코레이터 설정이 필요하므로, 표준 데코레이터와 혼동하지 마세요.

**경계 어댑터.** 도메인은 인터페이스에 의존하고, 인프라 구현(Postgres·S3·Stripe)은 어댑터로 분리합니다. 테스트에서는 어댑터를 교체합니다.

**수명 관리.** DB 연결 풀·로거·설정은 singleton, 요청 컨텍스트는 scoped, 상태 있는 도메인 객체는 transient 로 둡니다. 컨테이너가 자원 해제(`close`)를 지원해야 하는지도 고려하세요.

**마이그레이션.** 기존 코드에 DI 를 한 번에 도입하지 않습니다. 경계 서비스부터 생성자 주입으로 바꾸고, 컴포지션 루트를 하나씩 만듭니다.

## 정리

- `private` 는 컴파일 시점, `#` 는 런타임까지 보호합니다. `readonly` 는 얕은 불변입니다.
- 생성자 매개변수 프로퍼티는 편리하지만 `erasableSyntaxOnly` 에서 금지됩니다.
- 인터페이스는 계약, 추상 클래스는 공통 구현과 템플릿 메서드를 담당합니다.
- 상속은 강한 결합을 만들므로, 작은 인터페이스 조합을 우선합니다.
- 표준 데코레이터는 클래스·메서드·필드·접근자에 붙고, 매개변수 데코레이터와 메타데이터는 없습니다.
- 레거시 `experimentalDecorators` 는 프레임워크 설정이며 표준과 다릅니다.
- 생성자 주입과 토큰 기반 컨테이너로 의존성을 연결하고, singleton·transient·scoped 수명을 관리합니다.
- 컴포지션 루트에서만 컨테이너를 사용하고, 서비스 로케이터는 피합니다.

실습 과제(`exercise.ts`)에서는 `Container` 의 `register`·`resolve` 와 `buildContainer` 를 완성합니다. 채점은 singleton 재사용, transient 생성, 의존성 연결, 미등록 토큰 오류를 확인합니다.

## 다음 강의 예고

클래스와 DI 로 애플리케이션 구조를 잡았다면, 다음 강의 [선언 파일](/courses/typescript/05-practical-typescript/05-declaration-files)에서는 타입이 없는 외부 모듈과 전역 객체를 다루는 법을 배웁니다. `.d.ts` 작성, 모듈 보강, 전역 선언, 서드파티 라이브러리 타입 적용까지 실무에서 자주 만나는 경계를 정리합니다.

## 더 읽을거리

- [TypeScript Handbook — Classes](https://www.typescriptlang.org/docs/handbook/2/classes.html)
- [TypeScript 5.0 — Decorators](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-0.html)
- [TC39 — Decorators proposal](https://github.com/tc39/proposal-decorators)
- [MDN — Private class features](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Classes/Private_class_fields)
