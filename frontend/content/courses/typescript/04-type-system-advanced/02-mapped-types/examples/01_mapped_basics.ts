// 매핑된 타입의 기본형: 키를 순회하며 프로퍼티를 바꾸기
export {};

type Order = {
  id: string;
  amount: number;
  note?: string;
  readonly createdAt: string;
};

type MyPartial<T> = { [K in keyof T]?: T[K] };
type MyRequired<T> = { [K in keyof T]-?: T[K] };
type MyReadonly<T> = { readonly [K in keyof T]: T[K] };
type MyMutable<T> = { -readonly [K in keyof T]: T[K] };

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type _t1 = Expect<Equal<MyPartial<Order>, { id?: string; amount?: number; note?: string; readonly createdAt?: string }>>;
type _t2 = Expect<Equal<MyRequired<Order>, { id: string; amount: number; note: string; readonly createdAt: string }>>;
type _t3 = Expect<Equal<MyReadonly<Order>, { readonly id: string; readonly amount: number; readonly note?: string; readonly createdAt: string }>>;
type _t4 = Expect<Equal<MyMutable<Order>, { id: string; amount: number; note?: string; createdAt: string }>>;

const order: Order = { id: "A-1001", amount: 36000, createdAt: "2026-12-01T09:00:00Z" };
const draft: MyPartial<Order> = { amount: 41000 };
const readonlyOrder: MyReadonly<Order> = order;
// @ts-expect-error — MyReadonly 로 만든 복사본은 수정할 수 없습니다
readonlyOrder.amount = 1;
console.log("원본:", order, "수정본:", draft);

// -? 는 선택성을 제거할 뿐 아니라 값 타입에서 undefined 도 제거합니다.
const complete: MyRequired<Order> = {
  id: "A-1001",
  amount: 36000,
  note: "문 앞에 두세요",
  createdAt: "2026-12-01T09:00:00Z",
};
console.log("필수 필드가 모두 찬 주문:", complete.note);

// 동형(homomorphic) 매핑은 유니온에 분배됩니다.
type Boxed<T> = { [K in keyof T]: { value: T[K] } };
type BoxedUnion = Boxed<{ a: string } | { b: number }>;
type _t5 = Expect<Equal<BoxedUnion, { a: { value: string } } | { b: { value: number } }>>;

// 동형 매핑은 배열과 튜플의 구조도 보존합니다.
type Wrapped<T> = { [K in keyof T]: T[K] };
type _t6 = Expect<Equal<Wrapped<string[]>, string[]>>;
type _t7 = Expect<Equal<Wrapped<[string, number]>, [string, number]>>;

// 키를 직접 나열하면 동형이 아니므로 원본의 선택성·readonly 가 자동으로 보존되지 않습니다.
type LooseCopy<T extends { id: string; amount: number }> = { [K in "id" | "amount"]: T[K] };
type Loose = LooseCopy<Order>;
const loose: Loose = { id: "A-1001", amount: 36000 };
console.log("키를 고정한 매핑:", loose);

// 매핑 결과를 실제로 조립하는 함수에도 같은 타입을 씁니다.
function toSummary(orderValue: Order): MyReadonly<Pick<Order, "id" | "amount">> {
  return { id: orderValue.id, amount: orderValue.amount };
}
console.log("요약:", toSummary(order));

// Partial 은 중첩 객체까지 깊게 만들지 않습니다.
type Nested = { customer: { id: string; name: string }; total: number };
const shallow: MyPartial<Nested> = { total: 1000 };
// @ts-expect-error — customer 는 여전히 id 와 name 이 모두 필요합니다
const badNested: MyPartial<Nested> = { customer: { id: "C-1" } };
void badNested;
console.log("얕은 Partial:", shallow);
