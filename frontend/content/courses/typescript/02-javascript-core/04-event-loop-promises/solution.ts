// 실습: 이벤트 루프와 Promise
//
// 네 가지를 완성하세요.
//
// 1. 출력 순서 예측
//    scenarioA, scenarioB 를 실행했을 때 log 에 쌓이는 순서를 "실행해 보기 전에" 예측해
//    predictedA, predictedB 배열에 적으세요. (먼저 종이에 예측하고, 틀리면 왜 틀렸는지 본문으로 돌아가 확인하세요)
//
// 2. delay(ms, value)
//    ms 밀리초 뒤에 value 로 fulfilled 되는 Promise 를 돌려줍니다. (new Promise + setTimeout)
//
// 3. readStockAsync(sku)
//    에러 우선 콜백 API readStock(sku, callback) 을 Promise 로 감쌉니다.
//    - 성공하면 재고 수량으로 fulfilled, 실패하면 콜백이 준 Error 그대로 rejected
//
// 4. safeCheckoutTotal(orderId)
//    then 체이닝으로 결제 금액을 계산합니다.
//    - fetchOrder(orderId) 로 주문을 가져옵니다
//    - 주문이 취소(status === "cancelled")되었으면 Error 를 던집니다
//    - couponCode 가 있으면 fetchDiscountRate(couponCode) 로 할인율을 받아 amount * (1 - rate) 를 반올림(Math.round)합니다
//      couponCode 가 없으면 fetchDiscountRate 를 부르지 말고 amount 그대로입니다
//    - 어느 단계에서든 실패하면(주문 없음, 취소, 없는 쿠폰) null 로 fulfilled 되게 catch 로 복구합니다

import assert from "node:assert/strict";

type Order = { id: string; amount: number; status: "paid" | "cancelled"; couponCode?: string };
type Log = (message: string) => void;

// ---------- 1. 출력 순서 예측 ----------
function scenarioA(log: Log): void {
  log("주문 접수");
  setTimeout(() => log("영수증 메일 발송"), 0);
  Promise.resolve().then(() => log("재고 차감"));
  log("응답 전송");
}

function scenarioB(log: Log): void {
  setTimeout(() => {
    log("A");
    Promise.resolve().then(() => log("B"));
  }, 0);
  setTimeout(() => log("C"), 0);
  new Promise<void>((resolve) => {
    log("D");
    resolve();
  })
    .then(() => log("E"))
    .then(() => log("F"));
  queueMicrotask(() => log("G"));
  log("H");
}

const predictedA: string[] = ["주문 접수", "응답 전송", "재고 차감", "영수증 메일 발송"];
const predictedB: string[] = ["D", "H", "E", "G", "F", "A", "B", "C"];

// ---------- 2. delay ----------
function delay<T>(ms: number, value: T): Promise<T> {
  return new Promise((resolve) => setTimeout(() => resolve(value), ms));
}

// ---------- 3. 콜백 API 감싸기 ----------
const stockTable: Record<string, number> = { "KB-0087": 12, "MS-0031": 0 };
let readStockCalls = 0;

function readStock(sku: string, callback: (error: Error | null, quantity?: number) => void): void {
  readStockCalls += 1;
  setTimeout(() => {
    const quantity = stockTable[sku];
    if (quantity === undefined) callback(new Error(`알 수 없는 상품: ${sku}`));
    else callback(null, quantity);
  }, 5);
}

function readStockAsync(sku: string): Promise<number> {
  return new Promise((resolve, reject) => {
    readStock(sku, (error, quantity) => {
      if (error) reject(error);
      else resolve(quantity ?? 0);
    });
  });
}

// ---------- 4. then 체이닝 ----------
const orderTable: Record<string, Order> = {
  "A-1": { id: "A-1", amount: 36000, status: "paid" },
  "A-2": { id: "A-2", amount: 50000, status: "paid", couponCode: "WELCOME10" },
  "A-3": { id: "A-3", amount: 19900, status: "paid", couponCode: "VIP15" },
  "A-4": { id: "A-4", amount: 80000, status: "cancelled" },
  "A-5": { id: "A-5", amount: 42000, status: "paid", couponCode: "EXPIRED" },
};
const couponTable: Record<string, number> = { WELCOME10: 0.1, VIP15: 0.15 };
let discountCalls = 0;

function fetchOrder(id: string): Promise<Order> {
  return delay(3, null).then(() => {
    const order = orderTable[id];
    if (!order) throw new Error(`주문 ${id} 없음`);
    return order;
  });
}

function fetchDiscountRate(code: string): Promise<number> {
  discountCalls += 1;
  return delay(3, null).then(() => {
    const rate = couponTable[code];
    if (rate === undefined) throw new Error(`쿠폰 ${code} 없음`);
    return rate;
  });
}

