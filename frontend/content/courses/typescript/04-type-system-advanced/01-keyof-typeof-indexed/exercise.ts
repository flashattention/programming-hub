// 실습: keyof·typeof·인덱스 접근 타입
//
// 아래 다섯 가지를 완성하세요.
//
// 1. get(object, key)
//    객체와 키를 받아 그 키의 값을 돌려줍니다. 반환 타입은 T[K] 여야 합니다.
//    get(order, "amount") 의 타입은 number, get(order, "id") 는 string 입니다.
//
// 2. values(object)
//    객체의 값만 모은 배열을 돌려줍니다. 반환 타입은 T[keyof T][] 입니다.
//
// 3. type ValueOf<T>
//    T 의 값 타입 유니온입니다. ValueOf<{ id: string; amount: number }> 는 string | number.
//
// 4. type ElementOf<T>
//    배열(또는 readonly 배열)의 요소 타입입니다. ElementOf<Order[]> 는 Order.
//    힌트: T extends readonly unknown[] 로 제한하고 T[number] 를 쓰세요.
//
// 5. readSetting(key)
//    아래 settings 의 키만 받고, 그 키의 값 타입을 정확히 돌려줍니다.
//    readSetting("currency") 의 타입은 "KRW" 여야 합니다.

import assert from "node:assert/strict";

type Order = {
  id: string;
  customerId: string;
  amount: number;
  status: "paid" | "shipped";
  note?: string;
};

const settings = {
  currency: "KRW",
  locale: "ko-KR",
  vatRate: 0.1,
  features: { coupons: true, reviews: false },
} as const;

function get<T, K extends keyof T>(object: T, key: K): any {
  // TODO: 반환 타입을 T[K] 로 바꾸고 object[key] 를 돌려주세요.
  return undefined;
}

function values<T extends object>(object: T): any[] {
  // TODO: Object.values(object) 를 T[keyof T][] 로 돌려주세요.
  return [];
}

// TODO: T[keyof T] 로 바꾸세요.
type ValueOf<T> = any;

// TODO: T extends readonly unknown[] ? T[number] : never 로 바꾸세요.
type ElementOf<T> = any;

function readSetting<K extends keyof typeof settings>(key: K): unknown {
  // TODO: 반환 타입을 (typeof settings)[K] 로 바꾸고 settings[key] 를 돌려주세요.
  return undefined;
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type _t1 = Expect<Equal<ValueOf<{ id: string; amount: number; note?: string }>, string | number | undefined>>;
type _t2 = Expect<Equal<ElementOf<Order[]>, Order>>;
type _t3 = Expect<Equal<ElementOf<readonly ["paid", "shipped"]>, "paid" | "shipped">>;

const orders: Order[] = [
  { id: "A-1001", customerId: "C-01", amount: 36000, status: "paid" },
  { id: "A-1002", customerId: "C-02", amount: 8500, status: "shipped", note: "문 앞" },
];

const orderId = get(orders[0]!, "id");
const orderAmount = get(orders[0]!, "amount");
const orderNote = get(orders[1]!, "note");
type _t4 = Expect<Equal<typeof orderId, string>>;
type _t5 = Expect<Equal<typeof orderAmount, number>>;
type _t6 = Expect<Equal<typeof orderNote, string | undefined>>;

const orderValues = values(orders[1]!);
type _t7 = Expect<Equal<(typeof orderValues)[number], string | number | undefined>>;

const currency = readSetting("currency");
const rate = readSetting("vatRate");
type _t8 = Expect<Equal<typeof currency, "KRW">>;
type _t9 = Expect<Equal<typeof rate, 0.1>>;
const features = readSetting("features");
type _t10 = Expect<Equal<typeof features, { readonly coupons: true; readonly reviews: false }>>;

assert.equal(orderId, "A-1001", "get(order, \"id\") 는 주문 번호를 돌려줘야 합니다");
assert.equal(orderAmount, 36000, "get(order, \"amount\") 는 금액을 돌려줘야 합니다");
assert.equal(orderNote, "문 앞", "선택적 프로퍼티도 키로 읽을 수 있어야 합니다");
assert.deepEqual(orderValues, ["A-1002", "C-02", 8500, "shipped", "문 앞"], "values 는 객체의 값만 모아야 합니다");
assert.equal(currency, "KRW", "readSetting(\"currency\") 는 \"KRW\" 입니다");
assert.equal(rate, 0.1, "readSetting(\"vatRate\") 는 0.1 입니다");
assert.equal(readSetting("features").coupons, true, "중첩 객체도 그대로 돌려줘야 합니다");

// @ts-expect-error — 없는 키는 거부되어야 합니다
get(orders[0]!, "total");
// @ts-expect-error — settings 에 없는 키는 거부되어야 합니다
readSetting("apiKey");

console.log("✅ 모든 테스트 통과!");
