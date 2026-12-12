// 실습: 템플릿 리터럴 타입
//
// 아래 네 가지를 완성하세요.
//
// 1. Split<S, D> — 문자열 S 를 구분자 D 로 나눈 튜플.
//    Split<"orders/A-1/items", "/"> 는 ["orders", "A-1", "items"].
//    힌트: S extends `${infer Head}${D}${infer Tail}` ? [Head, ...Split<Tail, D>] : [S]
//
// 2. HandlerName<T> — 이벤트 이름 T 를 "on" + Capitalize 한 이름으로.
//    HandlerName<"created" | "shipped"> 는 "onCreated" | "onShipped".
//
// 3. RouteParams<S> — 경로 문자열에서 ":이름" 부분만 뽑아 { 이름: string } 객체로.
//    RouteParams<"/orders/:orderId/items/:itemId"> 는 { orderId: string; itemId: string }.
//    힌트: Split<S, "/">[number] 를 매핑하면서 `:${infer Name}` 인 키만 남기세요.
//
// 4. buildPath(template, params) — ":이름" 자리를 params 값으로 치환한 문자열.
//    buildPath("/orders/:orderId", { orderId: "A-1001" }) 는 "/orders/A-1001".

import assert from "node:assert/strict";

type Split<S extends string, D extends string> = S extends `${infer Head}${D}${infer Tail}`
  ? [Head, ...Split<Tail, D>]
  : [S];

type HandlerName<T extends string> = `on${Capitalize<T>}`;

type RouteParams<S extends string> = {
  [Part in Split<S, "/">[number] as Part extends `:${infer Name}` ? Name : never]: string;
};

function buildPath<const S extends string>(template: S, params: RouteParams<S>): string {
  return template.replace(/:([A-Za-z][A-Za-z0-9]*)/g, (_, name: string) => {
    const value = (params as Record<string, string>)[name];
    if (value === undefined) throw new Error(`경로 매개변수 누락: ${name}`);
    return value;
  });
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type _t1 = Expect<Equal<Split<"orders/A-1/items", "/">, ["orders", "A-1", "items"]>>;
type _t2 = Expect<Equal<Split<"orders", "/">, ["orders"]>>;
type _t3 = Expect<Equal<HandlerName<"created" | "shipped">, "onCreated" | "onShipped">>;
type _t4 = Expect<Equal<RouteParams<"/orders/:orderId/items/:itemId">, { orderId: string; itemId: string }>>;
type _t5 = Expect<Equal<RouteParams<"/orders">, {}>>;
type _t6 = Expect<Equal<RouteParams<"/customers/:customerId">, { customerId: string }>>;

const orderPath = buildPath("/orders/:orderId/items/:itemId", { orderId: "A-1001", itemId: "I-2" });
assert.equal(orderPath, "/orders/A-1001/items/I-2", "두 매개변수가 모두 치환되어야 합니다");

const customerPath = buildPath("/customers/:customerId", { customerId: "C-01" });
assert.equal(customerPath, "/customers/C-01", "매개변수 하나짜리 경로도 치환되어야 합니다");

const plainPath = buildPath("/orders", {});
assert.equal(plainPath, "/orders", "매개변수가 없는 경로는 그대로여야 합니다");

const callWithMissingParam = () => {
  // @ts-expect-error — itemId 가 빠졌습니다
  buildPath("/orders/:orderId/items/:itemId", { orderId: "A-1001" });
};
const callWithExtraParam = () => {
  // @ts-expect-error — template 에 없는 매개변수입니다
  buildPath("/customers/:customerId", { customerId: "C-01", orderId: "A-1001" });
};
void callWithMissingParam;
void callWithExtraParam;

const handler: HandlerName<"created"> = "onCreated";
assert.equal(handler, "onCreated", "HandlerName 은 on + Capitalize 여야 합니다");

console.log("✅ 모든 테스트 통과!");
