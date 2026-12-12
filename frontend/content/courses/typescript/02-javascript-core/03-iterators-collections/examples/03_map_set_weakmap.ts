// Map, Set, WeakMap: 용도에 맞는 그릇 고르기
export {};

type Order = { id: string; customer: string; city: string; amount: number };

const orders: Order[] = [
  { id: "A-1001", customer: "김하늘", city: "서울", amount: 36000 },
  { id: "A-1002", customer: "이도윤", city: "부산", amount: 8500 },
  { id: "A-1003", customer: "김하늘", city: "서울", amount: 129000 },
  { id: "A-1004", customer: "박서연", city: "제주", amount: 54000 },
  { id: "A-1005", customer: "이도윤", city: "부산", amount: 12000 },
];

// --- 1) 객체를 사전으로 쓸 때의 함정 ---
console.log("--- 객체 사전의 함정 ---");
const countsObject: Record<string, number> = {};
const searchWords = ["키보드", "constructor", "키보드", "toString"]; // 사용자 검색어라고 가정
for (const word of searchWords) {
  // 넣은 적 없는 키인데 프로토타입 체인에서 함수가 발견됩니다.
  countsObject[word] = (countsObject[word] ?? 0) + 1;
}
console.log("객체로 센 결과:", countsObject);

const countsMap = new Map<string, number>();
for (const word of searchWords) {
  countsMap.set(word, (countsMap.get(word) ?? 0) + 1);
}
console.log("Map 으로 센 결과:", countsMap);

// --- 2) Map 기본 동작 ---
console.log("\n--- Map ---");
const stock = new Map<string, number>([
  ["KB-0087", 12],
  ["MS-0031", 0],
]);
stock.set("HD-0005", 3);
console.log("get(있는 키):", stock.get("KB-0087"), "/ get(없는 키):", stock.get("XX-0000"));
console.log("has('MS-0031'):", stock.has("MS-0031"), "← 값이 0 이어도 '있음'");
console.log("size:", stock.size);
for (const [sku, quantity] of stock) {
  console.log(`  ${sku}: ${quantity}개`); // 넣은 순서대로
}
console.log("품절 품목:", [...stock].filter(([, quantity]) => quantity === 0).map(([sku]) => sku));

// 고객별 매출 집계
const revenueByCustomer = new Map<string, number>();
for (const order of orders) {
  revenueByCustomer.set(order.customer, (revenueByCustomer.get(order.customer) ?? 0) + order.amount);
}
console.log("고객별 매출:", revenueByCustomer);

// 분류별로 묶기
const byCity = Map.groupBy(orders, (order) => order.city);
console.log("도시별 주문:", [...byCity].map(([city, list]) => `${city} ${list.length}건`).join(", "));

// ID 로 찾는 인덱스: find 를 반복하는 대신 한 번 만들어 두고 get 으로 찾습니다.
const orderById = new Map(orders.map((order) => [order.id, order]));
console.log("A-1004 →", orderById.get("A-1004")?.customer ?? "없음");

// JSON 으로 내보낼 때는 직접 변환합니다.
console.log("JSON.stringify(Map):", JSON.stringify(stock), "/ 변환 후:", JSON.stringify(Object.fromEntries(stock)));

// --- 3) Set ---
console.log("\n--- Set ---");
const cities = new Set(orders.map((order) => order.city));
console.log("배송 도시(중복 제거):", [...cities], "/ 개수:", cities.size);
console.log("제주 주문이 있는가:", cities.has("제주"), "/ 대구:", cities.has("대구"));

// 이미 처리한 주문 건너뛰기
const processed = new Set<string>();
const incoming = ["A-1001", "A-1002", "A-1001", "A-1003", "A-1002"];
const handled: string[] = [];
for (const id of incoming) {
  if (processed.has(id)) continue;
  processed.add(id);
  handled.push(id);
}
console.log("중복 요청을 걸러 낸 처리 순서:", handled);

// 객체는 참조로 비교됩니다.
const objectSet = new Set<{ id: string }>();
const same = { id: "A-1001" };
objectSet.add(same);
objectSet.add(same); // 같은 참조 → 무시
objectSet.add({ id: "A-1001" }); // 내용은 같지만 다른 객체 → 추가됨
console.log("객체 Set 의 크기:", objectSet.size, "← 내용이 아니라 참조로 구분");

// --- 4) WeakMap: 객체에 딸린 캐시 ---
console.log("\n--- WeakMap ---");
let computations = 0;
const labelCache = new WeakMap<Order, string>();

function shippingLabel(order: Order): string {
  const cached = labelCache.get(order);
  if (cached !== undefined) {
    return cached;
  }
  computations += 1; // 비용이 큰 계산이라고 가정
  const label = `[${order.city}] ${order.customer} (${order.id})`;
  labelCache.set(order, label);
  return label;
}

const firstOrder = orders[0]!;
console.log(shippingLabel(firstOrder));
console.log(shippingLabel(firstOrder));
console.log(shippingLabel(firstOrder));
console.log("세 번 호출했지만 실제 계산 횟수:", computations);
console.log("내용이 같은 다른 객체는 캐시되지 않음:", labelCache.has({ ...firstOrder }));
console.log("WeakMap 에는 size 와 순회가 없습니다:", "size" in labelCache, Symbol.iterator in labelCache);
// 주문 객체를 가리키는 곳이 없어지면, 캐시 항목도 가비지 컬렉터가 함께 회수할 수 있습니다.