function safeCheckoutTotal(orderId: string): Promise<number | null> {
  return fetchOrder(orderId)
    .then((order) => {
      if (order.status === "cancelled") throw new Error(`주문 ${orderId} 는 취소되었습니다`);
      if (!order.couponCode) return order.amount;
      return fetchDiscountRate(order.couponCode).then((rate) => Math.round(order.amount * (1 - rate)));
    })
    .catch(() => null);
}

// ---- 자가 채점 (이 아래는 수정하지 마세요)
// (채점 코드는 다음 강의에서 배울 await 를 씁니다. "Promise 가 끝날 때까지 기다린다"로 읽으면 됩니다)
function runScenario(scenario: (log: Log) => void): Promise<string[]> {
  const logs: string[] = [];
  scenario((message) => logs.push(message));
  return new Promise((resolve) => setTimeout(() => resolve(logs), 30));
}

// 1. 예측 (정답이 화면에 드러나지 않도록 diff 없이 비교합니다)
function same(a: string[], b: string[]): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}
const actualA = await runScenario(scenarioA);
assert.ok(same(predictedA, actualA), `scenarioA 예측이 틀렸습니다. 동기 코드 → 마이크로태스크(then) → 태스크(setTimeout) 순서를 떠올려 보세요`);
const actualB = await runScenario(scenarioB);
assert.equal(predictedB.length, 8, "scenarioB 는 log 를 8번 호출합니다. 8개를 모두 적으세요");
assert.ok(same(predictedB.slice(0, 2), actualB.slice(0, 2)), "scenarioB: 동기로 실행되는 두 개가 먼저입니다. new Promise 의 executor 는 즉시 실행된다는 점을 기억하세요");
assert.ok(same(predictedB.slice(0, 5), actualB.slice(0, 5)), "scenarioB: 마이크로태스크 순서가 틀렸습니다. 두 번째 then(F)은 첫 then(E)이 끝나야 큐에 들어갑니다");
assert.ok(same(predictedB, actualB), "scenarioB: 타이머 콜백 순서가 틀렸습니다. 타이머 콜백 하나가 끝나면 그 안에서 생긴 마이크로태스크를 먼저 비웁니다");

// 2. delay
const delayed = delay(30, "늦게");
assert.ok(delayed instanceof Promise, "delay 는 Promise 를 돌려줘야 합니다");
const raceLog: string[] = [];
setTimeout(() => raceLog.push("10ms 타이머"), 10);
delayed.then((value) => raceLog.push(value));
await delay(60, null);
assert.deepEqual(raceLog, ["10ms 타이머", "늦게"], "delay(30, ...) 는 30ms 뒤에 fulfilled 되어야 합니다. 즉시 resolve 하지 말고 setTimeout 안에서 resolve 하세요");
assert.deepEqual(await delay(0, { id: "A-1" }), { id: "A-1" }, "delay 는 넘겨받은 value 로 fulfilled 되어야 합니다");

// 3. readStockAsync
readStockCalls = 0;
assert.equal(await readStockAsync("KB-0087"), 12, "KB-0087 의 재고는 12 입니다");
assert.equal(await readStockAsync("MS-0031"), 0, "재고가 0 인 상품도 0 으로 fulfilled 되어야 합니다");
assert.equal(readStockCalls, 2, "readStockAsync 는 readStock 을 실제로 호출해야 합니다");
await assert.rejects(readStockAsync("XX-9999"), { message: "알 수 없는 상품: XX-9999" }, "readStock 이 에러를 주면 그 Error 로 rejected 되어야 합니다");

// 4. safeCheckoutTotal
discountCalls = 0;
assert.equal(await safeCheckoutTotal("A-1"), 36000, "쿠폰이 없는 A-1 은 36000 원입니다");
assert.equal(discountCalls, 0, "쿠폰이 없는 주문은 fetchDiscountRate 를 부르지 않아야 합니다");
assert.equal(await safeCheckoutTotal("A-2"), 45000, "A-2 는 50000 원에 10% 할인 → 45000 원입니다");
assert.equal(await safeCheckoutTotal("A-3"), 16915, "A-3 은 19900 원에 15% 할인 → 반올림 16915 원입니다. fetchDiscountRate 의 Promise 를 return 했는지 확인하세요");
assert.equal(await safeCheckoutTotal("A-4"), null, "취소된 주문은 null 이어야 합니다 (then 안에서 throw → catch 에서 null)");
assert.equal(await safeCheckoutTotal("A-404"), null, "없는 주문은 null 이어야 합니다");
assert.equal(await safeCheckoutTotal("A-5"), null, "없는 쿠폰이면 null 이어야 합니다");
assert.equal(discountCalls, 3, "쿠폰이 있는 주문(A-2, A-3, A-5)에서만 fetchDiscountRate 를 불러야 합니다");

console.log("✅ 모든 테스트 통과!");
