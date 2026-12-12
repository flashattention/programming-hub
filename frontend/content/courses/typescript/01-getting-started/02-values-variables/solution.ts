// 정답: 주문 입력값 다루기
//
// 쇼핑몰 주문 화면에서 쓰는 작은 함수 네 개를 완성하세요. 각 함수의 `return` 줄을 고치면 됩니다.
//
// 1. formatPrice(won)
//    금액(정수)을 "36,000원" 형식의 문자열로 만듭니다.
//    힌트: won.toLocaleString("ko-KR") 과 템플릿 문자열
//
// 2. displayName(nickname)
//    닉네임이 null 이나 undefined 이면 "손님" 을, 아니면 닉네임을 그대로 돌려줍니다.
//    주의: 빈 문자열 "" 은 '없는 값'이 아닙니다. 그대로 "" 을 돌려줘야 합니다. (|| 가 아니라 ??)
//
// 3. isSameCode(a, b)
//    상품 코드 두 개가 같은지 비교합니다. 앞뒤 공백과 대소문자 차이는 무시합니다.
//    예: isSameCode(" kb-0087", "KB-0087 ") → true
//
// 4. parseQuantity(input)
//    입력 칸의 문자열을 수량(1 이상의 정수)으로 바꿉니다. 올바르지 않으면 null 을 돌려줍니다.
//    - 앞뒤 공백은 무시합니다: " 3 " → 3
//    - 빈 문자열, 숫자가 아닌 값, 소수, 0 이하의 값은 null
//    힌트: trim(), Number(), Number.isInteger()
//          Number("") 은 0 이고, Number("3개") 는 NaN 입니다.

import assert from "node:assert/strict";

function formatPrice(won: number): string {
  return `${won.toLocaleString("ko-KR")}원`;
}

function displayName(nickname: string | null | undefined): string {
  // ?? 는 null/undefined 일 때만 오른쪽 값을 고릅니다. 빈 문자열은 그대로 통과합니다.
  return nickname ?? "손님";
}

function isSameCode(a: string, b: string): boolean {
  return a.trim().toUpperCase() === b.trim().toUpperCase();
}

function parseQuantity(input: string): number | null {
  const trimmed = input.trim();
  if (trimmed === "") {
    return null; // Number("") 은 0 이 되므로 먼저 걸러 냅니다
  }
  const value = Number(trimmed); // 숫자가 아니면 NaN
  if (!Number.isInteger(value) || value < 1) {
    return null; // NaN 과 소수는 isInteger 에서 걸러집니다
  }
  return value;
}

console.log(formatPrice(36000));
console.log(displayName(null), displayName("하늘"));
console.log(isSameCode(" kb-0087", "KB-0087 "));
console.log(parseQuantity(" 3 "), parseQuantity("세 개"));

// ---- 자가 채점 (이 아래는 수정하지 마세요)
assert.equal(formatPrice(36000), "36,000원", "formatPrice(36000) 은 \"36,000원\" 이어야 합니다");
assert.equal(formatPrice(1234567), "1,234,567원", "formatPrice(1234567) 은 \"1,234,567원\" 이어야 합니다");
assert.equal(formatPrice(900), "900원", "세 자리 이하 금액에는 쉼표가 없어야 합니다");
assert.equal(formatPrice(0), "0원", "formatPrice(0) 은 \"0원\" 이어야 합니다");

assert.equal(displayName("하늘"), "하늘", "닉네임이 있으면 그대로 돌려줘야 합니다");
assert.equal(displayName(null), "손님", "닉네임이 null 이면 \"손님\" 이어야 합니다");
assert.equal(displayName(undefined), "손님", "닉네임이 undefined 이면 \"손님\" 이어야 합니다");
assert.equal(displayName(""), "", "빈 문자열은 '없는 값'이 아닙니다. || 대신 ?? 를 쓰세요");

assert.equal(isSameCode("KB-0087", "KB-0087"), true, "같은 코드는 true 여야 합니다");
assert.equal(isSameCode(" kb-0087", "KB-0087 "), true, "앞뒤 공백과 대소문자 차이는 무시해야 합니다(trim, toUpperCase)");
assert.equal(isSameCode("KB-0087", "KB-0088"), false, "다른 코드는 false 여야 합니다");
assert.equal(isSameCode("KB-0087", "KB 0087"), false, "가운데 공백은 무시하지 않습니다");

assert.equal(parseQuantity("3"), 3, "parseQuantity(\"3\") 은 숫자 3 이어야 합니다");
assert.equal(parseQuantity(" 12 "), 12, "앞뒤 공백은 무시해야 합니다");
assert.equal(parseQuantity(""), null, "빈 문자열은 null 이어야 합니다 (Number(\"\") 은 0 이라는 점에 주의)");
assert.equal(parseQuantity("   "), null, "공백만 있는 입력은 null 이어야 합니다");
assert.equal(parseQuantity("세 개"), null, "숫자가 아닌 입력은 null 이어야 합니다 (NaN 을 그대로 돌려주면 안 됩니다)");
assert.equal(parseQuantity("3개"), null, "\"3개\" 처럼 숫자 뒤에 글자가 붙은 입력은 null 이어야 합니다");
assert.equal(parseQuantity("2.5"), null, "소수는 null 이어야 합니다 (Number.isInteger)");
assert.equal(parseQuantity("0"), null, "0 은 올바른 수량이 아니므로 null 이어야 합니다");
assert.equal(parseQuantity("-2"), null, "음수는 null 이어야 합니다");
console.log("✅ 모든 테스트 통과!");
