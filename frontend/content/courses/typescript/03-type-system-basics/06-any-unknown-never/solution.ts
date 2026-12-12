// 실습: 타입 구멍 메우기 — unknown, never, satisfies
//
// 아래 주문 처리 코드는 타입 오류가 하나도 없지만 as 와 ! 때문에 실행 중에 엉뚱하게 동작합니다.
// 검사 코드로 바꿔 구멍을 메우세요.
//
// 1. parseOrder(input: unknown): Order
//    input 이 객체이고 id(string), customerId(string), amount(number, 0 이상), status("paid" | "pending") 를
//    모두 만족하면, 이 네 필드만 담은 "새 객체"를 돌려줍니다. 하나라도 어긋나면
//    "잘못된 주문" 으로 시작하는 메시지의 Error 를 던집니다. (as 를 쓰지 마세요)
//
// 2. fail(message): never — 항상 Error 를 던지는 함수. 반환 타입이 never 여야 합니다.
//
// 3. findCustomer(customers, id): Customer
//    ! 대신, 못 찾으면 fail(`고객 ${id} 를 찾을 수 없습니다`) 를 호출하세요.
//
// 4. toErrorMessage(error: unknown): string
//    Error 면 message, 문자열이면 그 문자열, 그 밖에는 "알 수 없는 오류".
//
// 5. routes — 각 값이 Route 모양인지 검사하되, 키 이름("home" | "orders" | "orderDetail")은
//    타입에 남도록 satisfies 로 선언하세요.
//
// processOrder 는 위 함수들을 사용하는 완성된 코드입니다. 고칠 필요가 없습니다.

import assert from "node:assert/strict";

type Order = { id: string; customerId: string; amount: number; status: "paid" | "pending" };
type Customer = { id: string; name: string };
type Route = { path: string; auth: boolean };

function parseOrder(input: unknown): Order {
  if (typeof input !== "object" || input === null) {
    throw new Error("잘못된 주문: 객체가 아닙니다");
  }
  if (!("id" in input) || typeof input.id !== "string") {
    throw new Error("잘못된 주문: id 는 문자열이어야 합니다");
  }
  if (!("customerId" in input) || typeof input.customerId !== "string") {
    throw new Error("잘못된 주문: customerId 는 문자열이어야 합니다");
  }
  if (!("amount" in input) || typeof input.amount !== "number" || input.amount < 0) {
    throw new Error("잘못된 주문: amount 는 0 이상의 숫자여야 합니다");
  }
  if (!("status" in input) || (input.status !== "paid" && input.status !== "pending")) {
    throw new Error("잘못된 주문: status 는 paid 또는 pending 이어야 합니다");
  }
  return { id: input.id, customerId: input.customerId, amount: input.amount, status: input.status };
}

function fail(message: string): never {
  throw new Error(message);
}

function findCustomer(customers: readonly Customer[], id: string): Customer {
  const found = customers.find((c) => c.id === id);
  if (!found) fail(`고객 ${id} 를 찾을 수 없습니다`);
  return found;
}

function toErrorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  if (typeof error === "string") return error;
  return "알 수 없는 오류";
}

const routes = {
  home: { path: "/", auth: false },
  orders: { path: "/orders", auth: true },
  orderDetail: { path: "/orders/:id", auth: true },
} satisfies Record<string, Route>;

// 완성된 코드: 위 함수들을 조합해 주문 한 건을 처리합니다.
function processOrder(input: unknown, customers: readonly Customer[]): string {
  try {
    const order = parseOrder(input);
    const customer = findCustomer(customers, order.customerId);
    return `${customer.name}님 주문 ${order.id}: ${order.amount}원 (${order.status})`;
  } catch (error) {
    return `처리 실패: ${toErrorMessage(error)}`;
  }
}

console.log(processOrder({ id: "A-1001", customerId: "C-1", amount: 36000, status: "paid" }, [{ id: "C-1", name: "김하늘" }]));

