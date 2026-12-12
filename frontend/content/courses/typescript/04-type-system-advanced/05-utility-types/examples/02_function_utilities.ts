// 함수·Promise 유틸리티 타입과 NoInfer
export {};

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type MyReturnType<T> = T extends (...args: any[]) => infer R ? R : never;
type MyParameters<T> = T extends (...args: infer P) => any ? P : never;
type MyConstructorParameters<T> = T extends abstract new (...args: infer P) => any ? P : never;
type MyInstanceType<T> = T extends abstract new (...args: any[]) => infer I ? I : never;
type MyAwaited<T> = T extends PromiseLike<infer U> ? MyAwaited<U> : T;

function createOrder(customerId: string, amount: number) {
  return { id: "A-1001", customerId, amount };
}

class Invoice {
  constructor(readonly id: string, readonly total: number) {}
}

async function loadOrder(): Promise<{ id: string; amount: number }> {
  return { id: "A-1001", amount: 36000 };
}

type Created = MyReturnType<typeof createOrder>;
type CreateArgs = MyParameters<typeof createOrder>;
type InvoiceArgs = MyConstructorParameters<typeof Invoice>;
type InvoiceInstance = MyInstanceType<typeof Invoice>;
type Loaded = MyAwaited<ReturnType<typeof loadOrder>>;

type _t1 = Expect<Equal<Created, { id: string; customerId: string; amount: number }>>;
type _t2 = Expect<Equal<CreateArgs, [customerId: string, amount: number]>>;
type _t3 = Expect<Equal<InvoiceArgs, [id: string, total: number]>>;
type _t4 = Expect<Equal<InvoiceInstance, Invoice>>;
type _t5 = Expect<Equal<Loaded, { id: string; amount: number }>>;
type _t6 = Expect<Equal<MyAwaited<Promise<Promise<number>>>, number>>;

const order = createOrder("C-01", 36000);
const orderTyped: Created = order;
const args: CreateArgs = ["C-02", 8500];
const invoice: InvoiceInstance = new Invoice(...(["INV-1", 59000] as InvoiceArgs));
const loaded = await loadOrder();
const loadedTyped: Loaded = loaded;

console.log("order:", orderTyped);
console.log("args:", args);
console.log("invoice:", invoice.id, invoice.total);
console.log("loaded:", loadedTyped);

// NoInfer: 추론에 쓰이지 않고 검사만 받는 자리를 만듭니다.
function pickOne<T extends string>(allowed: readonly T[], value: NoInfer<T>): T {
  if (!allowed.includes(value)) throw new Error(`허용되지 않은 값: ${value}`);
  return value;
}

const allowed = ["paid", "shipped"] as const;
const status = pickOne(allowed, "paid");
console.log("선택된 상태:", status);

// NoInfer 가 없으면 T 가 "cancelled" 까지 포함해 추론되어 오류가 나지 않습니다.
const badCall = () => {
  // @ts-expect-error — cancelled 는 allowed 에 없습니다
  pickOne(allowed, "cancelled");
};
void badCall;

// Parameters 는 오버로드의 마지막 시그니처를 기준으로 추론합니다.
function format(value: string): string;
function format(value: number): string;
function format(value: string | number): string {
  return String(value);
}
type FormatParams = MyParameters<typeof format>;
type _t7 = Expect<Equal<FormatParams, [value: number]>>;

// ReturnType 은 함수 타입에만 쓸 수 있습니다. 함수 호출 결과에 쓰면 never 가 됩니다.
type NotAFunction = MyReturnType<ReturnType<typeof createOrder>>;
type _t9 = Expect<Equal<NotAFunction, never>>;

// Awaited 는 Promise 가 아닌 값에는 그대로 통과합니다.
type _t8 = Expect<Equal<MyAwaited<string>, string>>;
