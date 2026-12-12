// 정답: 주문 계산 함수 만들기
//
// 다섯 개의 함수를 완성하세요. 매개변수 목록은 대부분 적혀 있고, 본문을 채우면 됩니다.
//
// 1. shippingFee(subtotal, region)
//    - 소계가 50000원 이상이면 0
//    - 아니면 지역에 따라: "domestic" 3000, "jeju" 6000
//    - region 을 생략하면 "domestic" 으로 계산합니다 → 기본값을 주세요
//
// 2. greeting(name, title)
//    - title 이 있으면 "김하늘 팀장님, 안녕하세요.", 없으면 "김하늘님, 안녕하세요."
//    - title 은 선택 매개변수라서 함수 안에서 string | undefined 입니다
//
// 3. sum(...prices)
//    - 넘겨받은 모든 숫자의 합. 인자가 없으면 0 (나머지 매개변수는 이미 적혀 있습니다)
//
// 4. applyDiscount(price, rule)
//    - rule 은 "가격을 받아 할인된 가격을 돌려주는 함수"(DiscountRule)
//    - rule 을 적용한 값을 Math.round 로 반올림해 돌려줍니다. 단, 0 보다 작아지면 0
//
// 5. percentOff(percent)
//    - "percent% 할인" 규칙(DiscountRule)을 만들어 돌려줍니다
//    - 예: percentOff(10)(20000) → 18000

import assert from "node:assert/strict";

type DiscountRule = (price: number) => number;

// 기본값이 있으면 타입(string)은 추론되고, 본문에서 undefined 를 걱정하지 않아도 됩니다.
function shippingFee(subtotal: number, region = "domestic"): number {
  if (subtotal >= 50000) {
    return 0;
  }
  return region === "jeju" ? 6000 : 3000;
}

// 선택 매개변수 title 의 타입은 함수 안에서 string | undefined 입니다.
function greeting(name: string, title?: string): string {
  const who = title === undefined ? name : `${name} ${title}`;
  return `${who}님, 안녕하세요.`;
}

// 나머지 매개변수: 넘어온 인자들이 배열로 모입니다.
function sum(...prices: number[]): number {
  let total = 0;
  for (const price of prices) {
    total += price;
  }
  return total;
}

// 고차 함수: 할인 방법은 모르고, 적용·반올림·하한선이라는 틀만 압니다.
function applyDiscount(price: number, rule: DiscountRule): number {
  return Math.max(Math.round(rule(price)), 0);
}

// 함수를 돌려주는 함수: 돌려준 함수는 percent 를 기억합니다.
function percentOff(percent: number): DiscountRule {
  return (price) => price * (1 - percent / 100);
}

console.log(shippingFee(12000), shippingFee(12000, "jeju"));
console.log(greeting("김하늘"), "/", greeting("김하늘", "팀장"));
console.log(sum(1500, 3000, 12000));
console.log(applyDiscount(20000, percentOff(10)));

// ---- 자가 채점 (이 아래는 수정하지 마세요)
assert.equal(shippingFee(12000), 3000, "region 을 생략하면 domestic(3000원)으로 계산해야 합니다");
assert.equal(shippingFee(12000, "domestic"), 3000, "domestic 배송비는 3000원입니다");
assert.equal(shippingFee(12000, "jeju"), 6000, "jeju 배송비는 6000원입니다");
assert.equal(shippingFee(50000, "jeju"), 0, "소계가 50000원 이상이면 지역과 관계없이 무료입니다");
assert.equal(shippingFee(49999), 3000, "49999원은 무료 배송 기준(50000원 이상)에 못 미칩니다");
assert.equal(shippingFee(80000), 0, "소계 80000원은 무료 배송입니다");

assert.equal(greeting("김하늘"), "김하늘님, 안녕하세요.", "title 이 없으면 \"김하늘님, 안녕하세요.\" 여야 합니다");
assert.equal(greeting("김하늘", "팀장"), "김하늘 팀장님, 안녕하세요.", "title 이 있으면 \"김하늘 팀장님, 안녕하세요.\" 여야 합니다");
assert.equal(greeting("이도윤", "고객"), "이도윤 고객님, 안녕하세요.", "다른 이름과 호칭에도 동작해야 합니다");

assert.equal(sum(), 0, "인자가 없으면 합계는 0 입니다");
assert.equal(sum(1500), 1500, "인자가 하나면 그 값이 합계입니다");
assert.equal(sum(1500, 3000, 12000), 16500, "sum(1500, 3000, 12000) 은 16500 이어야 합니다");
assert.equal(sum(...[1, 2, 3, 4, 5]), 15, "배열을 펼쳐 넘겨도 동작해야 합니다");

assert.equal(applyDiscount(20000, (p) => p * 0.9), 18000, "rule 을 호출한 결과를 돌려줘야 합니다");
assert.equal(applyDiscount(19990, (p) => p * 0.9), 17991, "결과는 Math.round 로 반올림해야 합니다");
assert.equal(applyDiscount(2000, (p) => p - 3000), 0, "할인 결과가 음수면 0 이어야 합니다");
let calls = 0;
applyDiscount(1000, (p) => {
  calls += 1;
  return p;
});
assert.equal(calls, 1, "rule 은 정확히 한 번 호출해야 합니다");

assert.equal(typeof percentOff(10), "function", "percentOff 는 함수를 돌려줘야 합니다");
assert.equal(percentOff(10)(20000), 18000, "percentOff(10)(20000) 은 18000 이어야 합니다");
assert.equal(percentOff(25)(8000), 6000, "percentOff(25)(8000) 은 6000 이어야 합니다");
assert.equal(percentOff(0)(8000), 8000, "0% 할인은 가격이 그대로여야 합니다");
assert.equal(applyDiscount(15000, percentOff(20)), 12000, "percentOff 로 만든 규칙을 applyDiscount 에 넘길 수 있어야 합니다");
console.log("✅ 모든 테스트 통과!");
