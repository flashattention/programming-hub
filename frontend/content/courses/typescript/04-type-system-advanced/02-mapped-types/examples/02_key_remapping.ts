// 키 리매핑(as): 키 이름을 바꾸고, 조건에 맞지 않는 키는 never 로 제외하기
export {};

type Order = {
  id: string;
  amount: number;
  note?: string;
  readonly createdAt: string;
};

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type Getters<T> = {
  [K in keyof T as `get${Capitalize<string & K>}`]-?: () => T[K];
};

type Setters<T> = {
  [K in keyof T as `set${Capitalize<string & K>}`]: (value: T[K]) => void;
};

type EventHandlers<T> = {
  [K in keyof T as `on${Capitalize<string & K>}`]: (payload: T[K]) => void;
};

type PickByValue<T, V> = {
  [K in keyof T as T[K] extends V ? K : never]: T[K];
};

type OmitByValue<T, V> = {
  [K in keyof T as T[K] extends V ? never : K]: T[K];
};

type Prefixed<T, P extends string> = {
  [K in keyof T as `${P}${string & K}`]: T[K];
};

type _t1 = Expect<
  Equal<
    Getters<{ id: string; amount: number }>,
    { getId: () => string; getAmount: () => number }
  >
>;
type _t2 = Expect<
  Equal<
    EventHandlers<{ created: { id: string }; shipped: { id: string } }>,
    { onCreated: (payload: { id: string }) => void; onShipped: (payload: { id: string }) => void }
  >
>;
type _t3 = Expect<Equal<PickByValue<Order, number>, { amount: number }>>;
type _t4 = Expect<
  Equal<
    OmitByValue<Order, number>,
    { id: string; note?: string; readonly createdAt: string }
  >
>;
type _t5 = Expect<Equal<Prefixed<{ id: string; amount: number }, "order_">, { order_id: string; order_amount: number }>>;

const order: Order = {
  id: "A-1001",
  amount: 36000,
  note: "문 앞",
  createdAt: "2026-12-01T09:00:00Z",
};

const getters: Getters<Order> = {
  getId: () => order.id,
  getAmount: () => order.amount,
  getNote: () => order.note,
  getCreatedAt: () => order.createdAt,
};
console.log("게터:", getters.getId(), getters.getAmount());

const callMissingGetter = () => {
  // @ts-expect-error — getTotal 은 Order 의 키에서 만들어지지 않습니다
  getters.getTotal();
};
void callMissingGetter;

const handlers: EventHandlers<Pick<Order, "id" | "amount">> = {
  onId: (payload) => console.log("id 이벤트:", payload),
  onAmount: (payload) => console.log("amount 이벤트:", payload),
};
handlers.onAmount(36000);

const numeric: PickByValue<Order, number> = { amount: 36000 };
const nonNumeric: OmitByValue<Order, number> = {
  id: "A-1001",
  note: "문 앞",
  createdAt: "2026-12-01T09:00:00Z",
};
console.log("숫자 필드만:", numeric, "나머지:", nonNumeric);

// 키 리매핑으로 API 응답의 snake_case 필드를 만들 수도 있습니다.
type ApiOrder = Prefixed<Pick<Order, "id" | "amount">, "order_">;
const apiResponse: ApiOrder = { order_id: "A-1001", order_amount: 36000 };
console.log("API 응답:", apiResponse);

// 값 타입 조건으로 키를 제외할 때는 never 가 필터 역할을 합니다.
type _t6 = Expect<Equal<keyof PickByValue<Order, string>, "id" | "createdAt">>;
const idsOnly: PickByValue<Order, string> = {
  id: "A-1001",
  createdAt: "2026-12-01T09:00:00Z",
};
console.log("문자열 필드만:", idsOnly);
