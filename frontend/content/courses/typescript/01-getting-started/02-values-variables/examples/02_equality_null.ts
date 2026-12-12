// 동등 비교, 거짓 같은 값, 그리고 null/undefined 다루기

// --- === 는 타입과 값이 모두 같아야 true ---
const input: unknown = "3"; // 밖에서 온 값이라 타입을 모른다고 가정 (unknown)
console.log("--- 비교 ---");
console.log(`"3" === 3 ?`, input === 3);
console.log(`Number("3") === 3 ?`, Number(input) === 3, "← 변환한 뒤 비교");

// --- 거짓 같은 값(falsy) 목록 ---
console.log("\n--- Boolean(값) ---");
const samples: [string, unknown][] = [
  ["false", false],
  ["0", 0],
  [`""`, ""],
  ["null", null],
  ["undefined", undefined],
  ["NaN", NaN],
  [`"0"`, "0"],
  [`" "(공백)`, " "],
  ["[] (빈 배열)", []],
];
for (const [label, value] of samples) {
  console.log(label.padEnd(14), "→", Boolean(value));
}
console.log(`주의: "0", 공백 문자열, 빈 배열은 참으로 취급됩니다.`);

// --- || 와 ?? 의 차이 ---
console.log("\n--- 기본값: || vs ?? ---");
function showDefaults(label: string, quantity: number | null | undefined) {
  console.log(label.padEnd(18), "|| 1 →", quantity || 1, "   ?? 1 →", quantity ?? 1);
}
showDefaults("수량 = 5", 5);
showDefaults("수량 = 0", 0); // 0 은 정상 입력인데 || 는 1 로 바꿔 버립니다
showDefaults("수량 = null", null);
showDefaults("수량 = undefined", undefined);

// --- 값이 없을 수 있는 타입과 좁히기 ---
console.log("\n--- string | null 다루기 ---");
function couponLabel(coupon: string | null): string {
  if (coupon === null) {
    return "쿠폰 없음";
  }
  // 여기서부터 coupon 은 string 으로 좁혀져 메서드를 쓸 수 있습니다.
  return `쿠폰 ${coupon.toUpperCase()}`;
}
console.log(couponLabel("welcome10"));
console.log(couponLabel(null));

// --- ?. 과 ?? 조합 ---
console.log("\n--- ?. 과 ?? ---");
function memoSummary(memo: string | undefined): string {
  const length = memo?.trim().length ?? 0; // memo 가 없으면 ?. 뒤는 건너뛰고 undefined → 0
  return length === 0 ? "배송 메모 없음" : `배송 메모 ${length}자`;
}
console.log(memoSummary("문 앞에 놓아 주세요"));
console.log(memoSummary("   "));
console.log(memoSummary(undefined));
