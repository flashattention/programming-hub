// 단언(as, !)은 검사가 아니라 주장입니다
export {};

type Customer = { id: string; name: string; grade: "basic" | "vip" };
const customers: Customer[] = [
  { id: "C-1", name: "김하늘", grade: "vip" },
  { id: "C-2", name: "이도윤", grade: "basic" },
];

// --- 1) as 는 실행 중에 아무것도 하지 않습니다 ---
const fromServer: unknown = { id: "C-3", name: 42 }; // name 이 숫자, grade 없음
const asserted = fromServer as Customer; // 통과. 타입이 지워지면 이 줄은 그냥 대입입니다
console.log("--- as ---");
console.log("asserted.name 의 실제 타입:", typeof asserted.name, "/ grade:", asserted.grade);

// 전혀 겹치지 않는 타입은 거부합니다
// @ts-expect-error — Conversion of type 'string' to type 'number' may be a mistake
const n = "42" as number;
// as unknown as 는 그 안전장치마저 끕니다
const forced = "42" as unknown as number;
console.log("forced 는 number 타입이지만 실제로는:", typeof forced, `→ forced.toFixed 는 ${typeof (forced as unknown as { toFixed?: unknown }).toFixed}`);
void n;

// --- 2) ! (non-null 단언) ---
function findWithBang(id: string): Customer {
  return customers.find((c) => c.id === id)!; // "절대 undefined 아님"이라고 주장
}
console.log("\n--- ! ---");
try {
  const c = findWithBang("C-9");
  console.log(c.name.toUpperCase());
} catch (error) {
  console.log("실패:", (error as Error).message, "← 어디서 왜 없는지 알 수 없음");
}

// --- 3) 검사 코드로 바꾸기 ---
// 던지기만 하는 함수는 반환 타입 never 를 직접 적습니다.
function fail(message: string): never {
  throw new Error(message);
}

function findCustomer(id: string): Customer {
  const found = customers.find((c) => c.id === id); // Customer | undefined
  if (!found) fail(`고객 ${id} 를 찾을 수 없습니다`);
  return found; // fail 이 never 라서 여기서 found 는 Customer
}

console.log("\n--- 검사 코드 ---");
console.log(findCustomer("C-1").name);
try {
  findCustomer("C-9");
} catch (error) {
  console.log("실패:", (error as Error).message, "← 원인이 분명한 메시지");
}

// --- 4) 함수 선언문은 던지기만 해도 void 로 추론됩니다 ---
function failNoAnnotation(message: string) {
  throw new Error(message);
}
const failArrow = (message: string) => {
  throw new Error(message);
};
type R1 = ReturnType<typeof failNoAnnotation>; // void
type R2 = ReturnType<typeof failArrow>; // never
const r1Check: R1 = undefined; // void 라서 undefined 를 담을 수 있습니다
// @ts-expect-error — never 에는 어떤 값도 넣을 수 없습니다
const r2Check: R2 = undefined;
void [r1Check, r2Check];

function findCustomerBroken(id: string): Customer {
  const found = customers.find((c) => c.id === id);
  if (!found) failNoAnnotation("없음");
  // @ts-expect-error — failNoAnnotation 이 void 라서 found 가 좁혀지지 않습니다 (Customer | undefined)
  return found;
}
void findCustomerBroken;

// --- 5) never 가 나타나는 다른 자리 ---
type Impossible = string & number; // never
const values: Impossible[] = []; // 이 배열에는 아무것도 넣을 수 없습니다
console.log("\nstring & number 배열의 길이:", values.length);