// ---- 자가 채점 (이 아래는 수정하지 마세요)
type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends (<T>() => T extends Y ? 1 : 2) ? true : false;
type Expect<T extends true> = T;
type _t1 = Expect<Equal<Parameters<typeof parseOrder>[0], unknown>>;
type _t2 = Expect<Equal<ReturnType<typeof fail>, never>>; // fail 의 반환 타입을 never 로 적었나요?
type _t3 = Expect<Equal<keyof typeof routes, "home" | "orders" | "orderDetail">>; // satisfies 를 쓰면 키 이름이 남습니다
type _t4 = Expect<Equal<(typeof routes)["orders"]["path"], string>>;

const customers: Customer[] = [
  { id: "C-1", name: "김하늘" },
  { id: "C-2", name: "이도윤" },
];

// 1. parseOrder
const raw = { id: "A-1001", customerId: "C-1", amount: 36000, status: "paid", memo: "문 앞에 놓아 주세요" };
const parsed = parseOrder(raw);
assert.deepEqual(parsed, { id: "A-1001", customerId: "C-1", amount: 36000, status: "paid" }, "네 필드만 담은 새 객체를 돌려줘야 합니다 (memo 같은 다른 필드는 빼세요)");
assert.notEqual(parsed as object, raw as object, "입력 객체를 그대로 돌려주지 말고 새 객체를 만드세요");
assert.deepEqual(parseOrder(JSON.parse('{"id":"A-2","customerId":"C-2","amount":0,"status":"pending"}')), { id: "A-2", customerId: "C-2", amount: 0, status: "pending" }, "amount 0 과 status pending 도 올바른 주문입니다");
const badInputs: unknown[] = [
  null,
  "A-1001",
  42,
  { customerId: "C-1", amount: 1000, status: "paid" }, // id 없음
  { id: 1001, customerId: "C-1", amount: 1000, status: "paid" }, // id 가 숫자
  { id: "A-1", amount: 1000, status: "paid" }, // customerId 없음
  { id: "A-1", customerId: "C-1", amount: "1000", status: "paid" }, // amount 가 문자열
  { id: "A-1", customerId: "C-1", amount: -500, status: "paid" }, // amount 음수
  { id: "A-1", customerId: "C-1", amount: 1000, status: "shipped" }, // 모르는 status
  { id: "A-1", customerId: "C-1", amount: 1000 }, // status 없음
];
for (const input of badInputs) {
  assert.throws(() => parseOrder(input), /^Error: 잘못된 주문/, `잘못된 입력 ${JSON.stringify(input)} 에는 "잘못된 주문" 으로 시작하는 Error 를 던져야 합니다`);
}

// 2. fail
assert.throws(() => fail("중단"), { message: "중단" }, "fail 은 받은 메시지로 Error 를 던져야 합니다");

// 3. findCustomer
assert.equal(findCustomer(customers, "C-2").name, "이도윤", "있는 고객은 찾아야 합니다");
assert.throws(() => findCustomer(customers, "C-9"), { message: "고객 C-9 를 찾을 수 없습니다" }, "못 찾으면 undefined 를 돌려주지 말고 Error 를 던져야 합니다");

// 4. toErrorMessage
assert.equal(toErrorMessage(new Error("재고 부족")), "재고 부족", "Error 면 message 만 돌려줍니다");
assert.equal(toErrorMessage(new TypeError("형식 오류")), "형식 오류", "Error 의 하위 클래스도 message 를 돌려줍니다");
assert.equal(toErrorMessage("시간 초과"), "시간 초과", "문자열이면 그대로 돌려줍니다");
assert.equal(toErrorMessage({ code: 500 }), "알 수 없는 오류", "그 밖의 값은 \"알 수 없는 오류\" 입니다");
assert.equal(toErrorMessage(undefined), "알 수 없는 오류");

// 5. routes
assert.equal(routes.orderDetail.path, "/orders/:id");
assert.equal(routes.orders.auth, true);

// 종합
assert.equal(processOrder(raw, customers), "김하늘님 주문 A-1001: 36000원 (paid)");
assert.equal(processOrder({ id: "A-3", customerId: "C-9", amount: 100, status: "paid" }, customers), "처리 실패: 고객 C-9 를 찾을 수 없습니다");
assert.match(processOrder({ id: "A-4", customerId: "C-1" }, customers), /^처리 실패: 잘못된 주문/);

console.log("✅ 모든 테스트 통과!");
