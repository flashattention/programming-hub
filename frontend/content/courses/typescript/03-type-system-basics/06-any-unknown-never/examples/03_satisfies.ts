// satisfies: 검사는 하되, 추론된 구체적인 타입은 유지하기
export {};

type Route = { path: string; auth: boolean };

// --- 1) 애너테이션: 값은 검사되지만 키 정보를 잃습니다 ---
const annotated: Record<string, Route> = {
  home: { path: "/", auth: false },
  orders: { path: "/orders", auth: true },
};
console.log("--- 애너테이션 ---");
try {
  // 오타지만 키가 string 이라 타입 오류가 없습니다
  console.log(annotated.ordres!.path);
} catch (error) {
  console.log("실행 중 실패:", (error as Error).message);
}

// --- 2) satisfies: 값도 검사되고 키 정보도 유지됩니다 ---
const routes = {
  home: { path: "/", auth: false },
  orders: { path: "/orders", auth: true },
  orderDetail: { path: "/orders/:id", auth: true },
} satisfies Record<string, Route>;

console.log("\n--- satisfies ---");
// @ts-expect-error — Property 'ordres' does not exist. 오타가 컴파일 오류가 됩니다
void routes.ordres;
type RouteName = keyof typeof routes; // "home" | "orders" | "orderDetail"
function link(name: RouteName): string {
  return routes[name].path;
}
console.log("link('orderDetail') =", link("orderDetail"));
const badLink = () =>
  // @ts-expect-error — 없는 라우트 이름은 넘길 수 없습니다
  link("settings");
void badLink;

const badRoutes = {
  // @ts-expect-error — Type 'string' is not assignable to type 'boolean'. 값 검사는 그대로입니다
  home: { path: "/", auth: "yes" },
} satisfies Record<string, Route>;
void badRoutes;

// --- 3) as: 검사하지 않습니다 ---
const asserted = {
  home: { path: "/", auth: "yes" }, // 잘못된 값인데 통과
} as unknown as Record<string, Route>;
console.log("\n--- as ---");
console.log("auth 의 실제 값:", asserted.home!.auth, "/ 타입은 boolean 이라고 믿는 중");

// --- 4) 유니온 값 타입: satisfies 는 구체적인 타입을 남깁니다 ---
const limitsAnnotated: Record<string, string | number> = { maxItems: 50, currency: "KRW" };
const limits = { maxItems: 50, currency: "KRW" } satisfies Record<string, string | number>;

// @ts-expect-error — 애너테이션이면 maxItems 는 string | number 라서 toFixed 를 바로 못 씁니다
limitsAnnotated.maxItems.toFixed(0);
console.log("\n--- 유니온 값 ---");
console.log("limits.maxItems.toFixed(1) =", limits.maxItems.toFixed(1)); // number 로 유지
console.log("limits.currency.toLowerCase() =", limits.currency.toLowerCase()); // string 으로 유지
