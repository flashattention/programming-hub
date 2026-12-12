// 타입 추론이 일어나는 네 자리
// 타입은 실행 중에 사라지므로, 각 줄의 추론 결과는 주석으로 적고
// "잘못 쓰면 막힌다"는 것은 @ts-expect-error 로 보여 줍니다.
export {};

type Order = { id: string; customer: string; amount: number };

const orders: Order[] = [
  { id: "A-1001", customer: "김하늘", amount: 36000 },
  { id: "A-1002", customer: "이도윤", amount: 8500 },
  { id: "A-1003", customer: "김하늘", amount: 129000 },
];

// --- 1) 초기값이 있는 변수 ---
let total = 0; // number
for (const order of orders) total += order.amount; // order 도 Order 로 추론됩니다
// @ts-expect-error  total 은 number 로 정해졌으므로 문자열을 넣을 수 없습니다
total = "0원";
total = orders.reduce((sum, order) => sum + order.amount, 0);
console.log("1) 합계:", total, typeof total);

// --- 2) 반환 타입 추론 ---
function averageAmount(list: Order[]) {
  // 반환 타입을 적지 않았지만 number 로 추론됩니다
  if (list.length === 0) return 0;
  return list.reduce((sum, order) => sum + order.amount, 0) / list.length;
}
const average = averageAmount(orders); // number
console.log("2) 평균:", average.toFixed(1)); // number 이므로 toFixed 를 쓸 수 있습니다

// --- 3) 배열 리터럴 ---
const mixed = ["A-1001", 36000]; // (string | number)[]
const ids = orders.map((order) => order.id); // string[]
console.log("3) 배열:", mixed, ids);

// --- 4) 문맥 타입: 자리에서 콜백으로 흘러드는 타입 ---
// sort 는 (a: Order, b: Order) => number 를 기대하므로 a, b 에 타입을 적지 않아도 됩니다
const sorted = [...orders].sort((a, b) => b.amount - a.amount);
console.log("4) 금액 큰 순:", sorted.map((order) => `${order.id}(${order.amount})`).join(", "));

// --- 넓은 애너테이션은 정보를 지웁니다 ---
const inferred = { mode: "strict" }; // { mode: string } — 프로퍼티는 넓혀집니다
const narrow = { mode: "strict" as const }; // { mode: "strict" }
const wide: { mode: string } = narrow; // 좁은 것은 넓은 자리에 들어갈 수 있습니다
console.log("넓히기:", inferred.mode, narrow.mode, wide.mode);

// --- 빈 배열에는 요소 타입을 적습니다 ---
const failedIds: string[] = [];
for (const order of orders) {
  if (order.amount < 10000) failedIds.push(order.id);
}
console.log("소액 주문:", failedIds);

// 잘못된 사용 예는 실행되지 않도록 호출하지 않는 함수 안에 둡니다. (타입 검사는 함수 안도 합니다)
function wrongUsage(): void {
  // @ts-expect-error  string[] 에는 숫자를 넣을 수 없습니다
  failedIds.push(1002);
}
void wrongUsage; // "선언만 하고 쓰지 않는다"는 경고를 피하려는 표시입니다
