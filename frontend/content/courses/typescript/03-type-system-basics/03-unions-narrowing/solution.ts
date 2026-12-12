// 실습: 유니온과 내로잉
//
// 주문 수집 서버의 입력 처리 함수 다섯 개를 완성하세요.
//
// 1. normalizeAmount(input)  — input: string | number | null | undefined
//    - null, undefined → 0
//    - number → 그대로
//    - string → 쉼표(,)와 "원" 을 모두 지우고 앞뒤 공백을 없앤 뒤 숫자로. 예: "1,290,000원" → 1290000
//      변환 결과가 숫자가 아니면(NaN) Error 를 던집니다.
//    - 주의: 0 과 "0" 도 올바른 금액입니다
//
// 2. formatRecipient(recipient)  — Recipient 는 세 가지 모양 중 하나입니다
//    - string(이메일 주소만)          → 그대로.                예: "sky@example.com"
//    - { name, email }               → "이름 <이메일>"          예: "김하늘 <sky@example.com>"
//    - { name, phone }               → "이름 (전화번호)"        예: "이도윤 (010-2222-3333)"
//
// 3. isOrderStatus(value)  — 타입 가드
//    value 가 ORDER_STATUSES 중 하나인 문자열이면 true. 반환 타입을 타입 서술어로 바꿔야
//    호출한 쪽에서 value 가 OrderStatus 로 좁혀집니다.
//
// 4. assertPositiveAmount(value)  — 단언 함수
//    value 가 0 보다 큰 유한한 숫자가 아니면 RangeError 를 던집니다.
//    반환 타입을 단언 시그니처로 바꿔야 호출 다음 줄부터 value 가 number 로 좁혀집니다.
//
// 5. parseOrders(raw)  — raw: unknown (JSON.parse 결과)
//    - raw 가 배열이 아니면 TypeError 를 던집니다
//    - 배열의 각 요소 중 { id: string, status: OrderStatus, amount: number } 모양인 것만 골라 돌려줍니다
//      (null, 문자열, 필드가 빠졌거나 타입이 틀린 객체는 건너뜁니다. 결과 객체에는 id, status, amount 만 담습니다)

import assert from "node:assert/strict";

const ORDER_STATUSES = ["pending", "paid", "shipped", "cancelled"] as const;
type OrderStatus = (typeof ORDER_STATUSES)[number];
type Order = { id: string; status: OrderStatus; amount: number };
type Recipient = string | { name: string; email: string } | { name: string; phone: string };

function normalizeAmount(input: string | number | null | undefined): number {
  if (input === null || input === undefined) return 0;
  if (typeof input === "number") return input;
  const amount = Number(input.replaceAll(",", "").replaceAll("원", "").trim());
  if (Number.isNaN(amount)) throw new Error(`금액으로 바꿀 수 없습니다: ${input}`);
  return amount;
}

function formatRecipient(recipient: Recipient): string {
  if (typeof recipient === "string") return recipient;
  if ("email" in recipient) return `${recipient.name} <${recipient.email}>`;
  return `${recipient.name} (${recipient.phone})`;
}

function isOrderStatus(value: unknown): value is OrderStatus {
  return typeof value === "string" && (ORDER_STATUSES as readonly string[]).includes(value);
}

function assertPositiveAmount(value: unknown): asserts value is number {
  if (typeof value !== "number" || !Number.isFinite(value) || value <= 0) {
    throw new RangeError(`금액은 0 보다 큰 숫자여야 합니다: ${String(value)}`);
  }
}

function parseOrders(raw: unknown): Order[] {
  if (!Array.isArray(raw)) throw new TypeError("주문 목록은 배열이어야 합니다");
  const orders: Order[] = [];
  for (const item of raw) {
    if (typeof item !== "object" || item === null) continue;
    if (!("id" in item) || typeof item.id !== "string") continue;
    if (!("status" in item) || !isOrderStatus(item.status)) continue;
    if (!("amount" in item) || typeof item.amount !== "number") continue;
    orders.push({ id: item.id, status: item.status, amount: item.amount });
  }
  return orders;
}

console.log(normalizeAmount("36,000원"), formatRecipient({ name: "김하늘", email: "sky@example.com" }));

// ---- 자가 채점 (이 아래는 수정하지 마세요)
type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends (<T>() => T extends Y ? 1 : 2) ? true : false;
type Expect<T extends true> = T;

