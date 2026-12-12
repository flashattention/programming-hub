---
title: "프로토타입과 클래스"
summary: "JavaScript 객체가 다른 객체에게서 기능을 물려받는 방식인 프로토타입 체인을 직접 들여다보고, class 문법이 그 위에서 무엇을 만들어 내는지 확인합니다. 진짜로 숨겨지는 #private 필드, static 멤버, extends 와 super 를 이용한 상속, 그리고 상속 대신 조합을 고르는 기준까지 다룹니다."
duration: 50
level: 초급
tags: [javascript, typescript, prototype, class, inheritance, private-fields]
requiresKey: false
objectives:
  - 프로퍼티를 읽을 때 프로토타입 체인을 따라 찾는 과정을 설명할 수 있다
  - class 로 필드·생성자·메서드·접근자를 가진 타입을 정의하고 인스턴스를 만들 수 있다
  - "#private 필드와 TypeScript 의 private 키워드의 차이를 설명하고 골라 쓸 수 있다"
  - static 멤버와 인스턴스 멤버를 구분해 사용할 수 있다
  - extends·super·override 로 상속을 구현하고, 조합이 더 나은 경우를 판단할 수 있다
---

## 왜 필요한가요?

빈 배열 `[]` 을 만들었을 뿐인데 `map`, `filter`, `push` 를 바로 쓸 수 있습니다. 문자열에는 `toUpperCase` 가 있고, 방금 만든 객체에도 `toString` 이 있습니다. 이 메서드들은 어디에 있는 것일까요? 객체마다 복사되어 들어 있다면 배열 백만 개는 `map` 함수 백만 개를 들고 있어야 합니다.

답은 **프로토타입(prototype)** 입니다. JavaScript 의 객체는 다른 객체 하나를 "나에게 없는 것은 저쪽에서 찾아라"는 뜻으로 가리키고 있고, 메서드는 그 공유 객체에 한 벌만 있습니다. 대부분의 언어가 "클래스가 설계도이고 객체는 그 복제품"이라는 모델을 쓰는 것과 달리, JavaScript 는 **객체가 객체에 위임하는** 모델입니다.

`class` 문법은 2015년에 추가되었고 지금은 표준적인 작성법이지만, 새 객체 모델을 들여온 것이 아니라 프로토타입 위에 얹은 문법입니다. 그래서 프로토타입을 모르면 설명되지 않는 동작이 남습니다. 앞 강의의 `this` 가 사라지는 문제가 클래스에서도 그대로 나타나는 이유, 메서드는 `JSON.stringify` 에 나오지 않는 이유, `instanceof` 가 실제로 무엇을 검사하는지가 모두 여기서 풀립니다. NestJS 같은 백엔드 프레임워크, 에러 타입 정의, 각종 SDK 가 클래스를 쓰므로 현업에서 피할 수 없는 주제이기도 합니다.

## 핵심 개념 1: 프로토타입 체인

모든 객체에는 `[[Prototype]]` 이라는 숨은 연결이 하나 있습니다. 값은 다른 객체이거나 `null` 입니다. 프로퍼티를 **읽을 때** 엔진은 다음 순서로 찾습니다.

1. 객체 자신이 그 프로퍼티를 가지고 있는가(자기 프로퍼티, own property)? 있으면 그 값.
2. 없으면 `[[Prototype]]` 이 가리키는 객체에서 찾는다.
3. 거기에도 없으면 그 객체의 `[[Prototype]]` 으로… `null` 에 닿을 때까지 반복한다.
4. 끝까지 없으면 `undefined`.

이 연결의 사슬을 **프로토타입 체인(prototype chain)** 이라고 합니다. `Object.create(proto)` 로 프로토타입을 지정해 객체를 만들고 `Object.getPrototypeOf(obj)` 로 확인할 수 있습니다.

```ts
const baseProduct = {
  currency: "KRW",
  label(this: { name: string; price: number }) {
    return `${this.name} ${this.price}원`;
  },
};

const keyboard = Object.create(baseProduct);   // [[Prototype]] 이 baseProduct 인 새 객체
keyboard.name = "키보드";
keyboard.price = 89000;

keyboard.label();        // "키보드 89000원" — label 은 baseProduct 에 있지만 this 는 keyboard
keyboard.currency;       // "KRW" — 체인을 따라가 찾음
Object.hasOwn(keyboard, "currency");   // false — 자기 프로퍼티가 아님
```

