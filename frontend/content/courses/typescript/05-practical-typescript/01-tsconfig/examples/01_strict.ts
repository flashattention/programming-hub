// strict 계열 옵션이 코드에 만드는 차이
export {};

type Order = {
  id: string;
  amount: number;
  note?: string;
};

const orders: Order[] = [
  { id: "A-1001", amount: 36000 },
  { id: "A-1002", amount: 8500, note: "문 앞" },
];

function findOrder(id: string): Order | undefined {
  return orders.find((order) => order.id === id);
}

const found = findOrder("A-1001");
// @ts-expect-error — strictNullChecks 아래에서 undefined 가능성을 먼저 확인해야 합니다
found.amount;
if (found) {
  console.log("찾은 주문:", found.amount);
}

// noImplicitAny: 매개변수 타입을 생략하면 암묵적 any 가 되어 오류입니다.
function total(items: Order[]): number {
  return items.reduce((sum, item) => sum + item.amount, 0);
}
console.log("합계:", total(orders));

// useUnknownInCatchVariables: catch 변수는 unknown 이므로 좁혀야 합니다.
function parseAmount(input: string): number {
  try {
    const value = JSON.parse(input) as unknown;
    if (typeof value !== "number" || !Number.isFinite(value)) {
      throw new Error("숫자가 아닙니다");
    }
    return value;
  } catch (error) {
    if (error instanceof Error) {
      console.log("파싱 실패:", error.message);
    }
    return 0;
  }
}
console.log("파싱:", parseAmount("36000"), parseAmount("\"x\""));

// noUncheckedIndexedAccess 를 켜면 아래 값의 타입이 number | undefined 가 됩니다.
const counts: Record<string, number> = { paid: 2, shipped: 1 };
const paidCount = counts["paid"];
const missingCount = counts["cancelled"];
console.log("인덱스 접근:", paidCount, missingCount);

// exactOptionalPropertyTypes 를 켜면 undefined 를 명시적으로 넣는 것이 제한됩니다.
const withNote: Order = { id: "A-1003", amount: 129000, note: "경비실" };
const withoutNote: Order = { id: "A-1004", amount: 59000 };
console.log("선택 필드:", withNote.note, withoutNote.note ?? "없음");

// satisfies 는 값의 타입을 넓히지 않으면서 설정 모양을 검사합니다.
const compilerNotes = {
  strict: true,
  noUncheckedIndexedAccess: false,
  moduleResolution: "bundler",
} satisfies Record<string, string | boolean>;
console.log("설정 메모:", compilerNotes);

// 타입 단언은 검사를 끄는 도구입니다. strict 옵션을 켜도 단언 앞에서는 무력합니다.
const asserted = JSON.parse("{\"id\":\"A-1\"}") as Order;
console.log("단언된 값(amount 없음):", asserted.id, asserted.amount);
