// Promise 의 세 가지 상태와, 콜백 API 를 Promise 로 감싸기
export {};

type Customer = { id: string; name: string; grade: "basic" | "vip" };

// --- 1) executor 는 즉시(동기로) 실행된다 ---
console.log("--- 1) executor 는 동기 실행 ---");
console.log("A. Promise 만들기 전");
const p = new Promise<string>((resolve) => {
  console.log("B. executor 안 — new Promise 를 호출하는 순간 실행됩니다");
  resolve("완료");
});
p.then((value) => console.log("D. then 콜백:", value, "(마이크로태스크라 동기 코드보다 늦음)"));
console.log("C. Promise 만든 뒤");
await p;

// --- 2) 한 번 정해진 상태는 바뀌지 않는다 ---
console.log("\n--- 2) settled 는 한 번뿐 ---");
const once = new Promise<number>((resolve, reject) => {
  resolve(1);
  resolve(2);                         // 무시됨
  reject(new Error("늦은 실패"));      // 무시됨
});
once.then((v) => console.log("결과:", v, "— 두 번째 resolve 와 reject 는 무시됩니다"));
await once;

// --- 3) 상태 관찰하기 ---
console.log("\n--- 3) pending → fulfilled / rejected ---");
function describe(promise: Promise<unknown>, label: string): void {
  let state = "pending";
  promise.then(
    () => { state = "fulfilled"; },
    () => { state = "rejected"; },
  );
  console.log(`${label}: 만든 직후 상태 = ${state}`);
  setTimeout(() => console.log(`${label}: 50ms 뒤 상태 = ${state}`), 50);
}
describe(new Promise((resolve) => setTimeout(resolve, 10)), "10ms 뒤 성공");
describe(new Promise((_, reject) => setTimeout(() => reject(new Error("timeout")), 10)), "10ms 뒤 실패");
await new Promise((resolve) => setTimeout(resolve, 60));

// --- 4) 콜백 스타일 API 를 Promise 로 감싸기 ---
console.log("\n--- 4) 콜백 API → Promise ---");
const db: Record<string, Customer> = {
  "C-1": { id: "C-1", name: "김하늘", grade: "vip" },
};

// Node 의 오래된 API 들이 쓰는 "에러 우선 콜백(error-first callback)" 모양
function findCustomer(id: string, callback: (error: Error | null, customer?: Customer) => void): void {
  setTimeout(() => {
    const customer = db[id];
    if (customer) callback(null, customer);
    else callback(new Error(`고객 ${id} 를 찾을 수 없습니다`));
  }, 5);
}

function findCustomerAsync(id: string): Promise<Customer> {
  return new Promise((resolve, reject) => {
    findCustomer(id, (error, customer) => {
      if (error || !customer) reject(error ?? new Error("알 수 없는 오류"));
      else resolve(customer);
    });
  });
}

findCustomerAsync("C-1").then((c) => console.log("찾음:", c.name, c.grade));
findCustomerAsync("C-9").then(
  (c) => console.log("찾음:", c.name),
  (error: unknown) => console.log("실패:", (error as Error).message),
);
await new Promise((resolve) => setTimeout(resolve, 20));

// --- 5) 이미 정해진 Promise 만들기와 Promise.withResolvers ---
console.log("\n--- 5) Promise.resolve / reject / withResolvers ---");
Promise.resolve(42).then((v) => console.log("Promise.resolve:", v));
Promise.reject(new Error("거절")).catch((e: Error) => console.log("Promise.reject →", e.message));

// resolve/reject 를 밖으로 꺼내 쓰고 싶을 때 (이벤트를 Promise 로 바꿀 때 유용)
const { promise: paid, resolve: markPaid } = Promise.withResolvers<string>();
setTimeout(() => markPaid("PAY-7781"), 5);
console.log("결제 대기 중...");
console.log("결제 완료:", await paid);
