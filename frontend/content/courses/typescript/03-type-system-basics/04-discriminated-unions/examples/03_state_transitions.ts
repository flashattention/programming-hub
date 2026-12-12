// 상태 전이: 특정 상태만 받는 함수와 이벤트 유니온
export {};

type Delivery =
  | { status: "preparing"; orderId: string }
  | { status: "shipped"; orderId: string; trackingNo: string; carrier: string }
  | { status: "delivered"; orderId: string; trackingNo: string; deliveredAt: string }
  | { status: "returned"; orderId: string; reason: string };

// Extract 로 유니온에서 특정 멤버를 꺼냅니다.
type Preparing = Extract<Delivery, { status: "preparing" }>;
type Shipped = Extract<Delivery, { status: "shipped" }>;
type Delivered = Extract<Delivery, { status: "delivered" }>;

// 발송된 배송만 완료 처리할 수 있습니다. 원래 객체는 고치지 않고 새 객체를 돌려줍니다.
function markDelivered(d: Shipped, at: string): Delivered {
  return { status: "delivered", orderId: d.orderId, trackingNo: d.trackingNo, deliveredAt: at };
}

function ship(d: Preparing, trackingNo: string, carrier: string): Shipped {
  return { status: "shipped", orderId: d.orderId, trackingNo, carrier };
}

const p: Preparing = { status: "preparing", orderId: "A-1001" };
// @ts-expect-error — 준비 중인 배송은 바로 완료 처리할 수 없습니다
markDelivered(p, "2026-12-01");

const s = ship(p, "CJ-5521", "CJ대한통운");
// @ts-expect-error — 태그를 직접 바꾸는 것도 막힙니다 ("shipped" 리터럴 타입)
s.status = "delivered";
console.log("발송:", s);
console.log("완료:", markDelivered(s, "2026-12-01"));

// --- 이벤트도 판별 유니온으로 ---
type DeliveryEvent =
  | { type: "ship"; trackingNo: string; carrier: string }
  | { type: "deliver"; at: string }
  | { type: "return"; reason: string };

function assertNever(value: never): never {
  throw new Error(`처리하지 않은 경우: ${JSON.stringify(value)}`);
}

// 현재 상태 + 이벤트 → 다음 상태. 허용되지 않는 전이는 이유와 함께 거부합니다.
type Transition = { ok: true; next: Delivery } | { ok: false; error: string };

function apply(state: Delivery, event: DeliveryEvent): Transition {
  switch (event.type) {
    case "ship":
      if (state.status !== "preparing") return { ok: false, error: `${state.status} 상태에서는 발송할 수 없습니다` };
      return { ok: true, next: ship(state, event.trackingNo, event.carrier) };
    case "deliver":
      if (state.status !== "shipped") return { ok: false, error: `${state.status} 상태에서는 배송 완료할 수 없습니다` };
      return { ok: true, next: markDelivered(state, event.at) };
    case "return":
      if (state.status !== "delivered") return { ok: false, error: `${state.status} 상태에서는 반품할 수 없습니다` };
      return { ok: true, next: { status: "returned", orderId: state.orderId, reason: event.reason } };
    default:
      return assertNever(event);
  }
}

const events: DeliveryEvent[] = [
  { type: "deliver", at: "2026-11-30" }, // 아직 발송 전 → 거부
  { type: "ship", trackingNo: "HJ-9001", carrier: "한진택배" },
  { type: "ship", trackingNo: "HJ-9002", carrier: "한진택배" }, // 이미 발송됨 → 거부
  { type: "deliver", at: "2026-12-01" },
  { type: "return", reason: "포장 파손" },
];

console.log("\n--- 이벤트 적용 ---");
let state: Delivery = { status: "preparing", orderId: "A-2001" };
for (const event of events) {
  const result = apply(state, event);
  if (result.ok) {
    state = result.next;
    console.log(`${event.type.padEnd(8)} → ${state.status}`);
  } else {
    console.log(`${event.type.padEnd(8)} ✗ ${result.error}`);
  }
}
console.log("최종 상태:", state);
