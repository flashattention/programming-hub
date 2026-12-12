// then 체이닝과 에러 전파
export {};

type Order = { id: string; amount: number; status: "paid" | "cancelled" };

const orders: Record<string, Order> = {
  "A-1": { id: "A-1", amount: 36000, status: "paid" },
  "A-2": { id: "A-2", amount: 8500, status: "cancelled" },
};

function wait(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function fetchOrder(id: string): Promise<Order> {
  return wait(5).then(() => {
    const order = orders[id];
    if (!order) throw new Error(`주문 ${id} 없음`);   // then 안에서 throw → 다음 Promise 가 rejected
    return order;
  });
}

function fetchShippingFee(amount: number): Promise<number> {
  return wait(5).then(() => (amount >= 30000 ? 0 : 3000));
}

// --- 1) then 은 "새 Promise" 를 돌려준다: 반환값이 다음 단계로 ---
console.log("--- 1) 체이닝 ---");
function totalWithShipping(id: string): Promise<string> {
  return fetchOrder(id)
    .then((order) => {
      if (order.status === "cancelled") throw new Error(`주문 ${id} 는 취소되었습니다`);
      // Promise 를 return 하면, 그 Promise 가 끝날 때까지 다음 then 이 기다립니다
      return fetchShippingFee(order.amount).then((fee) => order.amount + fee);
    })
    .then((total) => `${id}: ${total.toLocaleString("ko-KR")}원`)
    .catch((error: unknown) => `${id}: 실패 (${(error as Error).message})`) // 앞 단계 어디서 실패해도 여기로
    .finally(() => console.log(`  [finally] ${id} 처리 끝`));               // 성공·실패 상관없이 실행
}

console.log(await totalWithShipping("A-1"));
console.log(await totalWithShipping("A-2"));
console.log(await totalWithShipping("A-404"));

// --- 2) 흔한 실수: then 안에서 return 을 빼먹기 ---
console.log("\n--- 2) return 을 빼먹으면 ---");
const log: string[] = [];
await Promise.resolve()
  .then(() => {
    wait(10).then(() => log.push("배송비 조회 끝"));   // return 없음! 아무도 기다리지 않음
  })
  .then(() => log.push("다음 단계 시작"));
await wait(20);
console.log(log.join(" → "), " ← 순서가 뒤집혔습니다");

const log2: string[] = [];
await Promise.resolve()
  .then(() => {
    return wait(10).then(() => log2.push("배송비 조회 끝"));  // return 함
  })
  .then(() => log2.push("다음 단계 시작"));
console.log(log2.join(" → "), " ← return 하면 기다립니다");

// --- 3) catch 는 복구 지점: catch 뒤의 then 은 다시 성공 경로 ---
console.log("\n--- 3) catch 로 복구하기 ---");
const fee = await fetchShippingFee(-1)
  .then((f) => {
    if (f > 0) throw new Error("배송비 서버 오류(가정)");
    return f;
  })
  .catch(() => 3000)                     // 기본 배송비로 복구
  .then((f) => `배송비 ${f}원으로 진행`);  // catch 뒤의 then 은 다시 정상 실행
console.log(fee);

// --- 4) 처리되지 않은 거부(unhandled rejection) ---
console.log("\n--- 4) unhandled rejection ---");
// Node 15 이상에서는 아무도 catch 하지 않은 거부가 생기면 프로세스가 종료됩니다.
// 여기서는 보여 주기 위해 전역 핸들러를 잠시 달아 둡니다.
process.once("unhandledRejection", (reason) => {
  console.log("잡히지 않은 거부 발견:", (reason as Error).message, "— 실제 서버라면 프로세스가 죽습니다");
});
fetchOrder("A-404").then((o) => console.log(o.id));   // catch 가 없음
await wait(30);
