// 객체 유틸리티 타입을 직접 구현하고 내장 타입과 비교하기
export {};

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type Order = {
  id: string;
  customerId: string;
  amount: number;
  status: "paid" | "shipped";
  readonly createdAt: string;
};

type MyPartial<T> = { [K in keyof T]?: T[K] };
type MyRequired<T> = { [K in keyof T]-?: T[K] };
type MyReadonly<T> = { readonly [K in keyof T]: T[K] };
type MyPick<T, K extends keyof T> = { [P in K]: T[P] };
type MyOmit<T, K extends keyof any> = MyPick<T, Exclude<keyof T, K>>;
type MyRecord<K extends keyof any, T> = { [P in K]: T };
type MyExclude<T, U> = T extends U ? never : T;
type MyExtract<T, U> = T extends U ? T : never;
type MyNonNullable<T> = T extends null | undefined ? never : T;

type _t1 = Expect<Equal<MyPartial<Order>, { id?: string; customerId?: string; amount?: number; status?: "paid" | "shipped"; readonly createdAt?: string }>>;
type _t2 = Expect<Equal<MyPick<Order, "id" | "amount">, { id: string; amount: number }>>;
type _t3 = Expect<
  Equal<
    MyOmit<Order, "internalNote">,
    { id: string; customerId: string; amount: number; status: "paid" | "shipped"; readonly createdAt: string }
  >
>;
type _t4 = Expect<Equal<MyRecord<"paid" | "shipped", number>, { paid: number; shipped: number }>>;
type _t5 = Expect<Equal<MyExclude<"a" | "b" | "c", "b">, "a" | "c">>;
type _t6 = Expect<Equal<MyExtract<"a" | "b" | 1, string>, "a" | "b">>;
type _t7 = Expect<Equal<MyNonNullable<string | null | undefined>, string>>;

const order: Order = {
  id: "A-1001",
  customerId: "C-01",
  amount: 36000,
  status: "paid",
  createdAt: "2026-12-01T09:00:00Z",
};

const patch: MyPartial<Order> = { amount: 41000 };
const summary: MyPick<Order, "id" | "status"> = { id: order.id, status: order.status };
const publicOrder: MyOmit<Order, "internalNote"> = order;
const counts: MyRecord<"paid" | "shipped", number> = { paid: 12, shipped: 5 };

console.log("patch:", patch);
console.log("summary:", summary);
console.log("public:", publicOrder.id, "counts:", counts);

// Required 는 선택성과 값의 undefined 를 함께 제거합니다.
type Draft = { id?: string; note?: string };
const full: MyRequired<Draft> = { id: "A-1", note: "" };
console.log("required:", full);

// Omit 은 키를 제거하지만, 원본이 유니온이면 분배되지 않습니다.
type A = { kind: "a"; a: string; shared: string };
type B = { kind: "b"; b: number; shared: string };
type AB = A | B;
type Omitted = MyOmit<AB, "shared">;
// Omitted 는 A | B 가 아니라 kind 와 공통 키만 남은 하나의 객체 타입이 됩니다.
const omitted: Omitted = { kind: "a" };
console.log("유니온 Omit 의 kind:", omitted.kind);

// 유니온 각각에 Omit 을 적용하려면 분배형 헬퍼가 필요합니다.
type DistributiveOmit<T, K extends keyof any> = T extends unknown ? MyOmit<T, K> : never;
type Distributed = DistributiveOmit<AB, "shared">;
const distributed: Distributed = { kind: "b", b: 1 };
console.log("분배 Omit 의 kind:", distributed.kind);

// @ts-expect-error — Omit 으로 제거한 키는 접근할 수 없습니다
publicOrder.internalNote;
