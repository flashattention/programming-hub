// Hono 의 hc 클라이언트로 서버 타입을 그대로 추론해 끝에서 끝까지 테스트합니다.
//
// 같은 프로세스에서 app.request 를 fetch 로 주입하므로 네트워크가 필요 없습니다.
// 실제 배포에서는 baseUrl 만 바꾸면 같은 클라이언트 코드가 동작합니다.
import { hc } from "hono/client";
import assert from "node:assert/strict";
import { createOrderApp, type AppType, type ErrorBody, type Order } from "./02_hono_api";

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

const app = createOrderApp();
const client = hc<AppType>("http://localhost", { fetch: app.request });

const created = await client.orders.$post({ json: { customerId: "cust_7", amount: 25000 } });
console.log("POST /orders:", created.status);
assert.equal(created.status, 201);

const order = (await created.json()) as Order;
const _t1 = null as unknown as Expect<Equal<typeof order.amount, number>>;
assert.equal(order.customerId, "cust_7");
assert.equal(order.status, "pending");

const fetched = await client.orders[":id"].$get({ param: { id: order.id } });
console.log("GET /orders/:id:", fetched.status);
assert.equal(fetched.status, 200);
const fetchedBody = (await fetched.json()) as Order;
assert.equal(fetchedBody.id, order.id);

const paid = await client.orders[":id"].pay.$post({ param: { id: order.id } });
console.log("POST /orders/:id/pay:", paid.status);
assert.equal(paid.status, 200);

const conflict = await client.orders[":id"].pay.$post({ param: { id: order.id } });
const conflictBody = (await conflict.json()) as ErrorBody;
console.log("중복 결제:", conflict.status, conflictBody);
assert.equal(conflict.status, 409);
assert.equal(conflictBody.error.code, "CONFLICT");

const invalid = await client.orders.$post({ json: { customerId: "", amount: -1 } });
const invalidBody = (await invalid.json()) as ErrorBody;
console.log("검증 실패:", invalid.status, invalidBody);
assert.equal(invalid.status, 400);
assert.equal(invalidBody.error.code, "VALIDATION_ERROR");
assert.ok(invalidBody.error.details?.some((detail) => detail.startsWith("amount:")));

const missing = await client.orders[":id"].$get({ param: { id: "ord_missing" } });
console.log("없는 주문:", missing.status);
assert.equal(missing.status, 404);

const list = await client.orders.$get({ query: { status: "paid" } });
const listBody = (await list.json()) as { items: Order[] };
console.log("paid 개수:", listBody.items.length);
assert.equal(listBody.items.length, 1);

// 클라이언트는 서버 스키마에서 추론한 입력 타입을 알고 있습니다.
// @ts-expect-error amount 가 빠진 요청은 타입 오류입니다
await client.orders.$post({ json: { customerId: "cust_8" } });

void _t1;
console.log("✅ 모든 테스트 통과!");
