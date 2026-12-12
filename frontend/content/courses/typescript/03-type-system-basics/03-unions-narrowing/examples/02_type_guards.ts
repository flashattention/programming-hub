// 사용자 정의 타입 가드와 단언 함수
export {};

const ORDER_STATUSES = ["pending", "paid", "shipped"] as const;
type OrderStatus = (typeof ORDER_STATUSES)[number];
type Order = { id: string; status: OrderStatus; amount: number };

// --- 1) 타입 가드: value is T ---
function isOrderStatus(value: unknown): value is OrderStatus {
  return typeof value === "string" && (ORDER_STATUSES as readonly string[]).includes(value);
}

function isOrder(value: unknown): value is Order {
  if (typeof value !== "object" || value === null) return false;
  // in 으로 확인하면 그 프로퍼티를 읽을 수 있게 좁혀집니다
  return (
    "id" in value && typeof value.id === "string" &&
    "status" in value && isOrderStatus(value.status) &&
    "amount" in value && typeof value.amount === "number"
  );
}

// 외부에서 온 JSON 은 타입을 알 수 없으므로 unknown 으로 받습니다
const raw: unknown = JSON.parse(`[
  {"id": "A-1001", "status": "paid", "amount": 36000},
  {"id": "A-1002", "status": "piad", "amount": 8500},
  {"id": "A-1003", "status": "shipped", "amount": "129000"},
  null,
  {"id": "A-1004", "status": "pending", "amount": 54000}
]`);

if (Array.isArray(raw)) {
  // filter 에 타입 가드를 넘기면 결과 배열의 타입도 Order[] 가 됩니다
  const valid: Order[] = raw.filter(isOrder);
  console.log("1) 올바른 주문:", valid.map((order) => order.id), `(${raw.length}건 중 ${valid.length}건)`);
}

// --- 2) TS 5.5 의 추론된 타입 서술어 ---
const lookup = new Map([["C-001", "김하늘"], ["C-002", "이도윤"]]);
const names = ["C-001", "C-404", "C-002"].map((id) => lookup.get(id)).filter((name) => name !== undefined);
// names 의 타입은 (string | undefined)[] 가 아니라 string[] 입니다
console.log("2) 찾은 고객:", names.map((name) => name.padEnd(4, "_")));

// --- 3) 단언 함수: asserts value is T ---
function assertIsString(value: unknown, name: string): asserts value is string {
  if (typeof value !== "string") {
    throw new TypeError(`${name} 은(는) 문자열이어야 합니다. 받은 값: ${JSON.stringify(value)}`);
  }
}

function readOrderId(body: { orderId?: unknown }): string {
  assertIsString(body.orderId, "orderId");
  return body.orderId.toUpperCase(); // 이 줄부터 string
}

console.log("3)", readOrderId({ orderId: "a-1001" }));
try {
  readOrderId({ orderId: 1001 });
} catch (error) {
  console.log("3) 검증 실패:", (error as Error).message);
}

// --- 4) asserts condition ---
function invariant(condition: unknown, message: string): asserts condition {
  if (!condition) throw new Error(message);
}
const env: Record<string, string | undefined> = { PAYMENT_API_KEY: "sk_test_123" };
const apiKey = env.PAYMENT_API_KEY;
invariant(apiKey, "PAYMENT_API_KEY 가 설정되지 않았습니다");
console.log("4) 키 길이:", apiKey.length); // 이제 string

// --- 5) 거짓말하는 가드: 타입 검사는 통과하지만 실행 중에 터집니다 ---
function isEmailBuggy(value: unknown): value is string {
  return typeof value === "number"; // 틀린 구현 — 컴파일러는 검증하지 않습니다
}
const input: unknown = 42;
if (isEmailBuggy(input)) {
  try {
    console.log(input.toLowerCase()); // 타입은 string 이라고 믿지만 실제로는 숫자
  } catch (error) {
    console.log("5) 거짓말하는 가드의 결과:", (error as Error).message);
  }
}
