// 배열 메서드로 주문 집계하기, 그리고 참조와 불변 업데이트

type Order = {
  id: string;
  customer: string;
  amount: number;
  status: "pending" | "paid" | "shipped";
};

const orders: Order[] = [
  { id: "A-1001", customer: "김하늘", amount: 36000, status: "paid" },
  { id: "A-1002", customer: "이도윤", amount: 8500, status: "pending" },
  { id: "A-1003", customer: "김하늘", amount: 129000, status: "shipped" },
  { id: "A-1004", customer: "박서연", amount: 54000, status: "paid" },
];

const won = (n: number) => `${n.toLocaleString("ko-KR")}원`;

// --- map / filter / reduce ---
console.log("--- 변환·선별·집계 ---");
console.log("map    → 주문 번호:", orders.map((o) => o.id));
console.log("filter → 결제 대기:", orders.filter((o) => o.status === "pending").map((o) => o.id));
console.log("reduce → 전체 금액:", won(orders.reduce((sum, o) => sum + o.amount, 0)));

// 체이닝: 결제된(대기 아님) 주문의 매출
const paidRevenue = orders
  .filter((o) => o.status !== "pending")
  .map((o) => o.amount)
  .reduce((sum, amount) => sum + amount, 0);
console.log("결제 완료 매출:", won(paidRevenue));

// --- 찾기와 검사 ---
console.log("\n--- find / some / every ---");
const found = orders.find((o) => o.id === "A-1003"); // 타입: Order | undefined
console.log("A-1003 금액:", found?.amount ?? "없음");
console.log("A-9999 금액:", orders.find((o) => o.id === "A-9999")?.amount ?? "없음");
console.log("대기 주문이 있는가:", orders.some((o) => o.status === "pending"));
console.log("모두 1만 원 이상인가:", orders.every((o) => o.amount >= 10000));

// --- 정렬의 함정 ---
console.log("\n--- 정렬 ---");
console.log("[9, 80, 100].sort()        :", [9, 80, 100].sort(), "← 문자열로 비교됨");
console.log("비교 함수를 준 경우          :", [9, 80, 100].sort((a, b) => a - b));
const byAmount = orders.toSorted((a, b) => b.amount - a.amount); // 원본을 바꾸지 않는 정렬
console.log("금액 내림차순:", byAmount.map((o) => `${o.id}(${o.amount})`).join(", "));
console.log("원본 순서 유지:", orders.map((o) => o.id).join(", "));

// --- 분류별로 묶기 ---
const byStatus = Object.groupBy(orders, (o) => o.status);
console.log("\n상태별 건수:", Object.entries(byStatus).map(([status, list]) => `${status} ${list.length}건`).join(", "));

// --- 참조: 같은 객체를 가리키는 두 이름 ---
console.log("\n--- 참조 ---");
const original = { id: "A-2001", amount: 36000 };
const alias = original; // 복사가 아닙니다
alias.amount = 0;
console.log("alias 를 고쳤더니 original.amount =", original.amount);
const lookalike = { id: "A-2001", amount: 0 }; // 내용은 같지만 따로 만든 객체
console.log("alias === original ?", alias === original, "/ lookalike === original ?", lookalike === original);

// --- 직접 수정하는 함수 vs 불변 업데이트 함수 ---
function markPaidMutating(list: Order[], id: string): Order[] {
  for (const o of list) {
    if (o.id === id) o.status = "paid"; // 넘겨받은 객체를 직접 고침
  }
  return list;
}

function markPaid(list: readonly Order[], id: string): Order[] {
  // 대상이면 새 객체, 아니면 원래 객체를 그대로 둡니다.
  return list.map((o) => (o.id === id ? { ...o, status: "paid" } : o));
}

console.log("\n--- 불변 업데이트 ---");
const next = markPaid(orders, "A-1002");
console.log("원본 A-1002 상태:", orders[1]?.status, "/ 새 배열 A-1002 상태:", next[1]?.status);
console.log("배열은 새로 만들어졌는가:", next !== orders);
console.log("바뀌지 않은 요소는 같은 객체인가:", next[0] === orders[0]);
console.log("바뀐 요소는 새 객체인가:", next[1] !== orders[1]);

const same = markPaidMutating(orders, "A-1002");
console.log("\n직접 수정 함수 호출 후 원본 A-1002 상태:", orders[1]?.status, "← 원본이 바뀜");
console.log("돌려받은 배열은 원본과 같은 배열:", same === orders);
