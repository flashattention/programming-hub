// 제네릭 함수: 입력과 출력의 타입을 연결하기
export {};

type Order = { id: string; amount: number };
const orders: Order[] = [
  { id: "A-1001", amount: 36000 },
  { id: "A-1002", amount: 8500 },
];

// --- 1) any 버전: 타입 정보가 사라집니다 ---
function lastAny(items: any[]): any {
  return items[items.length - 1];
}
const anyOrder = lastAny(orders);
console.log("--- any 버전 ---");
try {
  // 오타(amout)인데 컴파일러가 잡지 못합니다. 실행 중에야 터집니다.
  console.log(anyOrder.amout.toFixed());
} catch (error) {
  console.log("실행 중 오류:", (error as Error).message);
}

// --- 2) 제네릭 버전: T 가 입력과 출력을 잇습니다 ---
function last<T>(items: readonly T[]): T | undefined {
  return items[items.length - 1];
}

const o = last(orders); // T = Order  → Order | undefined
const n = last([3, 1, 4]); // T = number → number | undefined
const s = last(["서울", "부산"]); // T = string → string | undefined
console.log("\n--- 제네릭 버전 ---");
console.log("last(orders)  =", o);
console.log("last(numbers) =", n);
console.log("last(strings) =", s);
// @ts-expect-error — Property 'amout' does not exist on type 'Order'. 오타가 컴파일 오류가 됩니다
console.log("o?.amout =", o?.amout, "(타입 검사가 있었다면 실행 전에 막혔을 줄)");
console.log("o?.amount =", o?.amount);

// 명시적으로 T 를 지정할 수도 있습니다.
// @ts-expect-error — T 를 string 으로 정했으니 number 배열은 넣을 수 없습니다
last<string>([1, 2]);

// --- 3) 같은 T 를 두 번 쓰면 "같은 타입이어야 한다"는 규칙이 됩니다 ---
function pair<T>(a: T, b: T): [T, T] {
  return [a, b];
}
console.log("\npair(1, 2) =", pair(1, 2));
// @ts-expect-error — 첫 인자로 T = number 가 정해졌으므로 두 번째도 number 여야 합니다
pair(1, "2");

// --- 4) 화살표 함수의 제네릭 ---
const firstOf = <T>(items: readonly T[]): T | undefined => items[0];
console.log("firstOf(orders)?.id =", firstOf(orders)?.id);

// --- 5) 리터럴 추론: const vs let, const 타입 매개변수 ---
function identity<T>(value: T): T {
  return value;
}
const status1 = identity("paid"); // 타입: "paid"
let status2 = identity("paid"); // 타입: string (let 이라 넓혀짐)
status2 = "shipped"; // string 이므로 다른 값도 됩니다
console.log(`\nstatus1 = ${status1}, status2 = ${status2}`);

function routes<const T extends readonly string[]>(...paths: T): T {
  return paths;
}
const r = routes("/orders", "/products"); // 타입: readonly ["/orders", "/products"]
const firstRoute: "/orders" = r[0]; // 리터럴이 유지되어 이 대입이 가능합니다
console.log("routes:", r, "첫 경로:", firstRoute);

// --- 6) 추론할 재료가 없으면 unknown ---
function emptyList<T>(): T[] {
  return [];
}
const unknownList = emptyList(); // unknown[]
const orderList = emptyList<Order>(); // Order[]
orderList.push({ id: "A-1003", amount: 1000 });
const readId = () =>
  // @ts-expect-error — unknown[] 의 요소는 확인 없이 쓸 수 없습니다 ('unknownList[0]' is of type 'unknown')
  unknownList[0].id;
void readId;
console.log("orderList:", orderList);
