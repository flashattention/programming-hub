// typeof: 값에서 타입을 끌어내고, 인덱스 접근으로 그 안의 타입을 꺼내기
export {};

const settings = {
  currency: "KRW",
  locale: "ko-KR",
  vatRate: 0.1,
  features: { coupons: true, reviews: false },
} as const;

// typeof 는 "값의 타입"을 묻는 타입 연산자입니다. as const 덕분에 문자열이 리터럴로 남습니다.
type Settings = typeof settings;
type Currency = Settings["currency"]; // "KRW"
type CouponEnabled = Settings["features"]["coupons"]; // true
const currency: Currency = "KRW";
const coupons: CouponEnabled = true;
console.log("통화:", currency, "쿠폰 기능:", coupons);

// keyof typeof 조합: 런타임 객체의 키를 타입으로 만들고, 그 키로 값 타입을 찾습니다.
type SettingKey = keyof typeof settings;
function readSetting<K extends SettingKey>(key: K): Settings[K] {
  return settings[key];
}
const locale = readSetting("locale"); // "ko-KR"
const rate = readSetting("vatRate"); // 0.1
console.log("locale:", locale, "vatRate:", rate);

// @ts-expect-error — apiKey 는 settings 의 키가 아닙니다
readSetting("apiKey");

type Order = {
  id: string;
  amount: number;
  status: "paid" | "shipped";
  note?: string;
};

// 인덱스 접근 타입 T[K] 로 프로퍼티 타입을 꺼냅니다.
type OrderStatus = Order["status"]; // "paid" | "shipped"
type OrderNote = Order["note"]; // string | undefined
type OrderId = Order["id"]; // string
const status: OrderStatus = "paid";
const note: OrderNote = undefined;
console.log("상태:", status, "메모:", note);

// 키의 유니온으로 접근하면 값 타입의 유니온이 됩니다.
type SelectedKey = "id" | "amount";
type SelectedValue = Order[SelectedKey]; // string | number
const selected: SelectedValue = 36000;
console.log("선택 값:", selected);

// 배열 타입에 [number] 를 쓰면 요소 타입입니다.
type OrderList = Order[];
type OrderElement = OrderList[number];
const order: OrderElement = { id: "A-1001", amount: 36000, status: "paid" };
console.log("주문 요소:", order.id, order.amount);

// 튜플은 각 인덱스의 타입을 정확히 꺼낼 수 있습니다.
type Pair = [orderId: string, amount: number];
type PairFirst = Pair[0]; // string
type PairSecond = Pair[1]; // number
const pair: Pair = ["A-1001", 36000];
const pairFirst: PairFirst = pair[0];
const pairSecond: PairSecond = pair[1];
console.log("튜플:", pairFirst, pairSecond);

// 제네릭 함수에서 T[K] 를 반환 타입으로 쓰면 키에 따라 결과 타입이 달라집니다.
function getField<T, K extends keyof T>(object: T, key: K): T[K] {
  return object[key];
}
const amount = getField(order, "amount"); // number
const id = getField(order, "id"); // string
console.log("getField:", id, amount);

// @ts-expect-error — 없는 키는 컴파일 오류입니다
getField(order, "total");

// typeof 로 클래스의 생성자 타입을 얻고 InstanceType 으로 인스턴스 타입을 꺼낼 수 있습니다.
class Invoice {
  constructor(readonly id: string, readonly total: number) {}
}
type InvoiceConstructor = typeof Invoice;
type InvoiceInstance = InstanceType<InvoiceConstructor>;
const invoice: InvoiceInstance = new Invoice("INV-1", 59000);
console.log("인스턴스 타입:", invoice.id, invoice.total);
