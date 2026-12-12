// 상태 모델링: 선택 필드 모델 vs 판별 유니온
export {};

// --- 1) 선택 필드 모델: 불가능한 상태가 그대로 통과합니다 ---
type LooseDelivery = {
  status: "preparing" | "shipped" | "delivered" | "returned";
  trackingNo?: string;
  deliveredAt?: string;
  reason?: string;
};

const weird: LooseDelivery[] = [
  { status: "preparing", trackingNo: "CJ-1234" }, // 준비 중인데 송장 번호가 있다
  { status: "shipped" }, // 발송했는데 송장 번호가 없다
  { status: "delivered", reason: "파손" }, // 배송 완료인데 반품 사유가 있다
];
console.log("--- 선택 필드 모델이 허용한 값 ---");
for (const d of weird) console.log(d);

// 읽는 쪽은 매번 "혹시 없으면"을 방어해야 합니다.
function looseLabel(d: LooseDelivery): string {
  if (d.status === "shipped") return `배송 중 (${d.trackingNo ?? "송장 번호 없음?"})`;
  return d.status;
}
console.log(looseLabel({ status: "shipped" }));

// --- 2) 판별 유니온: 상태마다 반드시 있는 데이터만 ---
type Delivery =
  | { status: "preparing" }
  | { status: "shipped"; trackingNo: string; carrier: string }
  | { status: "delivered"; trackingNo: string; deliveredAt: string }
  | { status: "returned"; reason: string };

// @ts-expect-error — 준비 중 상태에는 trackingNo 가 없습니다 (초과 프로퍼티 오류)
const a: Delivery = { status: "preparing", trackingNo: "CJ-1234" };
// @ts-expect-error — 발송 상태에는 trackingNo 와 carrier 가 반드시 있어야 합니다
const b: Delivery = { status: "shipped" };
// @ts-expect-error — 배송 완료 상태에 reason 은 없습니다
const c: Delivery = { status: "delivered", trackingNo: "CJ-1", deliveredAt: "2026-12-01", reason: "파손" };
void [a, b, c];

function label(d: Delivery): string {
  if (d.status === "shipped") {
    // d 는 { status: "shipped"; trackingNo: string; carrier: string } 로 좁혀졌습니다
    return `${d.carrier} ${d.trackingNo} 배송 중`;
  }
  if (d.status === "delivered") {
    return `배송 완료 (${d.deliveredAt})`; // trackingNo, deliveredAt 이 확실히 있습니다
  }
  return d.status; // 남은 것: "preparing" | "returned"
}

const ok: Delivery[] = [
  { status: "preparing" },
  { status: "shipped", trackingNo: "CJ-5521", carrier: "CJ대한통운" },
  { status: "returned", reason: "단순 변심" },
];
console.log("\n--- 판별 유니온 ---");
for (const d of ok) console.log(label(d));

// --- 3) 흔한 실수: 태그가 string 으로 넓혀진다 ---
function startLoose() {
  return { status: "preparing" }; // 추론: { status: string }
}
// @ts-expect-error — Type '{ status: string; }' is not assignable to type 'Delivery'.
const fromLoose: Delivery = startLoose();
void fromLoose;

function start(): Delivery {
  return { status: "preparing" }; // 반환 타입을 적으면 리터럴로 검사됩니다
}
console.log("\n반환 타입을 적은 start():", start());

// --- 4) 화면 상태: 불리언 3개(8가지 조합) 대신 4가지 상태 ---
type Order = { id: string; amount: number };
type OrdersState =
  | { status: "idle" }
  | { status: "loading"; startedAt: number }
  | { status: "success"; orders: Order[]; fetchedAt: number }
  | { status: "error"; message: string; retryable: boolean };

function render(s: OrdersState): string {
  switch (s.status) {
    case "idle":
      return "[대기]";
    case "loading":
      return `[로딩 중…] 시작 ${s.startedAt}`;
    case "success":
      return `[주문 ${s.orders.length}건] ${s.orders.map((o) => o.id).join(", ")}`;
    case "error":
      return `[오류] ${s.message}${s.retryable ? " (다시 시도 가능)" : ""}`;
  }
}

console.log("\n--- 화면 상태 ---");
const states: OrdersState[] = [
  { status: "idle" },
  { status: "loading", startedAt: 1000 },
  { status: "success", orders: [{ id: "A-1001", amount: 36000 }, { id: "A-1002", amount: 8500 }], fetchedAt: 1200 },
  { status: "error", message: "네트워크 시간 초과", retryable: true },
];
for (const s of states) console.log(render(s));
