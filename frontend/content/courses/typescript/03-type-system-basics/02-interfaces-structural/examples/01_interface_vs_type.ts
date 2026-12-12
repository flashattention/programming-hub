// interface 와 type, 선택(?)·readonly 프로퍼티
export {};

// --- 1) 같은 모양을 두 문법으로 ---
type Customer = {
  readonly id: string; // 만들어진 뒤 바뀌면 안 됨
  name: string;
  phone?: string; // 없을 수 있음 → 읽으면 string | undefined
};

interface Product {
  readonly sku: string;
  name: string;
  price: number;
  description?: string;
}

// --- 2) 확장: interface extends vs type & ---
interface DigitalProduct extends Product {
  downloadUrl: string;
}
type VipCustomer = Customer & { tier: "gold" | "platinum" };

const ebook: DigitalProduct = { sku: "EB-0001", name: "TypeScript 입문 전자책", price: 18000, downloadUrl: "https://cdn.example.com/eb-0001" };
const vip: VipCustomer = { id: "C-001", name: "김하늘", tier: "gold" };
console.log("1) 확장:", ebook.name, ebook.downloadUrl, "/", vip.name, vip.tier);

// & 로 충돌하는 프로퍼티를 합치면 never 가 됩니다. 값을 넣을 수 없습니다.
type Conflict = { id: string } & { id: number };
function conflictDemo(): void {
  // @ts-expect-error  id 는 string 이면서 number 여야 하므로 never 입니다
  const impossible: Conflict = { id: "A-1" };
  void impossible;
}
void conflictDemo;

// --- 3) 선언 병합: 같은 이름의 interface 는 합쳐집니다 ---
interface ShopSettings {
  theme: string;
}
interface ShopSettings {
  locale: string;
}
const settings: ShopSettings = { theme: "light", locale: "ko-KR" }; // 둘 다 있어야 합니다
console.log("2) 병합된 interface:", settings);

// --- 4) 선택 프로퍼티 다루기 ---
function contactLine(customer: Customer): string {
  // customer.phone.trim() 은 오류: 'customer.phone' is possibly 'undefined'.
  const phone = customer.phone?.trim() ?? "연락처 없음";
  return `${customer.name} (${phone})`;
}
console.log("3)", contactLine({ id: "C-001", name: "김하늘", phone: " 010-1234-5678 " }));
console.log("3)", contactLine({ id: "C-002", name: "이도윤" })); // phone 을 빼도 됩니다

// --- 5) readonly 는 얕습니다 ---
interface Cart {
  readonly owner: string;
  readonly items: string[]; // 배열 "대입"만 막힘
  readonly coupons: readonly string[]; // 배열 "내용"까지 막힘
}
const cart: Cart = { owner: "C-001", items: ["KB-0087"], coupons: ["WELCOME"] };
cart.items.push("MS-0031"); // 허용됩니다 — readonly 는 items 대입만 막습니다
function readonlyDemo(): void {
  // @ts-expect-error  owner 는 readonly
  cart.owner = "C-999";
  // @ts-expect-error  readonly string[] 에는 push 가 없습니다
  cart.coupons.push("VIP10");
}
void readonlyDemo;
console.log("4) items:", cart.items, "coupons:", cart.coupons);

// --- 6) Readonly<T>: 모든 프로퍼티를 읽기 전용으로 ---
function render(product: Readonly<Product>): string {
  // product.price = 0;  ← 여기서 고치려 하면 오류가 납니다
  return `${product.name} ${product.price.toLocaleString("ko-KR")}원${product.description ? ` - ${product.description}` : ""}`;
}
console.log("5)", render({ sku: "KB-0087", name: "무선 키보드", price: 59000 }));
