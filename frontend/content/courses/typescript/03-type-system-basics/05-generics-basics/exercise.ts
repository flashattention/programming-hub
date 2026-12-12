// 실습: any 로 된 유틸리티를 제네릭으로
//
// 아래 함수·타입·클래스는 모두 any 로 되어 있어 타입 정보를 잃습니다.
// 제네릭으로 바꿔서, 들어간 타입이 그대로 나오게 만드세요. (동작도 함께 완성합니다)
//
// 1. last(items)       — 배열의 마지막 요소. 빈 배열이면 undefined.
//                        last([3, 1, 4]) 의 타입은 number | undefined 여야 합니다.
// 2. indexById(items)  — id 를 키로 하는 Map. 요소는 id: string 을 가져야 하고(제약),
//                        indexById(products) 의 타입은 Map<string, Product> 여야 합니다.
// 3. pluck(items, key) — 각 요소에서 key 의 값을 모은 배열.
//                        pluck(products, "price") 는 number[], 없는 키는 타입 오류여야 합니다.
//                        (힌트: <T, K extends keyof T>, 반환 타입 T[K][])
// 4. ApiResult<T, E = string> — { ok: true; data: T } | { ok: false; error: E } 판별 유니온.
//    ok(data)  → { ok: true, data }   (반환 타입 { ok: true; data: T })
//    fail(err) → { ok: false, error } (반환 타입 { ok: false; error: E })
// 5. Queue<T> — 먼저 넣은 것이 먼저 나오는(FIFO) 큐.
//    enqueue(item: T), dequeue(): T | undefined, peek(): T | undefined (꺼내지 않고 보기), size

import assert from "node:assert/strict";

type Order = { id: string; amount: number };
type Product = { id: string; name: string; price: number };
type Job = { id: string; retries: number };

function last(items: readonly any[]): any {
  // TODO: <T> 를 선언하고 마지막 요소를 돌려주세요.
  return items[0];
}

function indexById(items: readonly any[]): Map<string, any> {
  // TODO: <T extends { id: string }> 로 바꾸고 Map 을 채우세요.
  return new Map();
}

function pluck(items: readonly any[], key: string): any[] {
  // TODO: <T, K extends keyof T> 로 바꾸세요.
  return items.map((item) => item[key]);
}

// TODO: 판별 유니온으로 바꾸세요.
type ApiResult<T, E = string> = { ok: boolean; data?: T; error?: E };

function ok(data: any): any {
  // TODO: <T> 와 반환 타입 { ok: true; data: T }
  return { ok: true, data };
}

function fail(error: any): any {
  // TODO: <E> 와 반환 타입 { ok: false; error: E }
  return { ok: false, error };
}

class Queue<T> {
  #items: any[] = []; // TODO: T[]

