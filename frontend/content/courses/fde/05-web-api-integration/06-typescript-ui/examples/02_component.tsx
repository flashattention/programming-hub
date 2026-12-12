import { renderToStaticMarkup } from "react-dom/server";

type OrderStatus = "PAID" | "SHIPPED" | "DELIVERED" | "CANCELLED";

interface Order {
  orderId: string;
  status: OrderStatus;
  amountCents: number;
  customerName: string;
}

const LABELS: Record<OrderStatus, string> = {
  PAID: "결제 완료",
  SHIPPED: "배송 중",
  DELIVERED: "배송 완료",
  CANCELLED: "취소",
};

function formatAmount(cents: number): string {
  return `${(cents / 100).toLocaleString("ko-KR")}원`;
}

function OrderCard({ order }: { order: Order }) {
  return (
    <article>
      <h3>{order.orderId}</h3>
      <p>{order.customerName}</p>
      <p>{LABELS[order.status]}</p>
      <p>{formatAmount(order.amountCents)}</p>
    </article>
  );
}

const html = renderToStaticMarkup(
  <OrderCard
    order={{ orderId: "HB-8001", status: "PAID", amountCents: 4_200_000, customerName: "대성상사" }}
  />,
);

console.log(html);
