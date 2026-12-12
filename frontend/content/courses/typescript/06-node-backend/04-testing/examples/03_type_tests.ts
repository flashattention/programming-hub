// 타입 테스트: tsc --noEmit 이 통과해야 정답인 검증
type Equal<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

// 1. 런타임 함수의 타입 계약을 고정합니다.
function parseAmount(input: string): number {
  const value = Number(input.replaceAll(",", ""));
  if (!Number.isFinite(value)) throw new TypeError("금액이 아닙니다");
  return value;
}

type _ReturnType = Expect<Equal<ReturnType<typeof parseAmount>, number>>;
type _Parameter = Expect<Equal<Parameters<typeof parseAmount>[0], string>>;

// 2. 유니온에서 특정 멤버만 추출합니다.
type OrderEvent =
  | { type: "created"; orderId: string }
  | { type: "paid"; orderId: string; amount: number }
  | { type: "cancelled"; orderId: string; reason: string };

type PaidEvent = Extract<OrderEvent, { type: "paid" }>;
type _Paid = Expect<Equal<PaidEvent["amount"], number>>;

type EventName = OrderEvent["type"];
type _EventName = Expect<Equal<EventName, "created" | "paid" | "cancelled">>;

// 3. Awaited 로 Promise 안쪽 타입을 꺼냅니다.
async function loadOrder(id: string): Promise<{ id: string; amount: number }> {
  return { id, amount: 1000 };
}
type LoadedOrder = Awaited<ReturnType<typeof loadOrder>>;
type _Loaded = Expect<Equal<LoadedOrder, { id: string; amount: number }>>;

// 4. @ts-expect-error 는 "다음 줄에 타입 오류가 있어야 한다"는 테스트입니다.
//    오류가 사라지면 tsc 가 unused directive 로 실패시켜 계약 변경을 알려 줍니다.
const status: "paid" | "cancelled" = "paid";
// @ts-expect-error refunded 는 상태 유니온에 없습니다
const invalidStatus: "paid" | "cancelled" = "refunded";
void invalidStatus;

// 5. expectType 는 값을 인자로 받아 추론 결과를 확인합니다. 런타임 비용은 없습니다.
function expectType<T>(value: T): T {
  return value;
}
const amount = expectType<number>(parseAmount("36,000"));
console.log("파싱 결과:", amount);
console.log("상태:", status);

// 6. satisfies 는 값을 넓히지 않으면서 모양을 검사합니다.
const config = {
  retries: 3,
  timeoutMs: 5_000,
} satisfies Record<string, number>;
console.log("설정:", config.retries, config.timeoutMs);

console.log("타입 테스트 통과 (tsc --noEmit)");

export {};
