// exhaustive 검사: 처리하지 않은 상태를 컴파일러가 찾게 만들기
export {};

type Delivery =
  | { status: "preparing" }
  | { status: "shipped"; trackingNo: string; carrier: string }
  | { status: "delivered"; trackingNo: string; deliveredAt: string }
  | { status: "returned"; reason: string };

// 모든 경우를 처리했다면 여기로 오는 값의 타입은 never 입니다.
function assertNever(value: never): never {
  throw new Error(`처리하지 않은 경우입니다: ${JSON.stringify(value)}`);
}

function describe(d: Delivery): string {
  switch (d.status) {
    case "preparing":
      return "상품을 준비하고 있습니다";
    case "shipped":
      return `${d.carrier} ${d.trackingNo} 로 발송되었습니다`;
    case "delivered":
      return `${d.deliveredAt} 에 배송 완료되었습니다`;
    case "returned":
      return `반품되었습니다 (사유: ${d.reason})`;
    default:
      return assertNever(d); // d: never
  }
}

const deliveries: Delivery[] = [
  { status: "preparing" },
  { status: "shipped", trackingNo: "CJ-5521", carrier: "CJ대한통운" },
  { status: "delivered", trackingNo: "CJ-5521", deliveredAt: "2026-12-01" },
  { status: "returned", reason: "사이즈 불일치" },
];
console.log("--- describe ---");
for (const d of deliveries) console.log(describe(d));

// --- 상태가 하나 추가되면? ---
// 아래 타입은 Delivery 에 "lost" 를 더한 것입니다.
type Delivery2 = Delivery | { status: "lost"; reportedAt: string };

function describe2(d: Delivery2): string {
  switch (d.status) {
    case "preparing":
      return "준비 중";
    case "shipped":
      return "배송 중";
    case "delivered":
      return "배송 완료";
    case "returned":
      return "반품";
    default:
      // "lost" 를 처리하지 않았으므로 d 는 never 가 아니라 { status: "lost"; ... } 입니다.
      // @ts-expect-error — Argument of type '{ status: "lost"; reportedAt: string; }' is not assignable to parameter of type 'never'.
      return assertNever(d);
  }
}

// 실행 중에 모르는 상태가 들어와도 조용히 넘어가지 않고 예외가 납니다.
console.log("\n--- 처리하지 않은 상태가 실행 중에 들어오면 ---");
try {
  describe2({ status: "lost", reportedAt: "2026-12-02" });
} catch (error) {
  console.log("예외:", (error as Error).message);
}

// --- 흔한 실수: default 에 실제 처리를 넣기 ---
function shortLabel(d: Delivery2): string {
  switch (d.status) {
    case "shipped":
      return "배송 중";
    default:
      return "기타"; // "lost" 가 추가돼도 아무 경고 없이 "기타" 가 됩니다
  }
}
console.log("\n--- default 로 뭉뚱그린 경우 ---");
console.log("lost →", shortLabel({ status: "lost", reportedAt: "2026-12-02" }), "(경고 없음)");

// 나머지를 같은 방식으로 처리하고 싶다면 명시적으로 나열합니다.
function isFinished(d: Delivery): boolean {
  switch (d.status) {
    case "delivered":
    case "returned":
      return true;
    case "preparing":
    case "shipped":
      return false;
    default:
      return assertNever(d);
  }
}
console.log("\n완료된 배송 수:", deliveries.filter(isFinished).length);
