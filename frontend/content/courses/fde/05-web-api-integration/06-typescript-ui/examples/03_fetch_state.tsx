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

type Fetcher = (
  url: string,
  init?: { signal?: AbortSignal },
) => Promise<{ ok: boolean; status: number; json(): Promise<unknown> }>;

async function loadOrders(fetcher: Fetcher, signal?: AbortSignal): Promise<LoadState> {
  try {
    const res = await fetcher("/api/orders", { signal });
    if (!res.ok) return { kind: "error", message: `HTTP ${res.status}` };
    const body = (await res.json()) as { data: Order[] };
    if (!Array.isArray(body.data)) return { kind: "error", message: "응답 형식이 잘못됐습니다" };
    return { kind: "ready", orders: body.data };
  } catch (e) {
    return { kind: "error", message: e instanceof Error ? e.message : "네트워크 오류" };
  }
}

function describe(state: LoadState): string {
  switch (state.kind) {
    case "loading":
      return "불러오는 중...";
    case "error":
      return `오류: ${state.message}`;
    case "ready":
      return state.orders.length === 0 ? "주문이 없습니다" : `${state.orders.length}건`;
  }
}

const fakeFetcher: Fetcher = async () => ({
  ok: true,
  status: 200,
  json: async () => ({
    data: [{ orderId: "HB-8001", status: "PAID", amountCents: 4_200_000, customerName: "대성상사" }],
  }),
});

const state = await loadOrders(fakeFetcher);
console.log(describe(state));

export {};
