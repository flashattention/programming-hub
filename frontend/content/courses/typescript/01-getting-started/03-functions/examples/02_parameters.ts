// 매개변수: 선택(?), 기본값(=), 나머지(...)

// --- 선택 매개변수: 함수 안에서 타입은 string | undefined ---
function greet(name: string, title?: string): string {
  return title === undefined ? `${name}님` : `${name} ${title}님`;
}
console.log("--- 선택 매개변수 ---");
console.log(greet("김하늘"));
console.log(greet("김하늘", "팀장"));

// --- 기본값: 생략하거나 undefined 를 넘기면 기본값이 쓰입니다 ---
function shippingFee(subtotal: number, freeFrom = 30000, fee = 3000): number {
  return subtotal >= freeFrom ? 0 : fee;
}
console.log("\n--- 기본값 ---");
console.log("45000원, 기준 생략   :", shippingFee(45000));
console.log("45000원, 기준 50000  :", shippingFee(45000, 50000));
console.log("45000원, 기준 undefined:", shippingFee(45000, undefined), "← 기본값 사용");
// 가운데를 건너뛰고 세 번째만 바꾸려면 undefined 를 넘깁니다.
console.log("12000원, 배송비 5000 :", shippingFee(12000, undefined, 5000));

// --- 나머지 매개변수: 인자들이 배열로 모입니다 ---
function sum(...prices: number[]): number {
  let total = 0;
  for (const price of prices) {
    total += price;
  }
  return total;
}
console.log("\n--- 나머지 매개변수 ---");
console.log("sum()                  =", sum());
console.log("sum(1500, 3000)        =", sum(1500, 3000));
console.log("sum(1500, 3000, 12000) =", sum(1500, 3000, 12000));

// 이미 배열로 가지고 있다면 ... 로 펼쳐서 넘깁니다(스프레드).
const cart = [89000, 4500, 12000];
console.log("sum(...cart)           =", sum(...cart));

// 필수 매개변수 뒤에 나머지를 둘 수 있습니다.
function tagLine(label: string, ...tags: string[]): string {
  return tags.length === 0 ? label : `${label} [${tags.join(", ")}]`;
}
console.log(tagLine("기계식 키보드"));
console.log(tagLine("기계식 키보드", "신상품", "무료배송"));

// --- JavaScript 는 관대하지만 TypeScript 는 개수를 검사합니다 ---
// 아래 줄의 주석을 풀고 실행하면 타입 검사에서 멈춥니다.
// greet();                    // TS2554: 인자 1~2개가 필요한데 0개
// shippingFee(1, 2, 3, 4);    // TS2554: 인자 1~3개가 필요한데 4개
console.log("\n개수가 맞지 않는 호출은 실행 전에 걸러집니다.");
