// 제약(extends): 최소 조건을 요구하면서 실제 타입은 보존하기
export {};

type Product = { id: string; name: string; price: number; tags: string[] };
const products: Product[] = [
  { id: "P-1", name: "무선 키보드", price: 59000, tags: ["입력장치"] },
  { id: "P-2", name: "27인치 모니터", price: 289000, tags: ["디스플레이"] },
  { id: "P-3", name: "USB-C 허브", price: 32000, tags: ["액세서리", "입력장치"] },
];

// --- 1) 제약이 없으면 T 의 필드를 쓸 수 없습니다 ---
function indexByIdNoConstraint<T>(items: readonly T[]): Map<unknown, T> {
  // @ts-expect-error — Property 'id' does not exist on type 'T'.
  return new Map(items.map((item) => [item.id, item]));
}
void indexByIdNoConstraint;

// --- 2) T extends { id: string } ---
function indexById<T extends { id: string }>(items: readonly T[]): Map<string, T> {
  return new Map(items.map((item) => [item.id, item]));
}
const byId = indexById(products); // Map<string, Product>
console.log("--- indexById ---");
console.log("P-2 →", byId.get("P-2")?.name); // Product 의 name 을 바로 쓸 수 있습니다
// @ts-expect-error — { name: string } 에는 id 가 없어 제약을 만족하지 못합니다
indexById([{ name: "키보드" }]);

// --- 3) 제약 vs 그냥 매개변수 타입: 반환 타입의 차이 ---
function findPlain(items: readonly { id: string }[], id: string) {
  return items.find((item) => item.id === id); // 반환: { id: string } | undefined
}
function findGeneric<T extends { id: string }>(items: readonly T[], id: string) {
  return items.find((item) => item.id === id); // 반환: T | undefined
}
console.log("\n--- 제약 vs 매개변수 타입 ---");
// @ts-expect-error — 반환 타입이 { id: string } 이라 price 정보를 잃었습니다
console.log(findPlain(products, "P-1")?.price);
console.log("findGeneric(...)?.price =", findGeneric(products, "P-1")?.price);

// --- 4) K extends keyof T: 객체와 키를 함께 받기 ---
function pluck<T, K extends keyof T>(items: readonly T[], key: K): T[K][] {
  return items.map((item) => item[key]);
}
const prices = pluck(products, "price"); // number[]
const names = pluck(products, "name"); // string[]
console.log("\n--- pluck ---");
console.log("prices:", prices, "합계:", prices.reduce((a, b) => a + b, 0));
console.log("names :", names);
// @ts-expect-error — '"prise"' is not assignable to parameter of type '"id" | "name" | "price" | "tags"'.
pluck(products, "prise");

// 정렬 기준을 키 이름으로 받는 함수. 값이 number 나 string 인 키만 의미가 있지만,
// 여기서는 간단히 비교 연산자로 정렬합니다. 원본을 고치지 않도록 복사본을 정렬합니다.
function sortBy<T, K extends keyof T>(items: readonly T[], key: K): T[] {
  return [...items].sort((a, b) => (a[key] < b[key] ? -1 : a[key] > b[key] ? 1 : 0));
}
console.log("\n--- sortBy ---");
console.log("가격순:", sortBy(products, "price").map((p) => `${p.name}(${p.price})`).join(", "));
console.log("이름순:", sortBy(products, "name").map((p) => p.name).join(", "));

// --- 5) NoInfer: 이 자리는 추론에 쓰지 말고 검사만 ---
function pickStatus<T extends string>(allowed: readonly T[], value: string, fallback: NoInfer<T>): T {
  const found = allowed.find((s) => s === value);
  return found ?? fallback;
}
console.log("\n--- NoInfer ---");
console.log(pickStatus(["paid", "shipped"], "shipped", "paid"));
console.log(pickStatus(["paid", "shipped"], "unknown", "paid"));
// @ts-expect-error — "cancelled" 는 허용 목록("paid" | "shipped")에 없습니다
pickStatus(["paid", "shipped"], "x", "cancelled");
