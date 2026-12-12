// 상속(extends, super, override)과 조합
export {};

class Account {
  #balance = 0;
  readonly owner: string;

  constructor(owner: string) {
    this.owner = owner;
  }

  get balance(): number {
    return this.#balance;
  }

  deposit(amount: number): void {
    this.#balance += amount;
  }

  withdraw(amount: number): void {
    if (amount > this.#balance) {
      throw new Error("잔액이 부족합니다");
    }
    this.#balance -= amount;
  }

  describe(): string {
    return `${this.kind()} ${this.owner}: ${this.balance.toLocaleString("ko-KR")}원`;
  }

  kind(): string {
    return "[입출금]";
  }
}

class SavingsAccount extends Account {
  readonly rate: number;

  constructor(owner: string, rate: number) {
    super(owner); // 부모 생성자를 먼저 호출해야 this 를 쓸 수 있습니다
    this.rate = rate;
  }

  // 부모 메서드 재정의: 한도를 검사한 뒤 부모 구현에 맡깁니다.
  override withdraw(amount: number): void {
    if (amount > 1_000_000) {
      throw new Error("1회 출금 한도(100만 원)를 넘었습니다");
    }
    super.withdraw(amount);
  }

  override kind(): string {
    return "[적금]";
  }

  addInterest(): void {
    // #balance 는 자식에게도 보이지 않습니다. 부모가 연 창구(balance, deposit)를 씁니다.
    this.deposit(Math.floor(this.balance * this.rate));
  }
}

const savings = new SavingsAccount("김하늘", 0.03);
savings.deposit(2_000_000);
savings.addInterest();

console.log("--- 프로토타입 체인 ---");
let proto: object | null = Object.getPrototypeOf(savings);
const chain: string[] = ["savings"];
while (proto !== null) {
  chain.push(`${(proto as { constructor: { name: string } }).constructor.name}.prototype`);
  proto = Object.getPrototypeOf(proto);
}
console.log(chain.join(" → "), "→ null");
console.log("addInterest 는 어디에?", Object.hasOwn(SavingsAccount.prototype, "addInterest") ? "SavingsAccount.prototype" : "?");
console.log("deposit 은 어디에?   ", Object.hasOwn(Account.prototype, "deposit") ? "Account.prototype" : "?");

console.log("\n--- instanceof 는 체인을 검사합니다 ---");
console.log("savings instanceof SavingsAccount:", savings instanceof SavingsAccount);
console.log("savings instanceof Account       :", savings instanceof Account);
const lookalike = { owner: "가짜", balance: 0 };
console.log("모양만 같은 객체 instanceof Account:", (lookalike as object) instanceof Account);

console.log("\n--- super 와 재정의 ---");
console.log("이자 반영 후:", savings.describe()); // describe 는 부모에 있지만 this.kind() 는 자식 것이 불립니다
try {
  savings.withdraw(1_500_000);
} catch (error) {
  console.log("150만 원 출금 →", (error as Error).message);
}
savings.withdraw(500_000); // 한도 통과 → super.withdraw 가 잔액을 검사하고 차감
console.log("50만 원 출금 후:", savings.balance.toLocaleString("ko-KR"));

console.log("\n--- 다형성: 변수 타입이 아니라 실제 객체가 메서드를 결정 ---");
const checking = new Account("이도윤");
checking.deposit(300_000);
const accounts: Account[] = [checking, savings]; // 타입은 모두 Account
for (const account of accounts) {
  console.log(account.describe());
}

// --- 조합: 달라지는 부분(수수료 정책)을 상속이 아니라 값으로 주입 ---
type FeePolicy = (amount: number) => number;

class Wallet {
  #balance = 0;
  #fee: FeePolicy;

  constructor(fee: FeePolicy) {
    this.#fee = fee;
  }

  deposit(amount: number): void {
    this.#balance += amount;
  }

  pay(amount: number): number {
    const fee = this.#fee(amount);
    this.#balance -= amount + fee;
    return fee;
  }

  get balance(): number {
    return this.#balance;
  }
}

console.log("\n--- 조합 ---");
const policies: [string, FeePolicy][] = [
  ["VIP(수수료 없음)", () => 0],
  ["일반(1%)", (amount) => Math.ceil(amount * 0.01)],
  ["소액 면제", (amount) => (amount < 10000 ? 0 : 500)],
];
for (const [label, policy] of policies) {
  const wallet = new Wallet(policy); // 클래스는 하나, 정책만 바뀝니다
  wallet.deposit(100_000);
  const fee = wallet.pay(30_000);
  console.log(`${label.padEnd(12)} 수수료 ${fee}원 → 잔액 ${wallet.balance.toLocaleString("ko-KR")}원`);
}