```mermaid
flowchart LR
    K["keyboard<br/>name: '키보드'<br/>price: 89000"] -- "[[Prototype]]" --> B["baseProduct<br/>currency: 'KRW'<br/>label()"]
    B -- "[[Prototype]]" --> O["Object.prototype<br/>toString()<br/>hasOwnProperty() …"]
    O -- "[[Prototype]]" --> N["null"]
```

두 가지를 정확히 해 둡니다.

**위임이지 복사가 아닙니다.** `keyboard` 는 `label` 을 갖고 있지 않습니다. 매번 `baseProduct` 까지 가서 찾습니다. 그래서 나중에 `baseProduct.label` 을 바꾸면 이미 만들어진 모든 객체의 동작이 함께 바뀝니다. 그리고 메서드가 어디에 있든 `keyboard.label()` 형태로 호출했으므로 `this` 는 `keyboard` 입니다. 앞 강의의 "점 앞의 객체" 규칙이 프로토타입 메서드를 동작하게 만드는 열쇠입니다.

**쓰기는 체인을 타지 않습니다.** `keyboard.currency = "USD"` 는 `baseProduct` 를 고치지 않고 `keyboard` 에 자기 프로퍼티를 새로 만듭니다. 이후로는 자기 프로퍼티가 먼저 발견되어 프로토타입의 값을 가립니다(섀도잉).

처음의 질문도 풀립니다. `[]` 의 `[[Prototype]]` 은 `Array.prototype` 이고 `map`·`filter` 는 거기에 한 벌만 있습니다. `Array.prototype` 의 `[[Prototype]]` 은 `Object.prototype` 이어서 배열에도 `toString` 이 있습니다.

▶ 오른쪽 IDE의 `examples/01_prototype_chain.ts` 를 실행해 보세요. 프로토타입 체인을 따라 프로퍼티를 찾는 과정, 섀도잉, 그리고 배열과 문자열의 메서드가 실제로 어디에 있는지를 확인합니다.

## 핵심 개념 2: class 문법

같은 모양의 객체를 여러 개 만들고 메서드를 공유시키는 일을 손으로 하려면 번거롭습니다. `class` 는 이것을 선언적으로 써 줍니다.

```ts
class Account {
  owner: string;            // 필드(field): 인스턴스마다 따로 갖는 데이터
  balance = 0;              // 초깃값이 있으면 타입은 추론됩니다

  constructor(owner: string) {   // 생성자: new 로 만들 때 한 번 실행
    this.owner = owner;
  }

  deposit(amount: number): void {   // 메서드
    this.balance += amount;
  }

  get summary(): string {           // 접근자(getter): 프로퍼티처럼 읽는 계산 값
    return `${this.owner}: ${this.balance}원`;
  }
}

const account = new Account("김하늘");
account.deposit(50000);
account.summary;            // "김하늘: 50000원" — 괄호 없이 읽습니다
```

`new Account("김하늘")` 은 네 단계를 거칩니다. ① 빈 객체를 만들고 ② 그 객체의 `[[Prototype]]` 을 `Account.prototype` 으로 연결하고 ③ `this` 를 그 객체로 두고 필드 초기화와 생성자 본문을 실행한 뒤 ④ 그 객체를 돌려줍니다. 앞 강의의 `this` 규칙 중 "`new` 호출"이 이것입니다.

만들어진 것을 들여다보면 클래스의 정체가 드러납니다.

| 클래스에 쓴 것 | 실제로 놓이는 곳 | 인스턴스마다 |
|---|---|---|
| 필드 `owner`, `balance` | 인스턴스 자신 (자기 프로퍼티) | 따로 |
| 메서드 `deposit`, 접근자 `summary` | `Account.prototype` | 공유 (한 벌) |
| `static` 멤버 | `Account` 함수 자체 | 인스턴스에는 없음 |

