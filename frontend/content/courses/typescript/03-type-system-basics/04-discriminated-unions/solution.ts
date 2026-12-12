// 실습: 판별 유니온으로 배송 상태 모델링
//
// 아래 Delivery 타입은 선택 필드(?)로 되어 있어 "준비 중인데 송장 번호가 있는" 같은
// 불가능한 상태를 허용합니다. 판별 유니온으로 다시 설계하고 함수 세 개를 완성하세요.
//
// 1. Delivery — status 를 태그로 하는 판별 유니온. 모든 상태에 orderId: string 이 있습니다.
//    - "preparing" : 추가 필드 없음
//    - "shipped"   : trackingNo: string, carrier: string
//    - "delivered" : trackingNo: string, deliveredAt: string
//    - "returned"  : reason: string
//    Shipped, Delivered 는 각 상태 하나만 가리키는 타입입니다. (Extract 를 쓰면 편합니다)
//
// 2. describe(d) — 상태별 문구를 돌려줍니다.
//    preparing → "A-1001: 상품 준비 중"
//    shipped   → "A-1001: CJ대한통운 CJ-5521 배송 중"       (carrier trackingNo)
//    delivered → "A-1001: 2026-12-01 배송 완료"              (deliveredAt)
//    returned  → "A-1001: 반품 (사유: 파손)"                  (reason)
//    switch 의 default 에서 assertNever(d) 를 호출해 exhaustive 검사를 하세요.
//
// 3. markDelivered(d, at) — 발송된 배송만 받아 배송 완료 상태의 "새 객체"를 돌려줍니다.
//    결과에는 orderId, status, trackingNo, deliveredAt 만 있어야 합니다 (carrier 는 빠짐).
//    원래 객체를 고치면 안 됩니다.
//
// 4. trackingNumber(d) — 송장 번호가 있는 상태(shipped, delivered)면 그 번호, 아니면 null.
//    switch 와 assertNever 로 작성하세요.

import assert from "node:assert/strict";

type Delivery =
  | { orderId: string; status: "preparing" }
  | { orderId: string; status: "shipped"; trackingNo: string; carrier: string }
  | { orderId: string; status: "delivered"; trackingNo: string; deliveredAt: string }
  | { orderId: string; status: "returned"; reason: string };
type Shipped = Extract<Delivery, { status: "shipped" }>;
type Delivered = Extract<Delivery, { status: "delivered" }>;

function assertNever(value: never): never {
  throw new Error(`처리하지 않은 상태입니다: ${JSON.stringify(value)}`);
}

function describe(d: Delivery): string {
  switch (d.status) {
    case "preparing":
      return `${d.orderId}: 상품 준비 중`;
    case "shipped":
      return `${d.orderId}: ${d.carrier} ${d.trackingNo} 배송 중`;
    case "delivered":
      return `${d.orderId}: ${d.deliveredAt} 배송 완료`;
    case "returned":
      return `${d.orderId}: 반품 (사유: ${d.reason})`;
    default:
      return assertNever(d);
  }
}

function markDelivered(d: Shipped, at: string): Delivered {
  return { orderId: d.orderId, status: "delivered", trackingNo: d.trackingNo, deliveredAt: at };
}

function trackingNumber(d: Delivery): string | null {
  switch (d.status) {
    case "shipped":
    case "delivered":
      return d.trackingNo;
    case "preparing":
    case "returned":
      return null;
    default:
      return assertNever(d);
  }
}

console.log(describe({ orderId: "A-1001", status: "preparing" }));

// ---- 자가 채점 (이 아래는 수정하지 마세요)
type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends (<T>() => T extends Y ? 1 : 2) ? true : false;
type Expect<T extends true> = T;
type _t1 = Expect<Equal<Delivery["status"], "preparing" | "shipped" | "delivered" | "returned">>;
type _t2 = Expect<Equal<Shipped["status"], "shipped">>; // Shipped 는 발송 상태 하나만 가리켜야 합니다
type _t3 = Expect<Equal<Shipped["trackingNo"], string>>; // 발송 상태의 송장 번호는 반드시 있어야 합니다 (선택 필드 X)
type _t4 = Expect<Equal<Shipped["carrier"], string>>;
type _t5 = Expect<Equal<Delivered["status"], "delivered">>;
type _t6 = Expect<Equal<Delivered["deliveredAt"], string>>;
type _t7 = Expect<Equal<Parameters<typeof markDelivered>[0], Shipped>>;
type _t8 = Expect<Equal<ReturnType<typeof markDelivered>, Delivered>>;

