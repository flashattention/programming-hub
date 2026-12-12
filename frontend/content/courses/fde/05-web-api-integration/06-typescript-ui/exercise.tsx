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

export function formatAmount(cents: number): string {
  // TODO 1: 원 단위로 포맷 (예: 4_200_000 -> "42,000원")
  return "";
}

export function OrderCard({ order }: { order: Order }): ReactElement | null {
  // TODO 2: orderId, customerName, 상태 라벨, 금액을 보여 주는 <article> 을 반환
  return null;
}

export function describe(state: LoadState): string {
  // TODO 3: loading/error/ready 를 문장으로 (ready 는 건수 또는 "주문이 없습니다")
  return "";
}

if (import.meta.url === `file://${process.argv[1]}`) {
  try {
    const sample: Order = {
      orderId: "HB-8001",
      status: "PAID",
      amountCents: 4_200_000,
      customerName: "대성상사",
    };

    const html = renderToStaticMarkup(<OrderCard order={sample} />);
    assert.match(html, /HB-8001/, "주문 ID가 렌더링되어야 합니다");
    assert.match(html, /대성상사/, "고객 이름이 렌더링되어야 합니다");
    assert.match(html, /결제 완료/, "PAID 상태 라벨이 보여야 합니다");
    assert.match(html, /42,000원/, "금액이 42,000원으로 포맷되어야 합니다");

    assert.equal(formatAmount(4_200_000), "42,000원");
    assert.equal(describe({ kind: "loading" }), "불러오는 중...");
    assert.equal(describe({ kind: "error", message: "HTTP 503" }), "오류: HTTP 503");
    assert.equal(describe({ kind: "ready", orders: [] }), "주문이 없습니다");
    assert.equal(describe({ kind: "ready", orders: [sample] }), "1건");

    console.log("✅ 모든 테스트 통과!");
  } catch (e) {
    console.error(`❌ 아직 통과하지 못했습니다: ${e instanceof Error ? e.message : String(e)}`);
    process.exit(1);
  }
}
