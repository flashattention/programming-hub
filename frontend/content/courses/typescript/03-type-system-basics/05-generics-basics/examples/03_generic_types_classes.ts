// 제네릭 타입·인터페이스·클래스
export {};

// --- 1) 제네릭 타입 별칭: 판별 유니온 + 타입 매개변수 ---
type ApiResult<T, E = string> = { ok: true; data: T } | { ok: false; error: E };

type Order = { id: string; amount: number };
type Customer = { id: string; name: string; grade: "basic" | "vip" };

// 가짜 API: 실제로는 네트워크 요청이 들어갈 자리입니다.
function fetchOrder(id: string): ApiResult<Order> {
  if (id === "A-1001") return { ok: true, data: { id, amount: 36000 } };
  return { ok: false, error: `주문 ${id} 를 찾을 수 없습니다` };
}
function fetchCustomer(id: string): ApiResult<Customer, { code: number; message: string }> {
  if (id === "C-1") return { ok: true, data: { id, name: "김하늘", grade: "vip" } };
  return { ok: false, error: { code: 404, message: "고객 없음" } };
}

// 어떤 ApiResult 든 받아 data 를 꺼내거나 기본값을 돌려주는 함수
function unwrapOr<T, E>(result: ApiResult<T, E>, fallback: T): T {
  return result.ok ? result.data : fallback;
}

console.log("--- ApiResult<T> ---");
const r1 = fetchOrder("A-1001");
if (r1.ok) console.log("주문 금액:", r1.data.amount); // data: Order
const r2 = fetchOrder("A-9999");
if (!r2.ok) console.log("오류:", r2.error); // error: string (기본값)
const r3 = fetchCustomer("C-2");
if (!r3.ok) console.log("오류 코드:", r3.error.code); // error: { code; message }
console.log("unwrapOr:", unwrapOr(fetchOrder("A-9999"), { id: "-", amount: 0 }));

// --- 2) 제네릭 인터페이스 ---
interface Page<T> {
  items: T[];
  nextCursor: string | null;
}
const page: Page<Order> = {
  items: [{ id: "A-1001", amount: 36000 }, { id: "A-1002", amount: 8500 }],
  nextCursor: "A-1002",
};
console.log("\n--- Page<Order> ---");
console.log(`${page.items.length}건, 다음 커서: ${page.nextCursor}`);

// --- 3) 제네릭 클래스: 인스턴스가 T 를 기억합니다 ---
class Queue<T> {
  #items: T[] = [];
  enqueue(item: T): void {
    this.#items.push(item);
  }
  dequeue(): T | undefined {
    return this.#items.shift();
  }
  get size(): number {
    return this.#items.length;
  }
}

type Job = { id: string; retries: number };
const jobs = new Queue<Job>(); // 빈 컬렉션은 추론할 재료가 없으니 명시합니다
jobs.enqueue({ id: "send-mail", retries: 0 });
jobs.enqueue({ id: "resize-image", retries: 1 });
// @ts-expect-error — string 은 Job 이 아닙니다
jobs.enqueue("send-mail");
console.log("\n--- Queue<Job> ---");
console.log("size:", jobs.size, "→ dequeue:", jobs.dequeue()?.id, "→ size:", jobs.size);

// --- 4) 제약이 있는 제네릭 클래스: 메모리 저장소 ---
class Repository<T extends { id: string }> {
  #rows = new Map<string, T>();

  save(row: T): void {
    this.#rows.set(row.id, row); // 제약 덕분에 row.id 를 쓸 수 있습니다
  }
  find(id: string): T | undefined {
    return this.#rows.get(id);
  }
  findAll(predicate: (row: T) => boolean = () => true): T[] {
    return [...this.#rows.values()].filter(predicate);
  }
}

const customers = new Repository<Customer>();
customers.save({ id: "C-1", name: "김하늘", grade: "vip" });
customers.save({ id: "C-2", name: "이도윤", grade: "basic" });
customers.save({ id: "C-3", name: "박서연", grade: "vip" });
console.log("\n--- Repository<Customer> ---");
console.log("C-2:", customers.find("C-2")?.name);
console.log("VIP:", customers.findAll((c) => c.grade === "vip").map((c) => c.name));

// @ts-expect-error — id 가 없는 타입으로는 Repository 를 만들 수 없습니다
const bad = new Repository<{ name: string }>();
void bad;