- `typeof Account` 는 `"function"` 입니다. 클래스는 `new` 로만 호출할 수 있는 함수입니다.
- `Object.getPrototypeOf(account) === Account.prototype` 은 `true` 입니다.
- `Object.keys(account)` 는 `["owner", "balance"]` 만 내놓습니다. 메서드는 프로토타입에 있기 때문입니다. `JSON.stringify(account)` 에 메서드가 나오지 않는 것, 반대로 JSON 을 파싱해 얻은 객체에 메서드가 없는 것도 같은 이유입니다.

TypeScript 는 여기에 타입을 더합니다. 클래스를 선언하면 같은 이름의 **타입**도 함께 생겨서 `function close(account: Account)` 처럼 쓸 수 있습니다. 엄격 모드에서는 필드를 선언만 하고 생성자에서 초기화하지 않으면 오류(TS2564)가 납니다. "선언했지만 `undefined` 인 필드"를 막는 검사입니다. 값이 바뀌지 않아야 하는 필드에는 `readonly` 를 붙입니다.

> [!WARNING]
> 클래스의 메서드도 떼어 내면 `this` 를 잃습니다. `const deposit = account.deposit; deposit(1000)` 은 앞 강의에서 본 것과 똑같이 실패합니다. 메서드는 프로토타입에 있는 평범한 함수이고, `this` 는 호출 방식으로 정해지기 때문입니다. 콜백으로 넘길 메서드는 `() => account.deposit(1000)` 으로 감싸거나, 필드에 화살표 함수를 대입하는 형태(`onClick = () => { ... }`)로 정의합니다. 후자는 인스턴스마다 함수가 하나씩 만들어지므로(프로토타입 공유가 아님) 꼭 필요한 처리기에만 씁니다.

▶ `examples/02_class_basics.ts` 를 실행해 보세요. 클래스로 만든 인스턴스의 자기 프로퍼티와 프로토타입을 직접 출력해, 필드와 메서드가 각각 어디에 놓이는지 확인합니다.

## 핵심 개념 3: 캡슐화 — #private 과 접근자

위의 `Account` 에는 심각한 문제가 있습니다. 누구나 `account.balance = -999999` 라고 쓸 수 있습니다. 입금·출금 메서드에 검증을 넣어도 우회할 수 있다면 의미가 없습니다. 객체의 내부 상태를 밖에서 직접 건드리지 못하게 하고 정해진 메서드로만 다루게 하는 것을 **캡슐화(encapsulation)** 라고 합니다.

방법이 두 가지 있고, 성격이 다릅니다.

```ts
class Account {
  #balance = 0;                    // JavaScript 의 비공개 필드: 이름이 # 으로 시작
  private memo = "";               // TypeScript 의 private 키워드

  deposit(amount: number): void {
    if (!Number.isInteger(amount) || amount <= 0) {
      throw new Error("입금액은 1 이상의 정수여야 합니다");
    }
    this.#balance += amount;
  }

  get balance(): number {          // 읽기 전용 창구: getter 만 있고 setter 는 없음
    return this.#balance;
  }
}
```

| | `#balance` | `private balance` |
|---|---|---|
| 누가 막는가 | JavaScript 엔진 (실행 중) | TypeScript 컴파일러 (검사 단계) |
| 실행 중에도 숨겨지는가 | 예. 클래스 밖에서는 문법적으로 접근 불가 | 아니오. 타입이 지워지면 평범한 프로퍼티 |
| `Object.keys`, `JSON.stringify` | 나오지 않음 | 나옴 |
| `(obj as any).balance` 로 우회 | 불가능 | 가능 |

첫 강의의 "타입은 실행 전에 지워진다"가 여기서도 적용됩니다. `private` 은 타입 검사 단계의 약속일 뿐이어서, 실행 중에는 보통의 프로퍼티와 똑같이 보이고 로그에 찍히고 JSON 에 포함됩니다. **실제로 숨겨야 하는 상태에는 `#` 을 씁니다.** `private`·`protected` 는 생성자 주입 같은 실무 패턴에서 여전히 널리 쓰이므로 [클래스 실무](/courses/typescript/05-practical-typescript/04-classes-decorators-di)에서 다시 다룹니다.

