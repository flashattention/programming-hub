// 객체와 배열의 기본: 만들기, 읽기, 고치기

type Order = {
  id: string;
  customer: string;
  amount: number;
  status: "pending" | "paid" | "shipped"; // 이 세 값 중 하나만 허용
  memo?: string; // 선택 프로퍼티
};

// --- 객체 ---
const order: Order = { id: "A-1001", customer: "김하늘", amount: 36000, status: "paid" };

console.log("--- 객체 읽기 ---");
console.log("점 표기   :", order.customer);
const key = "amount"; // 프로퍼티 이름이 변수에 있을 때
console.log("대괄호 표기:", order[key]);
console.log("선택 프로퍼티(없음):", order.memo, "→", order.memo ?? "메모 없음");

// 프로퍼티 고치기와 추가하기 (타입에 선언된 것만 가능)
order.amount = 39000;
order.memo = "문 앞에 놓아 주세요";
console.log("고친 뒤:", order);

// 변수 이름과 프로퍼티 이름이 같으면 줄여 씁니다.
const id = "A-1002";
const customer = "이도윤";
const second: Order = { id, customer, amount: 8500, status: "pending" };
console.log("단축 표기:", second);

// 객체의 키와 값을 꺼내기
console.log("키 목록:", Object.keys(second));
for (const [name, value] of Object.entries(second)) {
  console.log(`  ${name} = ${value}`);
}

// --- 배열 ---
console.log("\n--- 배열 ---");
const prices: number[] = [89000, 4500, 12000];
console.log("첫 요소:", prices[0], "/ 길이:", prices.length, "/ 마지막:", prices.at(-1));

prices.push(7000); // 끝에 추가 — 원본이 바뀝니다
console.log("push 후:", prices);

// 범위 밖을 읽어도 오류가 아니라 undefined 입니다. 타입은 number 라고 나오지만 믿을 수 없습니다.
const outOfRange = prices[10];
console.log("prices[10]:", outOfRange, "← 타입은 number 인데 실제 값은 undefined");

// 모든 요소를 차례로: for...of
let total = 0;
for (const price of prices) {
  total += price;
}
console.log("합계:", total);

// 객체의 배열 — 실무에서 가장 흔한 모양
const orders: Order[] = [order, second];
for (const o of orders) {
  console.log(`${o.id} ${o.customer} ${o.amount.toLocaleString("ko-KR")}원 [${o.status}]`);
}

// 배열인지 확인: typeof 는 "object" 라서 구분하지 못합니다.
console.log("\ntypeof 배열:", typeof prices, "/ Array.isArray:", Array.isArray(prices));
