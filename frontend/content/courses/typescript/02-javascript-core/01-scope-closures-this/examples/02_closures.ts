// 클로저: 함수는 자신이 만들어진 스코프의 변수를 계속 붙잡습니다
export {};

// --- 독립된 상태를 가진 카운터 ---
function createCounter(prefix: string, start = 1): () => string {
  let next = start; // 밖에서는 접근할 수 없는 비공개 상태
  return () => {
    const issued = `${prefix}-${String(next).padStart(4, "0")}`;
    next += 1;
    return issued;
  };
}

const nextOrderNo = createCounter("ORD");
const nextTicketNo = createCounter("CS", 100);

console.log("--- 카운터 두 개는 서로 다른 스코프를 붙잡습니다 ---");
console.log(nextOrderNo(), nextOrderNo(), nextOrderNo());
console.log(nextTicketNo(), nextTicketNo());
console.log(nextOrderNo(), "← 주문 번호는 이어서 증가");

// --- 값이 아니라 "변수"를 붙잡습니다 ---
console.log("\n--- 변수를 붙잡는다 ---");
let stock = 5;
const stockMessage = () => `재고 ${stock}개`; // stock 의 현재 값이 아니라 변수 stock 에 연결
console.log(stockMessage());
stock = 2;
console.log(stockMessage(), "← 나중에 바뀐 값이 보입니다");

// --- 여러 함수가 같은 스코프를 공유할 수 있습니다 ---
function createCart() {
  const items: { name: string; price: number }[] = [];
  return {
    add: (name: string, price: number) => {
      items.push({ name, price });
    },
    total: () => items.reduce((sum, item) => sum + item.price, 0),
    names: () => items.map((item) => item.name),
  };
}
console.log("\n--- 같은 스코프를 공유하는 함수들 ---");
const cart = createCart();
cart.add("키보드", 89000);
cart.add("마우스", 32000);
const { total } = cart; // 떼어 내도 됩니다. this 가 아니라 클로저 변수를 쓰기 때문입니다.
console.log(cart.names(), "합계:", total());

// --- once: 한 번만 실행 ---
function once(action: () => string): () => string {
  let done = false;
  let result = "";
  return () => {
    if (!done) {
      result = action();
      done = true;
    }
    return result;
  };
}
console.log("\n--- once ---");
let paymentRequests = 0;
const requestPayment = once(() => {
  paymentRequests += 1;
  return `결제 요청 #${paymentRequests}`;
});
console.log(requestPayment(), "/", requestPayment(), "/", requestPayment());
console.log("실제 실행 횟수:", paymentRequests);

// --- memoize: 같은 입력은 다시 계산하지 않기 ---
function memoize(compute: (key: string) => number): (key: string) => number {
  const cache = new Map<string, number>();
  return (key) => {
    if (!cache.has(key)) {
      cache.set(key, compute(key));
    }
    return cache.get(key)!;
  };
}
console.log("\n--- memoize ---");
let lookups = 0;
const slowShippingFee = (zip: string): number => {
  lookups += 1; // 느린 조회(외부 API 호출 등)라고 가정
  return zip.startsWith("63") ? 6000 : 3000; // 63xxx 는 제주
};
const shippingFee = memoize(slowShippingFee);
for (const zip of ["06236", "63309", "06236", "06236", "63309"]) {
  console.log(`우편번호 ${zip} → ${shippingFee(zip)}원`);
}
console.log("조회 5번 중 실제 계산 횟수:", lookups);