위 코드의 `throw new Error(...)` 는 **예외를 던지는** 문장입니다. 실행이 그 자리에서 중단되고, 호출한 쪽에서 `try { ... } catch (error) { ... }` 로 받지 않으면 프로그램이 오류로 끝납니다. 객체가 잘못된 상태가 되는 것을 막는 표준적인 방법이며, 에러를 다루는 방법은 [모듈과 에러](/courses/typescript/02-javascript-core/06-modules-errors)에서 자세히 배웁니다.

`get` 접근자는 캡슐화의 짝입니다. 내부 필드는 숨기고, 읽는 창구만 열어 둡니다. `set` 접근자를 함께 정의하면 대입할 때 검증을 끼워 넣을 수 있지만, 상태 변경은 `deposit` 처럼 의도가 드러나는 메서드로 하는 편이 읽기 좋습니다.

### static — 클래스 자체에 속한 멤버

`static` 을 붙인 멤버는 인스턴스가 아니라 클래스(생성자 함수) 자체에 놓입니다. `Account.create(...)` 처럼 클래스 이름으로 접근합니다. 주된 용도는 두 가지입니다.

```ts
class Account {
  static #count = 0;                       // 모든 인스턴스가 공유하는 값
  #balance = 0;
  constructor(readonly owner: string) { Account.#count += 1; }

  static get count(): number { return Account.#count; }

  // 팩토리 메서드: 생성 방법에 이름을 붙입니다
  static fromJSON(data: { owner: string; balance: number }): Account {
    const account = new Account(data.owner);
    account.#balance = data.balance;       // 같은 클래스 안이므로 다른 인스턴스의 # 필드에 접근할 수 있습니다
    return account;
  }
}
```

**팩토리 메서드(factory method)** 는 실무에서 특히 유용합니다. 생성자는 하나뿐이고 이름을 붙일 수 없지만, `Account.fromJSON(data)`, `Money.fromWon(1000)` 처럼 정적 메서드로 만들면 "무엇으로부터 만드는가"가 호출부에 드러납니다.

> [!NOTE]
> 위 예의 `constructor(readonly owner: string)` 은 생성자 매개변수에 수식어를 붙여 필드 선언과 대입을 한 번에 하는 TypeScript 전용 축약(매개변수 프로퍼티)입니다. 편리하지만 타입을 "지우기만" 해서는 동작하지 않는 문법이라, Node 의 타입 스트리핑이나 `erasableSyntaxOnly` 설정에서는 쓸 수 없습니다. 이 코스의 실행 예제는 필드를 따로 선언하고 생성자에서 대입하는 형태를 씁니다.

## 핵심 개념 4: 상속 — extends 와 super

`class B extends A` 는 프로토타입 체인을 한 단 더 잇습니다. `B.prototype` 의 `[[Prototype]]` 이 `A.prototype` 이 되므로, `B` 의 인스턴스에서 메서드를 찾을 때 `B.prototype` → `A.prototype` → `Object.prototype` 순으로 올라갑니다.

```ts
class Account {
  #balance = 0;
  readonly owner: string;
  constructor(owner: string) { this.owner = owner; }

  get balance(): number { return this.#balance; }
  deposit(amount: number): void { this.#balance += amount; }
  withdraw(amount: number): void {
    if (amount > this.#balance) throw new Error("잔액이 부족합니다");
    this.#balance -= amount;
  }
}

class SavingsAccount extends Account {
  readonly rate: number;

  constructor(owner: string, rate: number) {
    super(owner);              // 부모 생성자를 먼저 호출해야 this 를 쓸 수 있습니다
    this.rate = rate;
  }

  override withdraw(amount: number): void {    // 부모 메서드를 재정의
    if (amount > 1_000_000) throw new Error("1회 출금 한도를 넘었습니다");
    super.withdraw(amount);    // 부모의 구현을 호출
  }

  addInterest(): void {
    this.deposit(Math.floor(this.balance * this.rate));
  }
}
```

