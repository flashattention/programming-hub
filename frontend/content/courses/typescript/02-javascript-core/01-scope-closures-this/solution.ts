// 정답: 클로저와 this
//
// 네 가지를 완성하세요.
//
// 1. createOrderNumberer(prefix, start = 1)
//    호출할 때마다 다음 주문 번호 문자열을 돌려주는 함수를 만듭니다.
//    - 형식: `${prefix}-${번호}` (번호는 start 부터 1씩 증가)
//    - 예: const next = createOrderNumberer("ORD"); next() → "ORD-1", next() → "ORD-2"
//    - 발급기마다 번호가 독립적이어야 합니다
//
// 2. once(action)
//    action 을 최대 한 번만 실행하는 함수를 돌려줍니다.
//    두 번째 호출부터는 action 을 실행하지 않고 첫 실행의 결과를 그대로 돌려줍니다.
//
// 3. memoize(compute)
//    같은 key 로 다시 호출하면 compute 를 실행하지 않고 저장해 둔 결과를 돌려줍니다.
//    - 결과가 0 인 경우도 캐시되어야 합니다 (cache.has 로 확인하세요)
//    - memoize 를 호출할 때마다 캐시는 따로여야 합니다
//
// 4. createLogger(prefix)
//    { log, lines } 를 가진 객체를 돌려줍니다.
//    - log(message): `${prefix} ${message}` 를 내부 목록에 추가
//    - lines(): 지금까지 기록한 줄의 "복사본" 배열
//    - log 를 객체에서 떼어 내 넘겨도 동작해야 합니다: ["a", "b"].forEach(logger.log)
//      → this 를 쓰지 말고 클로저 변수를 쓰세요

import assert from "node:assert/strict";

type Logger = { log: (message: string) => void; lines: () => string[] };

function createOrderNumberer(prefix: string, start = 1): () => string {
  let next = start; // createOrderNumberer 를 호출할 때마다 새로 만들어지는 비공개 상태
  return () => {
    const issued = `${prefix}-${next}`;
    next += 1;
    return issued;
  };
}

function once(action: () => number): () => number {
  let done = false; // 결과값이 아니라 "실행했는가"를 따로 기억합니다(결과가 0 일 수도 있으므로)
  let result = 0;
  return () => {
    if (!done) {
      result = action();
      done = true;
    }
    return result;
  };
}

function memoize(compute: (key: string) => number): (key: string) => number {
  const cache = new Map<string, number>(); // memoize 호출마다 따로 생기는 캐시
  return (key) => {
    const cached = cache.get(key);
    if (cached !== undefined) {
      return cached; // 0 도 undefined 가 아니므로 캐시된 값으로 취급됩니다
    }
    const value = compute(key);
    cache.set(key, value);
    return value;
  };
}

function createLogger(prefix: string): Logger {
  const stored: string[] = []; // 밖에서 접근할 수 없는 클로저 변수
  return {
    // this 를 쓰지 않으므로 어떻게 호출하든 동작합니다.
    log: (message) => {
      stored.push(`${prefix} ${message}`);
    },
    lines: () => [...stored],
  };
}

const demo = createOrderNumberer("ORD");
console.log(demo(), demo(), demo());

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const nextOrd = createOrderNumberer("ORD");
assert.equal(nextOrd(), "ORD-1", "첫 호출은 \"ORD-1\" 이어야 합니다");
assert.equal(nextOrd(), "ORD-2", "두 번째 호출은 \"ORD-2\" 여야 합니다. 클로저 변수를 증가시키세요");
assert.equal(nextOrd(), "ORD-3", "세 번째 호출은 \"ORD-3\" 이어야 합니다");
const nextCs = createOrderNumberer("CS", 100);
assert.equal(nextCs(), "CS-100", "start 를 주면 그 번호부터 시작해야 합니다");
assert.equal(nextCs(), "CS-101", "start 부터 1씩 증가해야 합니다");
assert.equal(nextOrd(), "ORD-4", "발급기마다 번호가 독립적이어야 합니다 (모듈 최상위 변수를 공유하면 안 됩니다)");

