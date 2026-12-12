// 구조적 타이핑: 이름이 아니라 모양으로 비교합니다
export {};

interface Labeled {
  sku: string;
  name: string;
}

interface Product {
  sku: string;
  name: string;
  price: number;
}

function printLabel(item: Labeled): string {
  return `[${item.sku}] ${item.name}`;
}

// --- 1) 관계를 선언하지 않아도, 필요한 프로퍼티가 있으면 들어갑니다 ---
const keyboard = { sku: "KB-0087", name: "무선 키보드", price: 59000, stock: 12 };
const product: Product = keyboard; // stock 이 더 있지만 변수로 넘기므로 OK
console.log("1)", printLabel(keyboard), "|", printLabel(product));

// --- 2) 프로퍼티가 모자라면 안 됩니다 ---
const draft: Labeled = { sku: "MS-0031", name: "마우스" };
function missingDemo(): void {
  // @ts-expect-error  Labeled 에는 price 가 없어서 Product 자리에 못 들어갑니다
  const p: Product = draft;
  void p;
}
void missingDemo;

// --- 3) 클래스 인스턴스도 모양으로 비교됩니다 ---
class Warehouse {
  constructor(
    readonly sku: string,
    readonly name: string,
    readonly location: string,
  ) {}
}
console.log("2) 클래스도 Labeled:", printLabel(new Warehouse("HD-0001", "외장 SSD", "B-3")));

// --- 4) 테스트용 가짜 객체: 필요한 메서드만 가진 객체를 넘깁니다 ---
interface PaymentGateway {
  charge(orderId: string, amount: number): string;
}

function checkout(gateway: PaymentGateway, orderId: string, amount: number): string {
  if (amount <= 0) return "금액 오류";
  return gateway.charge(orderId, amount);
}

const calls: string[] = [];
const fakeGateway = {
  // PaymentGateway 를 implements 하지 않았지만 charge 의 모양이 맞습니다
  charge(orderId: string, amount: number) {
    calls.push(`${orderId}:${amount}`);
    return `승인-${orderId}`;
  },
};
console.log("3)", checkout(fakeGateway, "A-1001", 36000), checkout(fakeGateway, "A-1002", 0), "호출 기록:", calls);

// --- 5) 구조적 타이핑의 대가: 같은 모양의 다른 개념을 구분하지 못합니다 ---
type UserId = string;
type OrderId = string;
function cancelOrder(orderId: OrderId): string {
  return `${orderId} 취소`;
}
const userId: UserId = "U-42";
console.log("4) 사용자 ID 를 넣어도 통과합니다:", cancelOrder(userId), "← 브랜드 타입으로 막을 수 있습니다(05 모듈)");