```mermaid
flowchart LR
    I["savings (인스턴스)<br/>owner, rate<br/>#balance"] -- "[[Prototype]]" --> S["SavingsAccount.prototype<br/>withdraw()<br/>addInterest()"]
    S -- "[[Prototype]]" --> A["Account.prototype<br/>balance (getter)<br/>deposit()<br/>withdraw()"]
    A -- "[[Prototype]]" --> O["Object.prototype"]
```

알아 둘 규칙들입니다.

- **`super(...)` 는 생성자에서 `this` 를 쓰기 전에 호출해야 합니다.** 객체를 실제로 만드는 것은 가장 위의 부모 생성자이기 때문입니다. 빠뜨리면 TypeScript 가 컴파일 오류로 알려 줍니다.
- **`super.method()`** 는 체인의 한 단 위에서 메서드를 찾아 현재의 `this` 로 호출합니다. 부모 동작을 완전히 바꾸는 것이 아니라 앞뒤에 무언가를 덧붙일 때 씁니다.
- **`override` 키워드**는 TypeScript 가 "부모에 정말 그 메서드가 있는지" 확인하게 합니다. 부모의 메서드 이름이 바뀌었는데 자식의 재정의가 그대로 남아 따로 노는 사고를 막습니다. `noImplicitOverride` 옵션을 켜면 재정의할 때 이 키워드가 필수가 됩니다.
- **`#` 필드는 자식에게도 보이지 않습니다.** `SavingsAccount` 안에서 `this.#balance` 라고 쓸 수 없고, 부모가 열어 둔 `balance` 접근자와 `deposit` 메서드를 써야 합니다. 불편해 보이지만, 부모가 지키는 규칙(잔액은 음수가 될 수 없다)을 자식이 깨뜨릴 수 없다는 보장입니다.
- **`instanceof` 는 체인을 검사합니다.** `savings instanceof Account` 는 `Account.prototype` 이 `savings` 의 프로토타입 체인에 있는지를 봅니다. 그래서 자식 인스턴스는 부모 타입에 대해서도 `true` 입니다. 반대로 JSON 에서 파싱한, 모양만 같은 객체는 `false` 입니다.

호출되는 메서드는 변수의 타입이 아니라 **실제 객체의 체인**으로 결정됩니다. `Account[]` 배열에 `SavingsAccount` 인스턴스가 섞여 있어도 각 객체에 대해 `withdraw` 를 호출하면 자기 클래스의 구현이 실행됩니다. 이것을 다형성(polymorphism)이라고 합니다.

### 상속보다 조합

상속은 "B 는 A 의 한 종류다(is-a)"가 **항상** 성립할 때만 맞는 도구입니다. 코드를 재사용하려고 상속을 쓰면 문제가 쌓입니다. 부모를 고치면 모든 자식이 영향을 받고, 자식은 필요 없는 부모 메서드까지 물려받으며, 단계가 깊어지면 어떤 메서드가 실행되는지 추적하기 어려워집니다.

대안은 **조합(composition)** 입니다. 필요한 기능을 가진 객체를 필드로 **갖고**, 그 객체에 일을 맡깁니다.

```ts
type FeePolicy = (amount: number) => number;      // 수수료 정책을 함수 타입으로

class Wallet {
  #balance = 0;
  #fee: FeePolicy;
  constructor(fee: FeePolicy) { this.#fee = fee; }
  deposit(amount: number): void { this.#balance += amount; }
  pay(amount: number): void { this.#balance -= amount + this.#fee(amount); }
  get balance(): number { return this.#balance; }
}

const vip = new Wallet(() => 0);                   // 수수료 없음
const basic = new Wallet((amount) => Math.ceil(amount * 0.01));
```

수수료 정책마다 `VipWallet`, `BasicWallet` 클래스를 만드는 대신 정책을 값으로 주입했습니다. 정책이 늘어도 클래스는 늘지 않고, 테스트에서는 가짜 정책을 넣기만 하면 됩니다. 앞 모듈에서 배운 고차 함수와 같은 발상입니다. 실무의 경험칙은 **"상속은 한 단계까지, 그 이상이 필요해 보이면 조합을 먼저 검토한다"** 입니다.

▶ `examples/03_inheritance.ts` 를 실행해 보세요. 상속된 클래스의 프로토타입 체인을 따라가 보고, `super` 호출과 다형성, `instanceof`, 그리고 같은 문제를 조합으로 푼 버전을 비교합니다.

