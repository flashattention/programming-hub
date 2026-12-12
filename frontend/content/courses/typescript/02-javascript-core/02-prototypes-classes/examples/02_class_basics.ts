// class 문법이 실제로 만들어 내는 것: 필드는 인스턴스에, 메서드는 prototype 에
export {};

class Account {
  static #count = 0; // 클래스 자체에 속한 비공개 값

  readonly owner: string; // 공개 필드(읽기 전용)
  #balance = 0; // 비공개 필드: 클래스 밖에서는 접근할 수 없습니다
  private memo = "내부 메모"; // TypeScript 의 private: 타입 검사에서만 막습니다

  constructor(owner: string) {
    this.owner = owner;
    Account.#count += 1;
  }

  static get count(): number {
    return Account.#count;
  }

  // 팩토리 메서드: 생성 방법에 이름을 붙입니다.
  static fromJSON(data: { owner: string; balance: number }): Account {
    const account = new Account(data.owner);
    account.#balance = data.balance; // 같은 클래스 안에서는 다른 인스턴스의 # 필드에 접근 가능
    return account;
  }

  get balance(): number {
    return this.#balance; // 읽는 창구만 열어 둡니다(setter 없음)
  }

  deposit(amount: number): void {
    if (!Number.isInteger(amount) || amount <= 0) {
      throw new Error("입금액은 1 이상의 정수여야 합니다");
    }
    this.#balance += amount;
  }

  toJSON(): { owner: string; balance: number } {
    return { owner: this.owner, balance: this.#balance }; // JSON.stringify 가 이 메서드를 사용합니다
  }

  describeMemo(): string {
    return this.memo;
  }
}

const account = new Account("김하늘");
account.deposit(50000);

console.log("--- 클래스의 정체 ---");
console.log("typeof Account:", typeof Account);
console.log("인스턴스의 프로토타입이 Account.prototype 인가?", Object.getPrototypeOf(account) === Account.prototype);
console.log("account instanceof Account:", account instanceof Account);

console.log("\n--- 무엇이 어디에 있는가 ---");
console.log("인스턴스의 자기 프로퍼티  :", Object.getOwnPropertyNames(account));
console.log("Account.prototype 의 멤버 :", Object.getOwnPropertyNames(Account.prototype));
console.log("Account(클래스)의 정적 멤버:", Object.getOwnPropertyNames(Account).filter((key) => !["length", "name", "prototype"].includes(key)));
const second = new Account("이도윤");
console.log("두 인스턴스가 deposit 을 공유하는가?", account.deposit === second.deposit);

console.log("\n--- #private 과 private 의 차이 ---");
console.log("balance (getter):", account.balance);
// account.balance = 0;      // 오류: getter 만 있는 프로퍼티에는 대입할 수 없습니다
// account.#balance;         // 오류: 클래스 밖에서는 문법적으로 접근 불가
// account.memo;             // 오류 TS2341: private 멤버 — 하지만 실행 중에는…
const peek = account as unknown as Record<string, unknown>; // 타입 검사를 우회
console.log("private memo 를 우회해 읽기:", peek["memo"], "← 실행 중에는 평범한 프로퍼티");
console.log("#balance 를 우회해 읽기    :", peek["#balance"], peek["balance"], "← 필드는 없고 getter 만 보임");

console.log("\n--- 검증과 예외 ---");
try {
  account.deposit(-1000);
} catch (error) {
  console.log("잘못된 입금 →", (error as Error).message);
}
console.log("잔액은 그대로:", account.balance);

console.log("\n--- JSON 왕복 ---");
const json = JSON.stringify(account);
console.log("직렬화:", json);
const plain = JSON.parse(json) as { owner: string; balance: number };
console.log("파싱 결과는 Account 인가?", plain instanceof Account, "(메서드가 없는 평범한 객체)");
const restored = Account.fromJSON(plain);
restored.deposit(1000);
console.log("fromJSON 으로 복원:", restored instanceof Account, restored.balance);

console.log("\n--- static ---");
console.log("지금까지 만든 계좌 수:", Account.count);

console.log("\n--- 메서드를 떼어 내면 this 를 잃습니다 ---");
const detached = account.deposit as (amount: number) => void;
try {
  detached(1000);
} catch (error) {
  console.log("떼어 낸 deposit 실패 →", (error as Error).constructor.name);
}
const wrapped = (amount: number) => account.deposit(amount);
wrapped(1000);
console.log("화살표 함수로 감싼 경우 잔액:", account.balance);
