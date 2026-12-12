type OrderStatus = "PAID" | "SHIPPED" | "DELIVERED" | "CANCELLED";

interface Order {
  orderId: string;
  status: OrderStatus;
  amountCents: number;
  customerName: string;
}

type LoadState =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; orders: Order[] };

function describe(state: LoadState): string {
  switch (state.kind) {
    case "loading":
      return "불러오는 중...";
    case "error":
      return `오류: ${state.message}`;
    case "ready":
      return state.orders.length === 0 ? "주문이 없습니다" : `${state.orders.length}건`;
    default: {
      const exhaustive: never = state;
      return exhaustive;
    }
  }
}

const orders: Order[] = [
  { orderId: "HB-8001", status: "PAID", amountCents: 4_200_000, customerName: "대성상사" },
  { orderId: "HB-8002", status: "SHIPPED", amountCents: 1_700_000, customerName: "바다수산" },
];

console.log(describe({ kind: "loading" }));
console.log(describe({ kind: "error", message: "HTTP 503" }));
console.log(describe({ kind: "ready", orders }));
console.log(describe({ kind: "ready", orders: [] }));
