// 실습: 매핑된 타입 직접 구현하기
//
// 아래 타입 여섯 개를 매핑된 타입으로 완성하세요.
//
// 1. MyPartial<T>   — 모든 프로퍼티를 선택적으로
// 2. MyRequired<T>  — 모든 프로퍼티를 필수로 (-? 로 undefined 제거)
// 3. MyReadonly<T>  — 모든 프로퍼티를 readonly 로
// 4. MyMutable<T>   — 모든 readonly 를 제거
// 5. Getters<T>     — 각 키를 get + Capitalize 한 이름의 "값을 돌려주는 함수"로
//                     { id: string } → { getId: () => string }
// 6. PickByValue<T, V> — 값 타입이 V 에 할당 가능한 키만 남기기
//                     (값 조건이 맞지 않는 키는 as ... never 로 제외)

import assert from "node:assert/strict";

type Order = {
  id: string;
  amount: number;
  note?: string;
  readonly createdAt: string;
};

// TODO: { [K in keyof T]?: T[K] }
type MyPartial<T> = any;

// TODO: { [K in keyof T]-?: T[K] }
type MyRequired<T> = any;

// TODO: { readonly [K in keyof T]: T[K] }
type MyReadonly<T> = any;

// TODO: { -readonly [K in keyof T]: T[K] }
type MyMutable<T> = any;

// TODO: 키를 `get${Capitalize<string & K>}` 로 바꾸고 값은 () => T[K] (게터는 항상 있어야 하므로 -?)
type Getters<T> = any;

// TODO: T[K] extends V 인 키만 남기고 나머지는 never
type PickByValue<T, V> = any;

// ---- 자가 채점 (이 아래는 수정하지 마세요)
type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type _t1 = Expect<Equal<MyPartial<Order>, { id?: string; amount?: number; note?: string; readonly createdAt?: string }>>;
type _t2 = Expect<Equal<MyRequired<Order>, { id: string; amount: number; note: string; readonly createdAt: string }>>;
type _t3 = Expect<Equal<MyReadonly<Order>, { readonly id: string; readonly amount: number; readonly note?: string; readonly createdAt: string }>>;
type _t4 = Expect<Equal<MyMutable<Order>, { id: string; amount: number; note?: string; createdAt: string }>>;
type _t5 = Expect<Equal<Getters<{ id: string; amount: number }>, { getId: () => string; getAmount: () => number }>>;
type _t6 = Expect<Equal<PickByValue<Order, number>, { amount: number }>>;
type _t7 = Expect<Equal<keyof PickByValue<Order, string>, "id" | "createdAt">>;

const order: Order = {
  id: "A-1001",
  amount: 36000,
  note: "문 앞",
  createdAt: "2026-12-01T09:00:00Z",
};

const patch: MyPartial<Order> = { amount: 41000 };
assert.equal(patch.amount, 41000, "MyPartial 은 일부 필드만 가진 객체를 허용해야 합니다");
assert.equal(patch.id, undefined, "선택 필드는 생략할 수 있어야 합니다");

const complete: MyRequired<Order> = {
  id: "A-1001",
  amount: 36000,
  note: "문 앞",
  createdAt: "2026-12-01T09:00:00Z",
};
assert.equal(complete.note, "문 앞", "MyRequired 는 note 도 필수로 만들어야 합니다");

const frozen: MyReadonly<Order> = order;
const mutateFrozen = () => {
  // @ts-expect-error — MyReadonly 결과는 수정할 수 없어야 합니다
  frozen.amount = 1;
};
void mutateFrozen;
assert.equal(frozen.amount, 36000, "readonly 는 런타임 값을 바꾸지 않습니다");

const mutable: MyMutable<Order> = { id: "A-1002", amount: 8500, createdAt: "2026-12-02T09:00:00Z" };
mutable.createdAt = "2026-12-03T09:00:00Z";
assert.equal(mutable.createdAt, "2026-12-03T09:00:00Z", "MyMutable 은 readonly 를 제거해야 합니다");

const getters: Getters<Order> = {
  getId: () => order.id,
  getAmount: () => order.amount,
  getNote: () => order.note,
  getCreatedAt: () => order.createdAt,
};
assert.equal(getters.getId(), "A-1001", "getId 는 id 를 돌려줘야 합니다");
assert.equal(getters.getAmount(), 36000, "getAmount 는 amount 를 돌려줘야 합니다");
assert.equal(getters.getNote(), "문 앞", "선택 필드의 게터도 있어야 합니다");

const numbersOnly: PickByValue<Order, number> = { amount: 36000 };
assert.equal(numbersOnly.amount, 36000, "PickByValue<Order, number> 는 amount 만 남깁니다");

// @ts-expect-error — PickByValue<Order, number> 에는 id 가 없습니다
numbersOnly.id;

console.log("✅ 모든 테스트 통과!");
