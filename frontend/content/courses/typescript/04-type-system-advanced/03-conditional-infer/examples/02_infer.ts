// infer: 타입 안에서 패턴을 맞추고 일부를 변수로 꺼내기
export {};

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type MyReturnType<T> = T extends (...args: any[]) => infer R ? R : never;
type MyParameters<T> = T extends (...args: infer P) => unknown ? P : never;
type MyAwaited<T> = T extends PromiseLike<infer U> ? MyAwaited<U> : T;
type Head<T extends readonly unknown[]> = T extends readonly [infer H, ...unknown[]] ? H : never;
type Tail<T extends readonly unknown[]> = T extends readonly [unknown, ...infer R] ? R : never;
type Last<T extends readonly unknown[]> = T extends readonly [...unknown[], infer L] ? L : never;
type ElementOf<T> = T extends readonly (infer U)[] ? U : never;
type ConstructorParameters<T> = T extends abstract new (...args: infer P) => unknown ? P : never;
type Instance<T> = T extends abstract new (...args: any[]) => infer I ? I : never;

function createOrder(customerId: string, amount: number) {
  return { id: "A-1001", customerId, amount, status: "paid" as const };
}

async function loadOrder(): Promise<{ id: string; amount: number }> {
  return { id: "A-1001", amount: 36000 };
}

class Invoice {
  constructor(readonly id: string, readonly total: number) {}
}

type CreatedOrder = MyReturnType<typeof createOrder>;
type CreateArgs = MyParameters<typeof createOrder>;
type LoadedOrder = MyAwaited<ReturnType<typeof loadOrder>>;
type Pair = [orderId: string, amount: number];
type PairHead = Head<Pair>;
type PairTail = Tail<Pair>;
type PairLast = Last<Pair>;
type NumberElement = ElementOf<number[]>;
type InvoiceArgs = ConstructorParameters<typeof Invoice>;
type InvoiceInstance = Instance<typeof Invoice>;

type _t1 = Expect<Equal<CreatedOrder, { id: string; customerId: string; amount: number; status: "paid" }>>;
type _t2 = Expect<Equal<CreateArgs, [customerId: string, amount: number]>>;
type _t3 = Expect<Equal<LoadedOrder, { id: string; amount: number }>>;
type _t4 = Expect<Equal<PairHead, string>>;
type _t5 = Expect<Equal<PairTail, [amount: number]>>;
type _t6 = Expect<Equal<PairLast, number>>;
type _t7 = Expect<Equal<NumberElement, number>>;
type _t8 = Expect<Equal<InvoiceArgs, [id: string, total: number]>>;
type _t9 = Expect<Equal<InvoiceInstance, Invoice>>;
type _t10 = Expect<Equal<MyAwaited<Promise<Promise<number>>>, number>>;

const order = createOrder("C-01", 36000);
console.log("생성된 주문:", order);

const loaded = await loadOrder();
const loadedTyped: LoadedOrder = loaded;
console.log("불러온 주문:", loadedTyped);

const invoice = new Invoice("INV-1", 59000);
console.log("인스턴스:", invoice);

// infer 는 함수 매개변수 위치에서도 동작합니다. 매개변수는 반공변 위치라
// 같은 이름으로 여러 번 infer 하면 교집합이 됩니다.
type UnionToIntersection<U> = (U extends unknown ? (value: U) => void : never) extends (value: infer I) => void ? I : never;
type Combined = UnionToIntersection<{ a: string } | { b: number }>;
type _t11 = Expect<Equal<Combined, { a: string } & { b: number }>>;

// 꺼낸 타입은 실제 값과 함께 쓸 수 있습니다.
const args: CreateArgs = ["C-02", 8500];
const secondOrder = createOrder(...args);
console.log("두 번째 주문:", secondOrder);
