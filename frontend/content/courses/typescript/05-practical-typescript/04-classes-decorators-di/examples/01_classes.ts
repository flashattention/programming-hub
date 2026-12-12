// 클래스 실무: 추상 클래스, private 필드, 인터페이스 구현, 조합
export {};

interface Notifier {
  notify(message: string): void;
}

class EmailNotifier implements Notifier {
  readonly #sent: string[] = [];

  notify(message: string): void {
    this.#sent.push(message);
    console.log("메일 발송:", message);
  }

  get sentCount(): number {
    return this.#sent.length;
  }
}

abstract class PaymentGateway {
  abstract charge(amountCents: number): Promise<{ receiptId: string }>;

  async pay(amountCents: number): Promise<{ receiptId: string }> {
    if (!Number.isInteger(amountCents) || amountCents <= 0) {
      throw new Error("결제 금액은 0보다 큰 정수(센트)여야 합니다");
    }
    const receipt = await this.charge(amountCents);
    console.log("결제 완료:", receipt.receiptId, amountCents);
    return receipt;
  }
}

class CardGateway extends PaymentGateway {
  #counter = 0;
  #failNext = false;

  simulateFailure(): void {
    this.#failNext = true;
  }

  async charge(amountCents: number): Promise<{ receiptId: string }> {
    if (this.#failNext) {
      this.#failNext = false;
      throw new Error("카드 승인 거절");
    }
    this.#counter += 1;
    return { receiptId: `CARD-${this.#counter}-${amountCents}` };
  }
}

class FakeGateway extends PaymentGateway {
  readonly charges: number[] = [];

  async charge(amountCents: number): Promise<{ receiptId: string }> {
    this.charges.push(amountCents);
    return { receiptId: `FAKE-${this.charges.length}` };
  }
}

class OrderService {
  readonly #gateway: PaymentGateway;
  readonly #notifier: Notifier;

  constructor(gateway: PaymentGateway, notifier: Notifier) {
    this.#gateway = gateway;
    this.#notifier = notifier;
  }

  async checkout(orderId: string, amountCents: number): Promise<string> {
    const receipt = await this.#gateway.pay(amountCents);
    this.#notifier.notify(`주문 ${orderId} 결제 완료 (${receipt.receiptId})`);
    return receipt.receiptId;
  }
}

const notifier = new EmailNotifier();
const fake = new FakeGateway();
const service = new OrderService(fake, notifier);

console.log("영수증:", await service.checkout("A-1001", 36000));
console.log("가짜 게이트웨이 호출:", fake.charges);
console.log("알림 수:", notifier.sentCount);

// 실제 구현으로 바꿔도 OrderService 는 그대로 동작합니다(의존성 역전).
const cardService = new OrderService(new CardGateway(), notifier);
console.log("카드 영수증:", await cardService.checkout("A-1002", 8500));

// 추상 클래스의 템플릿 메서드가 공통 검증을 담당합니다.
const invalidService = new OrderService(new FakeGateway(), notifier);
try {
  await invalidService.checkout("A-1003", 0);
} catch (error) {
  if (error instanceof Error) console.log("검증 오류:", error.message);
}

const instantiateAbstract = () => {
  // @ts-expect-error — 추상 클래스는 직접 인스턴스화할 수 없습니다
  new PaymentGateway();
};
void instantiateAbstract;
