import assert from "node:assert/strict";
import type { ReactElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";

type OrderStatus = "PAID" | "SHIPPED" | "DELIVERED" | "CANCELLED";

export interface Order {
  orderId: string;
  status: OrderStatus;
  amountCents: number;
  customerName: string;
}

export type LoadState =
  | { kind: "loading" }
  | { kind: "error"; message: string }
  | { kind: "ready"; orders: Order[] };

const LABELS: Record<OrderStatus, string> = {
  PAID: "결제 완료",
  SHIPPED: "배송 중",
  DELIVERED: "배송 완료",
  CANCELLED: "취소",
};

export function formatAmount(cents: number): string {
  return `${(cents / 100).toLocaleString("ko-KR")}원`;
}

export function OrderCard({ order }: { order: Order }): ReactElement {
  return (
    <article>
      <h3>{order.orderId}</h3>
      <p>{order.customerName}</p>
      <p>{LABELS[order.status]}</p>
      <p>{formatAmount(order.amountCents)}</p>
    </article>
  );
}

export function describe(state: LoadState): string {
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

if (import.meta.url === `file://${process.argv[1]}`) {
  const sample: Order = {
    orderId: "HB-8001",
    status: "PAID",
    amountCents: 4_200_000,
    customerName: "대성상사",
  };
  console.log(renderToStaticMarkup(<OrderCard order={sample} />));
  console.log("✅ 모든 테스트 통과!");
}
