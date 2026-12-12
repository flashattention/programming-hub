// 템플릿 리터럴 + 키 리매핑: 이벤트 이름에서 핸들러 이름 만들기
export {};

type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends <T>() => T extends Y ? 1 : 2 ? true : false;
type Expect<T extends true> = T;

type EventMap = {
  created: { orderId: string; amount: number };
  shipped: { orderId: string; trackingNumber: string };
  cancelled: { orderId: string; reason: string };
};

type Handlers<T> = {
  [K in keyof T as `on${Capitalize<string & K>}`]: (payload: T[K]) => void;
};

type Channels<T> = {
  [K in keyof T as `events.${string & K}`]: (payload: T[K]) => void;
};

type AsyncHandlers<T> = {
  [K in keyof T as `handle${Capitalize<string & K>}`]: (payload: T[K]) => Promise<void>;
};

type _t1 = Expect<
  Equal<
    Handlers<{ created: { id: string } }>,
    { onCreated: (payload: { id: string }) => void }
  >
>;
type _t2 = Expect<
  Equal<Channels<{ created: { id: string } }>, { "events.created": (payload: { id: string }) => void }>
>;

const handlers: Handlers<EventMap> = {
  onCreated: (payload) => console.log("생성:", payload.orderId, payload.amount),
  onShipped: (payload) => console.log("배송:", payload.orderId, payload.trackingNumber),
  onCancelled: (payload) => console.log("취소:", payload.orderId, payload.reason),
};
handlers.onCreated({ orderId: "A-1001", amount: 36000 });

const channels: Channels<EventMap> = {
  "events.created": (payload) => console.log("채널 생성:", payload.orderId),
  "events.shipped": (payload) => console.log("채널 배송:", payload.orderId),
  "events.cancelled": (payload) => console.log("채널 취소:", payload.orderId),
};
channels["events.shipped"]({ orderId: "A-1001", trackingNumber: "TRK-1" });

// @ts-expect-error — onPaid 는 EventMap 의 키에서 만들어지지 않습니다
handlers.onPaid;

// 같은 이벤트 맵에서 비동기 핸들러 타입도 파생할 수 있습니다.
const asyncHandlers: AsyncHandlers<Pick<EventMap, "created">> = {
  handleCreated: async (payload) => {
    console.log("비동기 생성:", payload.orderId);
  },
};
await asyncHandlers.handleCreated({ orderId: "A-1002", amount: 8500 });

// 문자열 접두사로 API 필드 이름을 만들고, 매핑된 타입으로 객체 타입을 구성합니다.
type Order = { id: string; amount: number };
type FieldName<K extends string> = `field_${K}`;
type ApiFields<T> = {
  [K in keyof T as FieldName<string & K>]: T[K];
};
type OrderFields = ApiFields<Order>;
const fields: OrderFields = { field_id: "A-1001", field_amount: 36000 };
console.log("API 필드:", fields);

// 템플릿 리터럴 타입은 키의 "모양"을 제한할 때도 씁니다.
type DataAttribute = `data-${string}`;
const attributes: Record<DataAttribute, string> = {
  "data-testid": "order-row",
  "data-status": "paid",
};
console.log("데이터 속성:", attributes["data-testid"]);

// 유니온 조합은 조합 폭발을 일으킬 수 있습니다. 키가 많을수록 타입이 커집니다.
type Region = "kr" | "us" | "jp";
type Currency = "KRW" | "USD" | "JPY";
type PriceKey = `${Region}-${Currency}`;
const priceKey: PriceKey = "kr-KRW";
console.log("가격 키:", priceKey);
