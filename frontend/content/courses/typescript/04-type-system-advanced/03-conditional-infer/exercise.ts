// 실습: 조건부 타입과 infer
//
// 아래 여섯 타입과 함수 하나를 완성하세요.
//
// 1. MyExclude<T, U>  — T 의 유니온에서 U 에 할당 가능한 멤버를 제거
// 2. MyExtract<T, U>  — T 의 유니온에서 U 에 할당 가능한 멤버만 추출
// 3. MyReturnType<T>  — 함수 타입 T 의 반환 타입
// 4. MyParameters<T>  — 함수 타입 T 의 매개변수 튜플 타입
// 5. MyAwaited<T>     — Promise 를 재귀적으로 벗긴 타입
// 6. Last<T>          — 튜플의 마지막 요소 타입
// 7. unwrap(response) — 성공이면 data 를, 실패면 Error 를 던지는 런타임 함수
//
// 힌트: 1~2 는 T extends U ? ... : ... 의 분배 법칙을, 3~6 은 infer 를 사용합니다.

import assert from "node:assert/strict";

// TODO: T extends U ? never : T
type MyExclude<T, U> = any;

// TODO: T extends U ? T : never
type MyExtract<T, U> = any;

// TODO: T extends (...args: any[]) => infer R ? R : never
type MyReturnType<T> = any;

// TODO: T extends (...args: infer P) => any ? P : never
type MyParameters<T> = any;

// TODO: T extends PromiseLike<infer U> ? MyAwaited<U> : T
type MyAwaited<T> = any;

// TODO: T extends readonly [...unknown[], infer L] ? L : never
type Last<T extends readonly unknown[]> = any;

function unwrap<T>(response: { ok: true; data: T } | { ok: false; error: string }): T {
  // TODO: ok 이면 response.data 를 돌려주고, 아니면 new Error(response.error) 를 던지세요.
  return undefined as T;
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type Status = "paid" | "shipped" | "cancelled";
type _t1 = Expect<Equal<MyExclude<Status, "cancelled">, "paid" | "shipped">>;
type _t2 = Expect<Equal<MyExtract<Status, "paid" | "cancelled">, "paid" | "cancelled">>;
type _t3 = Expect<Equal<MyExclude<never, string>, never>>;

function createOrder(customerId: string, amount: number) {
  return { id: "A-1001", customerId, amount };
}
function sum(a: number, b: number): number {
  return a + b;
}

type Created = MyReturnType<typeof createOrder>;
type Args = MyParameters<typeof sum>;
type Loaded = MyAwaited<Promise<Promise<{ id: string }>>>;
type TupleLast = Last<[string, number, boolean]>;
type _t4 = Expect<Equal<Created, { id: string; customerId: string; amount: number }>>;
type _t5 = Expect<Equal<Args, [a: number, b: number]>>;
type _t6 = Expect<Equal<Loaded, { id: string }>>;
type _t7 = Expect<Equal<TupleLast, boolean>>;
type _t8 = Expect<Equal<Last<[]>, never>>;

const order = createOrder("C-01", 36000);
const orderTyped: Created = order;
assert.equal(orderTyped.id, "A-1001", "createOrder 는 id 가 있는 객체를 돌려줘야 합니다");
assert.equal(orderTyped.amount, 36000, "createOrder 의 amount 가 보존되어야 합니다");

const args: Args = [1000, 2500];
assert.equal(sum(...args), 3500, "MyParameters 로 꺼낸 튜플을 그대로 펼칠 수 있어야 합니다");

assert.equal(unwrap({ ok: true, data: 42 }), 42, "성공 응답이면 data 를 돌려줘야 합니다");
assert.deepEqual(unwrap({ ok: true, data: { id: "A-1" } }), { id: "A-1" }, "객체 data 도 그대로 돌려줘야 합니다");
assert.throws(() => unwrap({ ok: false, error: "주문 없음" }), /주문 없음/, "실패 응답이면 Error 를 던져야 합니다");

// @ts-expect-error — Last<[string, number]> 는 number 이므로 boolean 을 넣을 수 없습니다
const wrongLast: Last<[string, number]> = true;
void wrongLast;

console.log("✅ 모든 테스트 통과!");
