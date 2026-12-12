// 함수를 만드는 세 가지 방법: 선언문, 함수 표현식, 화살표 함수

// 선언문은 선언보다 "위"에서 호출해도 됩니다(호이스팅).
console.log("선언보다 먼저 호출:", shippingFee(12000));

// 1) 함수 선언문
function shippingFee(subtotal: number): number {
  return subtotal >= 30000 ? 0 : 3000;
}

// 2) 함수 표현식 — 함수를 만들어 변수에 담습니다
const shippingFeeExpr = function (subtotal: number): number {
  return subtotal >= 30000 ? 0 : 3000;
};

// 3) 화살표 함수 — 본문이 식 하나면 중괄호와 return 을 생략합니다
const shippingFeeArrow = (subtotal: number): number => (subtotal >= 30000 ? 0 : 3000);

console.log("\n--- 세 함수는 같은 결과를 냅니다 ---");
for (const subtotal of [12000, 30000, 45000]) {
  console.log(
    `소계 ${subtotal}원 →`,
    shippingFee(subtotal),
    shippingFeeExpr(subtotal),
    shippingFeeArrow(subtotal),
  );
}

// 함수는 값입니다. typeof 로 확인할 수 있고, 다른 변수에 담을 수도 있습니다.
console.log("\ntypeof shippingFee →", typeof shippingFee);
const fee = shippingFee; // 괄호가 없으면 호출이 아니라 함수 자체를 가리킵니다
console.log("다른 이름으로 호출:", fee(5000));

// return 을 만나면 함수는 그 자리에서 끝납니다(이른 반환, early return).
function gradeOf(totalSpent: number): string {
  if (totalSpent >= 1_000_000) return "VIP"; // 숫자 사이의 _ 는 읽기 좋게 끊어 쓰는 표기입니다
  if (totalSpent >= 300_000) return "골드";
  return "일반";
}
console.log("\n--- 이른 반환 ---");
console.log("누적 120만 원:", gradeOf(1_200_000));
console.log("누적 45만 원 :", gradeOf(450_000));
console.log("누적 8만 원  :", gradeOf(80_000));

// 화살표 함수의 함정: 중괄호를 쓰면 return 이 필요합니다.
const broken = (n: number) => {
  n * 2; // 계산만 하고 돌려주지 않습니다
};
const fixed = (n: number) => n * 2;
console.log("\n중괄호 + return 없음:", broken(21), "/ 식만 쓴 경우:", fixed(21));