// 3. isOrderStatus 가 true 인 분기에서 value 가 OrderStatus 로 좁혀져야 합니다
function _guardCheck(value: unknown): void {
  if (isOrderStatus(value)) {
    type _t1 = Expect<Equal<typeof value, OrderStatus>>;
  }
}
// 4. assertPositiveAmount 를 호출한 다음 줄부터 value 가 number 여야 합니다
function _assertCheck(value: unknown): void {
  assertPositiveAmount(value);
  type _t2 = Expect<Equal<typeof value, number>>;
}
void _guardCheck;
void _assertCheck;

// 1. normalizeAmount
assert.equal(normalizeAmount(8500), 8500, "숫자는 그대로 돌려줍니다");
assert.equal(normalizeAmount("36,000"), 36000, "쉼표를 지워야 합니다");
assert.equal(normalizeAmount("1,290,000원"), 1290000, "쉼표를 모두, 그리고 \"원\" 도 지워야 합니다");
assert.equal(normalizeAmount(" 5000 원 "), 5000, "앞뒤 공백도 지워야 합니다");
assert.equal(normalizeAmount(null), 0, "null 은 0 입니다");
assert.equal(normalizeAmount(undefined), 0, "undefined 는 0 입니다");
assert.equal(normalizeAmount(0), 0, "0 은 올바른 금액입니다");
assert.equal(normalizeAmount("0"), 0, "\"0\" 도 0 입니다");
assert.throws(() => normalizeAmount("삼만원"), Error, "숫자로 바꿀 수 없는 문자열이면 Error 를 던져야 합니다");

// 2. formatRecipient
assert.equal(formatRecipient("sky@example.com"), "sky@example.com", "문자열은 그대로 돌려줍니다");
assert.equal(formatRecipient({ name: "김하늘", email: "sky@example.com" }), "김하늘 <sky@example.com>", "{ name, email } 은 \"이름 <이메일>\" 입니다");
assert.equal(formatRecipient({ name: "이도윤", phone: "010-2222-3333" }), "이도윤 (010-2222-3333)", "{ name, phone } 은 \"이름 (전화번호)\" 입니다");

// 3. isOrderStatus
for (const status of ORDER_STATUSES) assert.equal(isOrderStatus(status), true, `"${status}" 는 올바른 상태입니다`);
for (const bad of ["piad", "PAID", "", null, undefined, 1, {}, ["paid"]]) {
  assert.equal(isOrderStatus(bad), false, `${JSON.stringify(bad)} 은(는) 올바른 상태가 아닙니다`);
}

// 4. assertPositiveAmount
assert.doesNotThrow(() => assertPositiveAmount(36000), "36000 은 통과해야 합니다");
assert.doesNotThrow(() => assertPositiveAmount(0.5), "0.5 는 통과해야 합니다");
for (const bad of [0, -100, Number.NaN, Number.POSITIVE_INFINITY, "36000", null]) {
  assert.throws(() => assertPositiveAmount(bad), RangeError, `${String(bad)} 이면 RangeError 를 던져야 합니다`);
}

// 5. parseOrders
const raw: unknown = JSON.parse(`[
  {"id": "A-1001", "status": "paid", "amount": 36000, "memo": "문앞"},
  {"id": "A-1002", "status": "piad", "amount": 8500},
  {"id": "A-1003", "status": "shipped", "amount": "129000"},
  null,
  "A-1004",
  {"status": "paid", "amount": 1000},
  {"id": "A-1005", "status": "cancelled", "amount": 0}
]`);
assert.deepEqual(
  parseOrders(raw),
  [
    { id: "A-1001", status: "paid", amount: 36000 },
    { id: "A-1005", status: "cancelled", amount: 0 },
  ],
  "모양이 올바른 주문(A-1001, A-1005)만 id, status, amount 만 담아 돌려줘야 합니다",
);
assert.deepEqual(parseOrders([]), [], "빈 배열이면 빈 배열입니다");
assert.throws(() => parseOrders({ orders: [] }), TypeError, "배열이 아니면 TypeError 를 던져야 합니다");
assert.throws(() => parseOrders(null), TypeError, "null 이면 TypeError 를 던져야 합니다");
console.log("✅ 모든 테스트 통과!");
