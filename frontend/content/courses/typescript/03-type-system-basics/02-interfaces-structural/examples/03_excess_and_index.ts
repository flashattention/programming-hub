// 초과 프로퍼티 검사와 인덱스 시그니처
export {};

interface Customer {
  name: string;
  phone?: string;
}

// --- 1) 객체 리터럴을 바로 쓸 때만 초과 프로퍼티 검사가 일어납니다 ---
function save(customer: Customer): string {
  return `${customer.name} / ${customer.phone ?? "(전화번호 없음)"}`;
}

function excessDemo(): void {
  // @ts-expect-error  phnoe 는 phone 의 오타 — 리터럴을 바로 넘기면 잡힙니다
  save({ name: "김하늘", phnoe: "010-1234-5678" });
}
void excessDemo;

const typo = { name: "김하늘", phnoe: "010-1234-5678" };
// 변수를 거치면 검사가 없습니다. 오타가 조용히 통과하고 전화번호가 사라집니다.
console.log("1) 중간 변수를 거친 오타:", save(typo));

// 반환 타입을 적으면 return 하는 리터럴도 검사됩니다.
function fromForm(name: string, phone: string): Customer {
  return { name, phone };
  // return { name, phnoe: phone };  ← 이렇게 쓰면 바로 오류가 납니다
}
console.log("1) 반환 타입이 적힌 함수:", save(fromForm("이도윤", "010-2222-3333")));

// --- 2) 인덱스 시그니처: 키가 데이터인 사전 ---
type Inventory = { [sku: string]: number };
const inventory: Inventory = { "KB-0087": 12, "MS-0031": 0 };
inventory["HD-0001"] = 5;
console.log("2) 재고:", inventory);

// 함정: 없는 키도 number 로 보입니다
const missing = inventory["XX-0000"]; // 타입: number, 실제 값: undefined
console.log("2) 없는 키를 읽으면:", missing, "/ 더하면:", missing + 1);

// 안전하게 읽기
function stockOf(table: Inventory, sku: string): number {
  return table[sku] ?? 0;
}
console.log("2) 기본값으로 읽기:", stockOf(inventory, "XX-0000"), "/ in 으로 확인:", "XX-0000" in inventory);

// --- 3) Record 와 리터럴 키 ---
type ShippingMethod = "standard" | "express" | "pickup";
// 키를 유니온으로 주면 "전부 있어야" 합니다. 하나라도 빠지면 오류입니다.
const SHIPPING_FEE: Record<ShippingMethod, number> = { standard: 3000, express: 5000, pickup: 0 };
function missingKeyDemo(): void {
  // @ts-expect-error  pickup 이 빠졌습니다
  const incomplete: Record<ShippingMethod, number> = { standard: 3000, express: 5000 };
  void incomplete;
}
void missingKeyDemo;
console.log("3) 배송비 표:", SHIPPING_FEE);

// --- 4) 고정 프로퍼티와 사전을 섞을 때는 사전을 안쪽으로 ---
type Snapshot = { updatedAt: string; items: Record<string, number> };
const snapshot: Snapshot = { updatedAt: "2026-12-01T09:00:00+09:00", items: { ...inventory } };
const outOfStock = Object.entries(snapshot.items)
  .filter(([, count]) => count === 0)
  .map(([sku]) => sku);
console.log("4) 품절:", outOfStock, "기준 시각:", snapshot.updatedAt);
