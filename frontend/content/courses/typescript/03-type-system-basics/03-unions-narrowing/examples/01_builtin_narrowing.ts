// 내장 검사로 유니온 좁히기: typeof, ===, in, instanceof, Array.isArray, 참/거짓
export {};

// --- 1) typeof 와 === null: 금액 정규화 ---
type AmountInput = string | number | null;

function normalizeAmount(input: AmountInput): number {
  if (input === null) return 0; // 이후 input: string | number
  if (typeof input === "number") return input; // 이 분기: number
  return Number(input.replaceAll(",", "").replace("원", "")); // 남은 것: string
}

const inputs: AmountInput[] = ["36,000", 8500, null, "129,000원"];
console.log("1) 금액 정규화:", inputs.map(normalizeAmount));

// --- 2) in: 모양이 다른 객체 구분 ---
type Contact = { email: string } | { phone: string };

function contactLine(contact: Contact): string {
  if ("email" in contact) return `메일: ${contact.email}`;
  return `전화: ${contact.phone.replace(/(\d{3})(\d{4})(\d{4})/, "$1-$2-$3")}`;
}
console.log("2)", contactLine({ email: "sky@example.com" }), "|", contactLine({ phone: "01012345678" }));

// --- 3) instanceof 와 Array.isArray ---
function toDate(value: Date | string): Date {
  return value instanceof Date ? value : new Date(value);
}
function toTags(tags: string | string[]): string[] {
  return Array.isArray(tags) ? tags : tags.split(",").map((tag) => tag.trim());
}
console.log("3)", toDate("2026-12-01T09:00:00Z").toISOString(), toDate(new Date(0)).toISOString());
console.log("3)", toTags("선물, 빠른배송"), toTags(["재입고"]));

// --- 4) 동등 비교와 switch ---
type PaymentMethod = "card" | "transfer" | "point";
function fee(method: PaymentMethod, amount: number): number {
  switch (method) {
    case "card":
      return Math.round(amount * 0.025); // method: "card"
    case "transfer":
      return 500;
    case "point":
      return 0;
  }
}
console.log("4) 수수료:", fee("card", 36000), fee("transfer", 36000), fee("point", 36000));

// --- 5) typeof null === "object" 함정 ---
function describe(value: object | string | null): string {
  if (typeof value === "object") {
    // 여기서 value 는 object | null — null 이 남아 있습니다
    return value === null ? "null (typeof 는 object 라고 말합니다)" : `객체 키: ${Object.keys(value).join(",")}`;
  }
  return `문자열: ${value}`;
}
console.log("5)", describe(null), "|", describe({ id: 1 }), "|", describe("A-1001"));

// --- 6) 참/거짓 검사의 함정: 0 과 "" 도 걸러집니다 ---
function discountLabelBuggy(rate: number | undefined): string {
  if (!rate) return "할인 정보 없음";
  return `${rate}% 할인`;
}
function discountLabel(rate: number | undefined): string {
  if (rate === undefined) return "할인 정보 없음";
  return `${rate}% 할인`;
}
for (const rate of [10, 0, undefined]) {
  console.log(`6) rate=${rate}  잘못된 버전: ${discountLabelBuggy(rate)}  /  올바른 버전: ${discountLabel(rate)}`);
}
