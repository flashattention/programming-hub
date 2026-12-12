// keyof: 객체 타입의 키 이름을 유니온으로 꺼내기
export {};

type Order = {
  id: string;
  customerId: string;
  amount: number;
  status: "paid" | "shipped" | "cancelled";
  note?: string;
};

type OrderKey = keyof Order;
const keys: OrderKey[] = ["id", "customerId", "amount", "status", "note"];
console.log("Order 의 키:", keys.join(", "));

// @ts-expect-error — "total" 은 Order 의 키가 아닙니다
const badKey: OrderKey = "total";
void badKey;

// 선택적 프로퍼티도 키에는 포함됩니다. 값 타입에 undefined 가 붙는 것과는 별개입니다.
type Draft = { id: string; note?: string };
type DraftKey = keyof Draft;
const draftKeys: DraftKey[] = ["id", "note"];
console.log("Draft 의 키:", draftKeys.join(", "));

// 유니온 타입에 keyof 를 적용하면 "공통 키"만 남습니다(교집합).
type OnlineOrder = { id: string; amount: number; courier: string };
type StoreOrder = { id: string; amount: number; storeId: string };
type AnyOrder = OnlineOrder | StoreOrder;
type CommonKey = keyof AnyOrder; // "id" | "amount"
const commonKeys: CommonKey[] = ["id", "amount"];
// @ts-expect-error — courier 는 StoreOrder 에 없으므로 공통 키가 아닙니다
const courierKey: CommonKey = "courier";
void courierKey;
console.log("두 주문의 공통 키:", commonKeys.join(", "));

// 인덱스 시그니처의 keyof 는 string | number 입니다.
type Counters = { [name: string]: number };
type CounterKey = keyof Counters;
const counterKeys: CounterKey[] = ["orders", "refunds", 0];
console.log("Counters 의 키 타입 예:", counterKeys);

// 배열에 keyof 를 쓰면 메서드 이름까지 나옵니다. 요소 타입은 T[number] 로 꺼냅니다.
type Product = { id: string; name: string; price: number };
type ProductArrayKey = keyof Product[];
const arrayKeys: ProductArrayKey[] = ["length", "push", "map", 0];
type ProductElement = Product[][number];
const product: ProductElement = { id: "P-1", name: "무선 키보드", price: 59000 };
console.log("배열 요소 타입 예:", product.name);

// 열거형 대신 const 객체를 쓰면 keyof typeof 로 키와 값 타입을 함께 얻습니다.
const ORDER_STATUS = {
  paid: "결제 완료",
  shipped: "배송 중",
  cancelled: "취소",
} as const;
type OrderStatus = keyof typeof ORDER_STATUS;
type OrderStatusLabel = (typeof ORDER_STATUS)[OrderStatus];
const status: OrderStatus = "shipped";
const label: OrderStatusLabel = ORDER_STATUS[status];
console.log(`상태 ${status} 의 표시 이름: ${label}`);