## 실무에서는

**데이터만 담는 것은 클래스로 만들지 않습니다.** 서버 응답, 설정, 폼 값처럼 "모양"만 있는 데이터는 `type` 과 객체 리터럴이 낫습니다. 직렬화(JSON)해도 잃는 것이 없고 스프레드로 불변 업데이트하기 쉽습니다. 클래스는 **지켜야 할 규칙(불변식)이 있는 상태**를 감쌀 때 값을 합니다. "잔액은 음수가 될 수 없다", "연결은 한 번만 닫는다" 같은 규칙입니다.

**클래스 인스턴스는 JSON 왕복에서 살아남지 못합니다.** `JSON.parse(JSON.stringify(account))` 의 결과는 프로토타입이 `Object.prototype` 인 평범한 객체이고 `#` 필드는 아예 빠집니다. 네트워크나 저장소를 건너는 경계에서는 `toJSON()` 과 `static fromJSON()` 으로 변환을 명시합니다.

**TypeScript 의 클래스 타입은 구조로 비교됩니다.** 공개 멤버의 모양이 같으면 다른 클래스의 인스턴스나 객체 리터럴도 그 타입 자리에 들어갈 수 있습니다. 타입이 `Account` 라고 해서 `instanceof Account` 가 참이라는 보장은 없습니다. 다만 `#` 필드나 `private` 멤버가 있는 클래스는 예외적으로 "그 클래스에서 만든 것"만 받아들입니다. 자세한 것은 [객체 타입과 구조적 타이핑](/courses/typescript/03-type-system-basics/02-interfaces-structural)에서 다룹니다.

**내장 프로토타입을 고치지 않습니다.** `Array.prototype.last = ...` 처럼 내장 객체에 메서드를 추가하면 프로그램 전체와 모든 라이브러리가 영향을 받고, 나중에 표준에 같은 이름이 추가되면 충돌합니다. 필요한 기능은 일반 함수로 만듭니다.

**에러 타입은 클래스를 쓰는 대표적인 자리입니다.** `class PaymentError extends Error` 로 정의하면 `catch` 에서 `instanceof` 로 종류를 구분할 수 있습니다. 상속이 자연스럽게 맞는 드문 경우입니다.

## 정리

- 객체는 `[[Prototype]]` 으로 다른 객체에 연결되고, 프로퍼티를 읽을 때 이 체인을 따라 올라가며 찾습니다. 쓰기는 항상 자기 자신에게 합니다.
- `class` 는 프로토타입 위의 문법입니다. 필드는 인스턴스에, 메서드와 접근자는 `클래스.prototype` 에, `static` 멤버는 클래스 자체에 놓입니다.
- `#field` 는 실행 중에도 숨겨지는 진짜 비공개이고, `private` 은 타입 검사 단계의 약속입니다.
- `extends` 는 체인을 한 단 잇습니다. 생성자에서는 `super(...)` 를 먼저, 재정의에는 `override` 를, 부모 구현을 부를 때는 `super.method()` 를 씁니다.
- 규칙이 있는 상태에는 클래스를, 데이터에는 객체 리터럴을, 재사용에는 상속보다 조합을 먼저 고려합니다.

실습 과제(`exercise.ts`)에서는 재고를 관리하는 `StockItem` 클래스와 이를 상속한 `PerishableItem` 을 만듭니다. 수량을 `#` 필드로 숨기고, 정적 팩토리와 재정의 메서드를 구현합니다. 채점은 필드가 실제로 숨겨졌는지, 메서드가 프로토타입에 있는지도 확인합니다.

## 다음 강의 예고

다음 강의 [이터레이터와 컬렉션](/courses/typescript/02-javascript-core/03-iterators-collections)에서는 `for...of` 가 배열뿐 아니라 여러 자료 구조에서 동작하는 원리인 이터러블 프로토콜을 배웁니다. 직접 만든 클래스를 `for...of` 로 순회할 수 있게 만들고, 제너레이터와 `Map`·`Set`·`WeakMap` 을 다룹니다.
