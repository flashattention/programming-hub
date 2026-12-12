// any vs unknown: 형식이 바뀐 데이터가 들어왔을 때 어디서 실패하는가
export {};

type Order = { id: string; amount: number; customer: { cardId: string } };

// 처음에는 이 형식이었는데, 어느 날 프런트엔드가 customer → customerId 로 바꿔 보냈습니다.
const goodBody = '{"id":"A-1001","amount":36000,"customer":{"cardId":"CARD-77"}}';
const changedBody = '{"id":"A-1002","amount":8500,"customerId":"C-9"}';

function charge(cardId: string, amount: number): string {
  return `${cardId} 로 ${amount.toLocaleString("ko-KR")}원 결제`;
}

// --- 1) any 로 받기: 타입 오류는 없지만, 실행 중에 엉뚱한 곳에서 터집니다 ---
function handleWithAny(raw: string): string {
  const body = JSON.parse(raw); // any
  const order = body as Order; // 검사 없이 "Order 라고 치자"
  return charge(order.customer.cardId, order.amount);
}

console.log("--- any ---");
for (const raw of [goodBody, changedBody]) {
  try {
    console.log("성공:", handleWithAny(raw));
  } catch (error) {
    console.log("실패:", (error as Error).message, "← 원인을 알기 어려운 메시지");
  }
}

// any 는 번집니다: 꺼낸 프로퍼티도, 호출 결과도 any 입니다.
const parsed = JSON.parse(goodBody);
const deep = parsed.customer.cardId.whatever; // 모두 any — 컴파일러가 아무 말도 하지 않습니다
console.log("any 에서 꺼낸 값:", deep);

// --- 2) unknown 으로 받기: 확인하기 전에는 쓸 수 없습니다 ---
function isOrder(value: unknown): value is Order {
  if (typeof value !== "object" || value === null) return false;
  if (!("id" in value) || typeof value.id !== "string") return false;
  if (!("amount" in value) || typeof value.amount !== "number") return false;
  if (!("customer" in value) || typeof value.customer !== "object" || value.customer === null) return false;
  return "cardId" in value.customer && typeof value.customer.cardId === "string";
}

function handleWithUnknown(raw: string): string {
  const body: unknown = JSON.parse(raw);
  // @ts-expect-error — 'body' is of type 'unknown'. 확인 없이 쓸 수 없습니다
  void body.customer;
  if (!isOrder(body)) {
    throw new Error(`주문 형식이 아닙니다: ${raw}`);
  }
  return charge(body.customer.cardId, body.amount); // 여기서 body 는 Order
}

console.log("\n--- unknown ---");
for (const raw of [goodBody, changedBody]) {
  try {
    console.log("성공:", handleWithUnknown(raw));
  } catch (error) {
    console.log("실패:", (error as Error).message, "← 경계에서, 원인이 분명하게");
  }
}

// --- 3) catch 의 error 는 unknown 입니다 ---
function toErrorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  if (typeof error === "string") return error;
  return "알 수 없는 오류";
}

console.log("\n--- catch (error: unknown) ---");
const throwers: Array<() => void> = [
  () => {
    throw new Error("재고 부족");
  },
  () => {
    throw "결제 시간 초과"; // 문자열도 던질 수 있습니다
  },
  () => {
    throw { code: 500 };
  },
];
for (const run of throwers) {
  try {
    run();
  } catch (error) {
    console.log(`(error as Error).message = ${String((error as Error).message)}`.padEnd(42), `| toErrorMessage = ${toErrorMessage(error)}`);
  }
}
