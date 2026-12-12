// 넓히기(widening)와 as const
export {};

type HttpMethod = "GET" | "POST";

function send(url: string, method: HttpMethod): string {
  return `${method} ${url}`;
}

// --- 1) const 변수 vs let 변수 ---
const fixed = "GET"; // 타입: "GET"
let changing = "GET"; // 타입: string
console.log("1)", send("/orders", fixed));
// @ts-expect-error  let 은 string 으로 넓혀져 HttpMethod 자리에 못 들어갑니다
send("/orders", changing);
changing = "DELETE"; // let 이니 다른 문자열도 들어갑니다 — 그래서 넓혀지는 것입니다

// --- 2) 객체 프로퍼티는 넓혀집니다 ---
const loose = { url: "/orders", method: "GET" }; // { url: string; method: string }
// @ts-expect-error  loose.method 는 string 입니다
send(loose.url, loose.method);

// 해결 A: 변수에 타입을 적는다
const typed: { url: string; method: HttpMethod } = { url: "/orders", method: "GET" };
// 해결 B: 그 프로퍼티만 as const
const partial = { url: "/orders", method: "POST" as const };
// 해결 C: 전체를 as const (readonly 까지 붙습니다)
const frozen = { url: "/orders", method: "GET" } as const;
console.log("2)", send(typed.url, typed.method), "|", send(partial.url, partial.method), "|", send(frozen.url, frozen.method));

// @ts-expect-error  as const 객체는 readonly 라서 대입할 수 없습니다
frozen.method = "POST";

// --- 3) 반환 값도 넓혀집니다 ---
function defaultMethodLoose() {
  return "GET"; // 반환 타입: string
}
function defaultMethod(): HttpMethod {
  return "GET"; // 반환 타입을 적으면 리터럴 유니온이 유지됩니다
}
// @ts-expect-error  string 은 HttpMethod 가 아닙니다
send("/a", defaultMethodLoose());
console.log("3)", send("/a", defaultMethod()));

// --- 4) 값 목록 하나로 타입과 검증을 함께 ---
const ORDER_STATUSES = ["pending", "paid", "shipped", "cancelled"] as const;
type OrderStatus = (typeof ORDER_STATUSES)[number]; // "pending" | "paid" | "shipped" | "cancelled"

function label(status: OrderStatus): string {
  return `[${status.toUpperCase()}]`;
}

// 실행 중 검증에도 같은 배열을 씁니다. (readonly string[] 으로 바꿔 includes 에 넘깁니다)
const statusList: readonly string[] = ORDER_STATUSES;
for (const input of ["paid", "refunded", "shipped"]) {
  console.log(`4) "${input}" 는 허용된 상태인가?`, statusList.includes(input));
}
console.log("4)", ORDER_STATUSES.map(label).join(" "));

// as const 배열은 readonly 튜플입니다. 실행 중에 얼리려면 Object.freeze 를 함께 씁니다.
const LIMITS = Object.freeze({ maxItems: 50, maxAmount: 5_000_000 } as const);
console.log("5) 실행 중에도 얼어 있나?", Object.isFrozen(LIMITS), LIMITS.maxItems);
