// 실습: App Router 매처, 태그 캐시, 서버 액션
//
// 1. resolveRoute(routes, pathname)
//    - 정적 > 동적([id]) > catch-all([...slug]) > optional catch-all([[..slug]]) 순으로 매칭합니다.
//    - params 는 { id: "A-1" } 또는 { slug: ["a","b"] } 형태입니다.
//      optional catch-all 이 빈 경로와 매칭되면 slug 는 undefined 입니다.
//    - 매칭이 없으면 undefined.
//
// 2. createTagCache()
//    - set(key, value, tags), get<T>(key), revalidateTag(tag), size 를 제공합니다.
//    - revalidateTag 는 해당 태그를 가진 항목만 삭제하고 삭제 개수를 돌려줍니다.
//
// 3. createOrderAction({ cache, nextId })
//    - 반환 함수는 (session, form) => ActionResult 입니다.
//    - session 이 null 이면 { ok:false, code:"UNAUTHORIZED" }
//    - role 이 customer 이고 form.customerId 가 userId 와 다르면 FORBIDDEN
//    - amount 는 문자열이며 1 이상의 정수여야 합니다. 아니면 VALIDATION_ERROR + issues
//    - 성공하면 nextId() 로 ID 를 만들고 cache 에 tags [`order:${id}`] 로 저장한 뒤
//      "orders" 태그를 무효화하고 { ok:true, orderId } 를 돌려줍니다.

import assert from "node:assert/strict";
import { z } from "zod";

export type RouteMatch =
  | { pattern: string; params: Record<string, string | string[] | undefined> }
  | undefined;

export function resolveRoute(routes: string[], pathname: string): RouteMatch {
  // TODO: 라우트를 구체성 순으로 정렬해 매칭하세요.
  void routes;
  void pathname;
  return undefined;
}

export type TagCache = {
  set(key: string, value: unknown, tags: string[]): void;
  get<T>(key: string): T | undefined;
  revalidateTag(tag: string): number;
  readonly size: number;
};

export function createTagCache(): TagCache {
  // TODO: 태그를 가진 캐시를 구현하세요.
  throw new Error("아직 구현되지 않았습니다");
}

export type Session = { userId: string; role: "customer" | "admin" } | null;
export type OrderForm = { customerId: string; amount: string };

export type ActionResult =
  | { ok: true; orderId: string }
  | { ok: false; code: "UNAUTHORIZED" | "FORBIDDEN" | "VALIDATION_ERROR"; issues?: string[] };

export function createOrderAction(deps: { cache: TagCache; nextId: () => string }) {
  return (session: Session, form: OrderForm): ActionResult => {
    // TODO: 인증 → 권한 → 검증 → 저장 → 태그 무효화 순서로 구현하세요.
    void session;
    void form;
    void deps;
    return { ok: false, code: "UNAUTHORIZED" };
  };
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const routes = ["/", "/orders", "/orders/[id]", "/docs/[...slug]", "/shop/[[...slug]]"];

assert.deepEqual(resolveRoute(routes, "/orders"), { pattern: "/orders", params: {} });
assert.deepEqual(resolveRoute(routes, "/orders/A-1"), { pattern: "/orders/[id]", params: { id: "A-1" } });
assert.deepEqual(resolveRoute(routes, "/docs/a/b"), { pattern: "/docs/[...slug]", params: { slug: ["a", "b"] } });
assert.deepEqual(resolveRoute(routes, "/shop"), { pattern: "/shop/[[...slug]]", params: { slug: undefined } });
assert.deepEqual(resolveRoute(routes, "/shop/a"), { pattern: "/shop/[[...slug]]", params: { slug: ["a"] } });
assert.equal(resolveRoute(routes, "/unknown"), undefined, "일치하지 않으면 undefined 입니다");
assert.deepEqual(
  resolveRoute(["/orders/[id]", "/orders/new"], "/orders/new"),
  { pattern: "/orders/new", params: {} },
  "정적 라우트가 동적 라우트보다 우선합니다",
);

const cache = createTagCache();
cache.set("orders:list", [{ id: "A-1" }], ["orders"]);
cache.set("orders:summary", { total: 1000 }, ["orders"]);
cache.set("customers:C-1", { name: "김민수" }, ["customers"]);
assert.equal(cache.size, 3);
assert.deepEqual(cache.get<Array<{ id: string }>>("orders:list"), [{ id: "A-1" }]);
assert.equal(cache.revalidateTag("orders"), 2, "orders 태그 항목만 삭제해야 합니다");
assert.equal(cache.size, 1, "customers 캐시는 남아야 합니다");
assert.equal(cache.get("orders:list"), undefined);

const actionCache = createTagCache();
let sequence = 0;
const action = createOrderAction({ cache: actionCache, nextId: () => `A-${++sequence}` });
const customer: Session = { userId: "C-01", role: "customer" };

assert.deepEqual(action(null, { customerId: "C-01", amount: "1000" }), { ok: false, code: "UNAUTHORIZED" });
assert.deepEqual(action(customer, { customerId: "C-02", amount: "1000" }), { ok: false, code: "FORBIDDEN" });

const invalid = action(customer, { customerId: "C-01", amount: "-1" });
assert.equal(invalid.ok, false, "음수 금액은 거부해야 합니다");
if (!invalid.ok) {
  assert.equal(invalid.code, "VALIDATION_ERROR");
  assert.ok(invalid.issues?.some((issue) => issue.includes("amount")), "amount 오류 경로가 있어야 합니다");
}

actionCache.set("orders:list", [{ id: "A-0" }], ["orders"]);
const success = action(customer, { customerId: "C-01", amount: "36000" });
assert.deepEqual(success, { ok: true, orderId: "A-1" }, "성공 시 주문 ID 를 돌려줘야 합니다");
assert.deepEqual(actionCache.get("order:A-1"), { id: "A-1", customerId: "C-01", amount: 36000 });
assert.equal(actionCache.get("orders:list"), undefined, "성공 후 orders 태그가 무효화되어야 합니다");

const adminAction = createOrderAction({ cache: actionCache, nextId: () => "A-9" });
const admin: Session = { userId: "U-1", role: "admin" };
assert.equal(adminAction(admin, { customerId: "C-99", amount: "500" }).ok, true, "admin 은 다른 고객 주문을 만들 수 있습니다");

console.log("✅ 모든 테스트 통과!");
