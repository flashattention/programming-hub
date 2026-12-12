// 실습: 첫 TypeScript 코드 완성하기
//
// 문구점 주문 금액을 계산하는 작은 프로그램입니다. TODO 세 곳을 채우세요.
//
// 1. shopName 에 가게 이름을 넣으세요. 빈 문자열만 아니면 됩니다.
// 2. totalPrice(price, quantity) 가 "단가 × 수량" 을 돌려주게 하세요.
// 3. needsShippingFee(total) 가 "합계가 30000원 미만이면 true, 아니면 false" 를 돌려주게 하세요.
//    (비교 연산자 < 를 쓰면 됩니다. 예: 5 < 10 은 true)
//
// 실행하면 먼저 타입 검사가 돌고, 통과하면 아래 '자가 채점' 구역이 결과를 확인합니다.

import assert from "node:assert/strict";

// 1. TODO: 가게 이름을 넣으세요.
const shopName: string = "";

// 2. TODO: 단가 × 수량을 돌려주세요.
function totalPrice(price: number, quantity: number): number {
  return 0;
}

// 3. TODO: 합계가 30000원 미만이면 true 를 돌려주세요.
function needsShippingFee(total: number): boolean {
  return false;
}

console.log("가게:", shopName);
console.log("볼펜 1500원 × 4 =", totalPrice(1500, 4));
console.log("배송비 필요?", needsShippingFee(totalPrice(1500, 4)));

// ---- 자가 채점 (이 아래는 수정하지 마세요)
assert.ok(shopName.length > 0, "shopName 에 가게 이름(빈 문자열이 아닌 값)을 넣으세요");
assert.equal(totalPrice(1500, 4), 6000, "totalPrice(1500, 4) 는 6000 이어야 합니다. price * quantity 를 돌려주세요");
assert.equal(totalPrice(12000, 3), 36000, "totalPrice(12000, 3) 은 36000 이어야 합니다");
assert.equal(totalPrice(990, 0), 0, "수량이 0 이면 합계도 0 이어야 합니다");
assert.equal(needsShippingFee(6000), true, "합계 6000원은 30000원 미만이므로 배송비가 필요합니다(true)");
assert.equal(needsShippingFee(29999), true, "합계 29999원은 30000원 미만입니다(true)");
assert.equal(needsShippingFee(30000), false, "합계가 정확히 30000원이면 배송비가 필요 없습니다(false). '미만'은 30000 을 포함하지 않습니다");
assert.equal(needsShippingFee(45000), false, "합계 45000원은 배송비가 필요 없습니다(false)");
console.log("✅ 모든 테스트 통과!");