// 불가능한 상태는 타입 오류여야 합니다. (오류가 나지 않으면 @ts-expect-error 가 "사용되지 않음" 오류를 냅니다)
// @ts-expect-error — 준비 중인 배송에 송장 번호가 있으면 안 됩니다
const _bad1: Delivery = { orderId: "X-1", status: "preparing", trackingNo: "CJ-1" };
// @ts-expect-error — 발송 상태에는 trackingNo 와 carrier 가 반드시 있어야 합니다
const _bad2: Delivery = { orderId: "X-2", status: "shipped" };
// @ts-expect-error — 배송 완료 상태에 반품 사유가 있으면 안 됩니다
const _bad3: Delivery = { orderId: "X-3", status: "delivered", trackingNo: "CJ-3", deliveredAt: "2026-12-01", reason: "파손" };
// @ts-expect-error — 준비 중인 배송은 markDelivered 에 넘길 수 없습니다
const _bad4 = () => markDelivered({ orderId: "X-4", status: "preparing" }, "2026-12-01");

const preparing: Delivery = { orderId: "A-1001", status: "preparing" };
const shipped: Shipped = { orderId: "A-1002", status: "shipped", trackingNo: "CJ-5521", carrier: "CJ대한통운" };
const delivered: Delivery = { orderId: "A-1003", status: "delivered", trackingNo: "HJ-7001", deliveredAt: "2026-12-01" };
const returned: Delivery = { orderId: "A-1004", status: "returned", reason: "파손" };

assert.equal(describe(preparing), "A-1001: 상품 준비 중", "preparing 문구가 다릅니다");
assert.equal(describe(shipped), "A-1002: CJ대한통운 CJ-5521 배송 중", "shipped 문구는 '주문번호: 택배사 송장번호 배송 중' 입니다");
assert.equal(describe(delivered), "A-1003: 2026-12-01 배송 완료", "delivered 문구는 '주문번호: 배송일 배송 완료' 입니다");
assert.equal(describe(returned), "A-1004: 반품 (사유: 파손)", "returned 문구는 '주문번호: 반품 (사유: …)' 입니다");
assert.throws(
  () => describe({ orderId: "X-9", status: "lost" } as unknown as Delivery),
  /처리하지 않은 상태/,
  "모르는 상태가 들어오면 default 의 assertNever 가 예외를 던져야 합니다",
);

const before = structuredClone(shipped);
const done = markDelivered(shipped, "2026-12-02");
assert.deepEqual(done, { orderId: "A-1002", status: "delivered", trackingNo: "CJ-5521", deliveredAt: "2026-12-02" }, "markDelivered 결과에는 orderId, status, trackingNo, deliveredAt 만 있어야 합니다");
assert.deepEqual(shipped, before, "markDelivered 는 원래 객체를 고치면 안 됩니다");
assert.notEqual(done as unknown, shipped as unknown, "markDelivered 는 새 객체를 돌려줘야 합니다");
assert.equal(describe(done), "A-1002: 2026-12-02 배송 완료", "markDelivered 결과도 describe 할 수 있어야 합니다");

assert.equal(trackingNumber(preparing), null, "준비 중에는 송장 번호가 없습니다 (null)");
assert.equal(trackingNumber(shipped), "CJ-5521", "발송 상태의 송장 번호를 돌려줘야 합니다");
assert.equal(trackingNumber(delivered), "HJ-7001", "배송 완료 상태의 송장 번호를 돌려줘야 합니다");
assert.equal(trackingNumber(returned), null, "반품 상태에는 송장 번호가 없습니다 (null)");
assert.throws(
  () => trackingNumber({ orderId: "X-9", status: "lost" } as unknown as Delivery),
  /처리하지 않은 상태/,
  "trackingNumber 도 default 에서 assertNever 를 호출해야 합니다",
);

console.log("✅ 모든 테스트 통과!");
