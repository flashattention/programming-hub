// DTO 파생: 하나의 도메인 타입에서 화면·API·수정 요청 타입 만들기
export {};

type Order = {
  id: string;
  customerId: string;
  amount: number;
  status: "paid" | "shipped" | "cancelled";
  internalNote: string;
  createdAt: string;
  updatedAt: string;
};

type PublicOrder = Omit<Order, "internalNote">;
type OrderSummary = Pick<Order, "id" | "amount" | "status">;
type UpdateOrderRequest = Partial<Pick<Order, "amount" | "status">>;
type OrderIndex = Record<Order["status"], OrderSummary[]>;
type ReadonlyOrder = Readonly<Order>;
type OrderPatch = Partial<Order>;

const orders: PublicOrder[] = [
  { id: "A-1001", customerId: "C-01", amount: 36000, status: "paid", createdAt: "2026-12-01T09:00:00Z", updatedAt: "2026-12-01T09:00:00Z" },
  { id: "A-1002", customerId: "C-02", amount: 8500, status: "shipped", createdAt: "2026-12-01T10:00:00Z", updatedAt: "2026-12-02T10:00:00Z" },
  { id: "A-1003", customerId: "C-03", amount: 129000, status: "paid", createdAt: "2026-12-02T11:00:00Z", updatedAt: "2026-12-02T11:00:00Z" },
];

const summaries: OrderSummary[] = orders.map(({ id, amount, status }) => ({ id, amount, status }));
const index = summaries.reduce<OrderIndex>(
  (acc, item) => {
    acc[item.status].push(item);
    return acc;
  },
  { paid: [], shipped: [], cancelled: [] },
);
console.log("상태별 주문 수:", {
  paid: index.paid.length,
  shipped: index.shipped.length,
  cancelled: index.cancelled.length,
});

// 수정 요청은 일부 필드만 가질 수 있습니다.
const patch: UpdateOrderRequest = { status: "shipped" };
function applyPatch(order: Order, change: UpdateOrderRequest): Order {
  return { ...order, ...change, updatedAt: new Date(0).toISOString() };
}
const stored: Order = {
  id: "A-1001",
  customerId: "C-01",
  amount: 36000,
  status: "paid",
  internalNote: "선물 포장",
  createdAt: "2026-12-01T09:00:00Z",
  updatedAt: "2026-12-01T09:00:00Z",
};
const updated = applyPatch(stored, patch);
console.log("수정된 주문:", updated.status, updated.amount);

// @ts-expect-error — UpdateOrderRequest 로는 id 를 바꿀 수 없습니다
const badPatch: UpdateOrderRequest = { id: "A-9999" };
void badPatch;

// Readonly 는 얕게 적용됩니다. 중첩 객체는 그대로 수정할 수 있습니다.
const frozen: ReadonlyOrder = stored;
// @ts-expect-error — 최상위 필드는 읽기 전용입니다
frozen.status = "cancelled";

// 공개 응답에는 internalNote 가 없습니다.
const publicOrder: PublicOrder = stored;
console.log("공개 주문:", publicOrder.id, publicOrder.amount);

// Partial<Order> 는 모든 필드를 선택적으로 만듭니다.
const emptyPatch: OrderPatch = {};
console.log("빈 패치:", emptyPatch);

// Record 는 모든 상태 키를 빠짐없이 요구합니다.
// @ts-expect-error — cancelled 키가 빠졌습니다
const incompleteIndex: OrderIndex = { paid: [], shipped: [] };
void incompleteIndex;