  enqueue(item: any): void {
    // TODO: 매개변수 타입을 T 로
    this.#items.push(item);
  }
  dequeue(): any {
    // TODO: 먼저 넣은 것부터 꺼내세요 (반환 타입 T | undefined)
    return this.#items.pop();
  }
  peek(): any {
    // TODO: 다음에 나올 요소를 꺼내지 않고 돌려주세요
    return undefined;
  }
  get size(): number {
    return this.#items.length;
  }
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends (<T>() => T extends Y ? 1 : 2) ? true : false;
type Expect<T extends true> = T;

const orders: Order[] = [
  { id: "A-1001", amount: 36000 },
  { id: "A-1002", amount: 8500 },
  { id: "A-1003", amount: 129000 },
];
const products: Product[] = [
  { id: "P-1", name: "무선 키보드", price: 59000 },
  { id: "P-2", name: "27인치 모니터", price: 289000 },
];

// 1. last
const lastNumber = last([3, 1, 4]);
const lastOrder = last(orders);
type _t1 = Expect<Equal<typeof lastNumber, number | undefined>>; // last 는 <T>(items: readonly T[]) => T | undefined 여야 합니다
type _t2 = Expect<Equal<typeof lastOrder, Order | undefined>>;
assert.equal(lastNumber, 4, "last([3, 1, 4]) 는 4 입니다");
assert.equal(lastOrder?.id, "A-1003", "last(orders) 는 마지막 주문입니다");
assert.equal(last([]), undefined, "빈 배열이면 undefined 입니다");

// 2. indexById
const byId = indexById(products);
type _t3 = Expect<Equal<typeof byId, Map<string, Product>>>; // 요소 타입이 보존되어야 합니다
assert.equal(byId.get("P-2")?.name, "27인치 모니터", "id 로 상품을 찾을 수 있어야 합니다");
assert.equal(byId.size, 2, "상품 수만큼 항목이 있어야 합니다");
assert.equal(indexById(orders).get("A-1002")?.amount, 8500, "주문 목록에도 쓸 수 있어야 합니다");
// @ts-expect-error — id 가 없는 요소는 제약(T extends { id: string })에 걸려야 합니다
indexById([{ name: "키보드" }]);

// 3. pluck
const prices = pluck(products, "price");
const ids = pluck(orders, "id");
type _t4 = Expect<Equal<typeof prices, number[]>>; // 반환 타입은 T[K][] 입니다
type _t5 = Expect<Equal<typeof ids, string[]>>;
assert.deepEqual(prices, [59000, 289000], "pluck(products, \"price\") 는 가격 배열입니다");
assert.deepEqual(ids, ["A-1001", "A-1002", "A-1003"], "pluck(orders, \"id\") 는 주문 번호 배열입니다");
// @ts-expect-error — 없는 키("prise")는 타입 오류여야 합니다 (K extends keyof T)
pluck(products, "prise");

// 4. ApiResult, ok, fail
type _t6 = Expect<Equal<ApiResult<Order>, { ok: true; data: Order } | { ok: false; error: string }>>;
type _t7 = Expect<Equal<ApiResult<number, { code: number }>, { ok: true; data: number } | { ok: false; error: { code: number } }>>;
const success = ok(orders[0]!);
const failure = fail({ code: 404 });
type _t8 = Expect<Equal<typeof success, { ok: true; data: Order }>>;
type _t9 = Expect<Equal<typeof failure, { ok: false; error: { code: number } }>>;
function summarize(result: ApiResult<Order>): string {
  return result.ok ? `주문 ${result.data.id}` : `오류: ${result.error}`; // 판별 유니온이어야 내로잉됩니다
}
assert.deepEqual(success, { ok: true, data: { id: "A-1001", amount: 36000 } }, "ok(data) 는 { ok: true, data } 입니다");
assert.deepEqual(failure, { ok: false, error: { code: 404 } }, "fail(error) 는 { ok: false, error } 입니다");
assert.equal(summarize(ok(orders[1]!)), "주문 A-1002");
assert.equal(summarize(fail("시간 초과")), "오류: 시간 초과");

// 5. Queue
const jobs = new Queue<Job>();
const peeked = jobs.peek();
type _t10 = Expect<Equal<typeof peeked, Job | undefined>>;
type _t11 = Expect<Equal<ReturnType<Queue<Job>["dequeue"]>, Job | undefined>>;
const _badEnqueue = () =>
  // @ts-expect-error — Queue<Job> 에는 Job 만 넣을 수 있어야 합니다
  jobs.enqueue("send-mail");
assert.equal(jobs.size, 0, "새 큐의 size 는 0 입니다");
jobs.enqueue({ id: "send-mail", retries: 0 });
jobs.enqueue({ id: "resize-image", retries: 1 });
jobs.enqueue({ id: "sync-stock", retries: 0 });
assert.equal(jobs.size, 3, "세 개를 넣었으면 size 는 3 입니다");
assert.equal(jobs.peek()?.id, "send-mail", "peek 은 다음에 나올(먼저 넣은) 요소를 돌려줍니다");
assert.equal(jobs.size, 3, "peek 은 요소를 꺼내지 않아야 합니다");
assert.equal(jobs.dequeue()?.id, "send-mail", "먼저 넣은 것이 먼저 나와야 합니다 (FIFO)");
assert.equal(jobs.dequeue()?.id, "resize-image", "두 번째로 넣은 것이 두 번째로 나와야 합니다");
assert.equal(jobs.size, 1, "두 번 꺼냈으면 size 는 1 입니다");
assert.equal(new Queue<number>().dequeue(), undefined, "빈 큐에서 꺼내면 undefined 입니다");

console.log("✅ 모든 테스트 통과!");
