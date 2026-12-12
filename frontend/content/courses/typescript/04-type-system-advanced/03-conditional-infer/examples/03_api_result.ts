// API 응답과 중첩 객체에 조건부 타입 적용하기
export {};

type ApiResponse<T> =
  | { ok: true; data: T; requestId: string }
  | { ok: false; error: { code: string; message: string }; requestId: string };

type SuccessData<T> = T extends { ok: true; data: infer D } ? D : never;
type ErrorInfo<T> = T extends { ok: false; error: infer E } ? E : never;
type Unwrap<T> = T extends { ok: true; data: infer D }
  ? D
  : T extends { ok: false; error: infer E }
    ? E
    : never;

type Order = {
  id: string;
  amount: number;
  items: Array<{ sku: string; quantity: number }>;
  meta: { createdAt: string; channel: "web" | "app" };
};

type OrderResponse = ApiResponse<Order>;
type OrderData = SuccessData<OrderResponse>; // Order
type OrderError = ErrorInfo<OrderResponse>; // { code: string; message: string }
type Unwrapped = Unwrap<OrderResponse>; // Order | { code; message }

const response: OrderResponse = {
  ok: true,
  requestId: "req-1",
  data: {
    id: "A-1001",
    amount: 36000,
    items: [{ sku: "KB-01", quantity: 2 }],
    meta: { createdAt: "2026-12-01T09:00:00Z", channel: "web" },
  },
};

function describe(responseValue: OrderResponse): string {
  if (responseValue.ok) {
    const data: OrderData = responseValue.data;
    const first = data.items[0];
    return `주문 ${data.id}, 첫 항목 ${first?.sku ?? "없음"}`;
  }
  const error: OrderError = responseValue.error;
  return `오류 ${error.code}: ${error.message}`;
}
console.log(describe(response));

// 실패 응답도 같은 타입으로 다룹니다.
const failure: OrderResponse = {
  ok: false,
  requestId: "req-2",
  error: { code: "NOT_FOUND", message: "주문을 찾을 수 없습니다" },
};
function errorCode(responseValue: OrderResponse): string {
  return responseValue.ok ? "OK" : responseValue.error.code;
}
console.log("실패 응답:", errorCode(failure));

// DeepReadonly: 객체·배열을 재귀적으로 읽기 전용으로 만듭니다.
type DeepReadonly<T> = T extends (...args: never[]) => unknown
  ? T
  : T extends object
    ? { readonly [K in keyof T]: DeepReadonly<T[K]> }
    : T;

type FrozenOrder = DeepReadonly<Order>;
const safe: FrozenOrder = response.ok ? response.data : {
  id: "",
  amount: 0,
  items: [],
  meta: { createdAt: "", channel: "web" },
};
const tryMutateFrozen = () => {
  // @ts-expect-error — 최상위 프로퍼티는 읽기 전용입니다
  safe.amount = 1;
  // @ts-expect-error — 중첩 배열의 요소도 읽기 전용입니다
  safe.items[0]!.quantity = 99;
};
void tryMutateFrozen;
console.log("읽기 전용 주문:", safe.id, safe.items.length);

// 재귀 조건부 타입으로 Promise 중첩을 끝까지 벗길 수 있습니다.
type DeepAwaited<T> = T extends PromiseLike<infer U> ? DeepAwaited<U> : T;
type Nested = Promise<Promise<Promise<Order>>>;
type Resolved = DeepAwaited<Nested>;
const resolved: Resolved = {
  id: "A-1002",
  amount: 8500,
  items: [{ sku: "MS-01", quantity: 1 }],
  meta: { createdAt: "2026-12-02T09:00:00Z", channel: "app" },
};
console.log("중첩 Promise 해제 타입의 id:", resolved.id);

// 너무 깊은 재귀는 컴파일러 한계에 부딪힙니다. 실제 코드에서는 깊이 제한을 두거나
// 라이브러리의 Awaited 를 쓰는 편이 안전합니다.