let runs = 0;
const init = once(() => {
  runs += 1;
  return runs * 10;
});
assert.equal(runs, 0, "once 를 만들기만 해서는 action 이 실행되면 안 됩니다");
assert.equal(init(), 10, "첫 호출은 action 의 결과를 돌려줘야 합니다");
assert.equal(init(), 10, "두 번째 호출은 첫 결과를 그대로 돌려줘야 합니다");
assert.equal(init(), 10, "세 번째 호출도 첫 결과여야 합니다");
assert.equal(runs, 1, "action 은 정확히 한 번만 실행되어야 합니다");
let zeroRuns = 0;
const zero = once(() => {
  zeroRuns += 1;
  return 0;
});
zero();
zero();
assert.equal(zeroRuns, 1, "결과가 0 이어도 한 번만 실행해야 합니다 (결과값이 아니라 실행 여부를 기억하세요)");

let computeCalls = 0;
const feeByZip = memoize((zip) => {
  computeCalls += 1;
  return zip.startsWith("63") ? 6000 : zip.startsWith("00") ? 0 : 3000;
});
assert.equal(feeByZip("06236"), 3000, "memoize 한 함수는 compute 의 결과를 돌려줘야 합니다");
assert.equal(feeByZip("63309"), 6000, "다른 key 는 따로 계산해야 합니다");
assert.equal(feeByZip("06236"), 3000, "같은 key 는 같은 결과를 돌려줘야 합니다");
assert.equal(feeByZip("63309"), 6000, "같은 key 는 같은 결과를 돌려줘야 합니다");
assert.equal(computeCalls, 2, "서로 다른 key 가 2개이므로 compute 는 2번만 호출되어야 합니다");
feeByZip("00001");
feeByZip("00001");
assert.equal(computeCalls, 3, "결과가 0 인 key 도 캐시되어야 합니다. cache.get(key) 의 참/거짓이 아니라 cache.has(key) 로 확인하세요");
let otherCalls = 0;
const other = memoize(() => {
  otherCalls += 1;
  return 1;
});
other("06236");
assert.equal(otherCalls, 1, "memoize 를 호출할 때마다 캐시는 따로여야 합니다 (캐시를 함수 밖에 두면 안 됩니다)");

const orderLogger = createLogger("[주문]");
orderLogger.log("결제 완료");
assert.deepEqual(orderLogger.lines(), ["[주문] 결제 완료"], "log 는 `${prefix} ${message}` 를 기록해야 합니다");
const detachedLog = orderLogger.log;
assert.doesNotThrow(() => detachedLog("배송 시작"), "log 를 떼어 내 호출해도 동작해야 합니다. this 대신 클로저 변수를 쓰세요");
assert.doesNotThrow(() => ["배송 중", "배송 완료"].forEach((message) => detachedLog(message)), "떼어 낸 log 를 콜백 안에서 호출해도 동작해야 합니다");
assert.deepEqual(
  orderLogger.lines(),
  ["[주문] 결제 완료", "[주문] 배송 시작", "[주문] 배송 중", "[주문] 배송 완료"],
  "떼어 낸 log 로 기록한 줄도 같은 목록에 쌓여야 합니다",
);
const detachedLines = orderLogger.lines;
assert.equal(detachedLines().length, 4, "lines 도 떼어 내 호출할 수 있어야 합니다");
orderLogger.lines().push("몰래 추가");
assert.equal(orderLogger.lines().length, 4, "lines() 는 내부 배열의 복사본을 돌려줘야 합니다 ([...lines])");
assert.deepEqual(Object.keys(orderLogger).sort(), ["lines", "log"], "돌려주는 객체에는 log 와 lines 만 있어야 합니다. 줄 목록은 클로저 안에 숨기세요");
const csLogger = createLogger("[문의]");
csLogger.log("접수");
assert.deepEqual(csLogger.lines(), ["[문의] 접수"], "로거마다 줄 목록이 독립적이어야 합니다");
console.log("✅ 모든 테스트 통과!");
