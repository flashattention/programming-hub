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

function matchOne(pattern: string, pathname: string): RouteMatch {
  const patternParts = pattern.split("/").filter(Boolean);
  const pathParts = pathname.split("/").filter(Boolean);
  const params: Record<string, string | string[] | undefined> = {};

  for (let index = 0; index < patternParts.length; index += 1) {
    const part = patternParts[index] as string;

    const optional = part.match(/^\[\[\.\.\.(.+)\]\]$/);
    if (optional) {
      const rest = pathParts.slice(index);
      params[optional[1] as string] = rest.length > 0 ? rest : undefined;
      return { pattern, params };
    }

    const catchAll = part.match(/^\[\.\.\.(.+)\]$/);
    if (catchAll) {
      const rest = pathParts.slice(index);
      if (rest.length === 0) return undefined;
      params[catchAll[1] as string] = rest;
      return { pattern, params };
    }

    const dynamic = part.match(/^\[(.+)\]$/);
    if (dynamic) {
      const value = pathParts[index];
      if (value === undefined) return undefined;
      params[dynamic[1] as string] = value;
      continue;
    }

    if (part !== pathParts[index]) return undefined;
  }

  return patternParts.length === pathParts.length ? { pattern, params } : undefined;
}

function specificity(pattern: string): number {
  return pattern
    .split("/")
    .filter(Boolean)
    .reduce((sum, part) => {
      if (part.startsWith("[[...")) return sum + 1;
      if (part.startsWith("[...")) return sum + 2;
      if (part.startsWith("[")) return sum + 3;
      return sum + 4;
    }, 0);
}

export function resolveRoute(routes: string[], pathname: string): RouteMatch {
  const sorted = [...routes].sort((a, b) => specificity(b) - specificity(a));
  for (const pattern of sorted) {
    const match = matchOne(pattern, pathname);
    if (match) return match;
  }
  return undefined;
}

export type TagCache = {
  set(key: string, value: unknown, tags: string[]): void;
  get<T>(key: string): T | undefined;
  revalidateTag(tag: string): number;
  readonly size: number;
};

export function createTagCache(): TagCache {
  const entries = new Map<string, { value: unknown; tags: string[] }>();
  return {
    set(key, value, tags) {
      entries.set(key, { value, tags });
    },
    get<T>(key: string): T | undefined {
      return entries.get(key)?.value as T | undefined;
    },
    revalidateTag(tag) {
      let removed = 0;
      for (const [key, entry] of entries) {
        if (entry.tags.includes(tag)) {
          entries.delete(key);
          removed += 1;
        }
      }
      return removed;
    },
    get size() {
      return entries.size;
    },
  };
}

export type Session = { userId: string; role: "customer" | "admin" } | null;
export type OrderForm = { customerId: string; amount: string };

export type ActionResult =
  | { ok: true; orderId: string }
  | { ok: false; code: "UNAUTHORIZED" | "FORBIDDEN" | "VALIDATION_ERROR"; issues?: string[] };

const CreateOrderSchema = z.object({
  customerId: z.string().min(1),
  amount: z.coerce.number().int().positive(),
});

export function createOrderAction(deps: { cache: TagCache; nextId: () => string }) {
  return (session: Session, form: OrderForm): ActionResult => {
    if (!session) return { ok: false, code: "UNAUTHORIZED" };
    if (session.role === "customer" && form.customerId !== session.userId) {
      return { ok: false, code: "FORBIDDEN" };
    }

    const parsed = CreateOrderSchema.safeParse(form);
    if (!parsed.success) {
      return {
        ok: false,
        code: "VALIDATION_ERROR",
        issues: parsed.error.issues.map((issue) => `${issue.path.join(".")}: ${issue.message}`),
      };
    }

    const orderId = deps.nextId();
    deps.cache.set(
      `order:${orderId}`,
      { id: orderId, customerId: parsed.data.customerId, amount: parsed.data.amount },
      [`order:${orderId}`],
    );
    deps.cache.revalidateTag("orders");

    return { ok: true, orderId };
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
