// 렉시컬 스코프, 호이스팅, TDZ, 그리고 var 와 let 의 차이
export {}; // 이 파일을 모듈로 만들어 파일만의 스코프를 갖게 합니다

// --- 렉시컬 스코프: "어디서 호출했는가"가 아니라 "어디에 적었는가" ---
const region = "서울";

function printRegion(): string {
  return region; // 이 함수가 적힌 자리에서 보이는 region
}

function runInBusan(): string {
  const region = "부산"; // 이름만 같은 별개의 변수(섀도잉)
  return `${printRegion()} (호출한 곳의 region 은 ${region})`;
}
console.log("--- 렉시컬 스코프 ---");
console.log("printRegion() →", runInBusan());

// --- 블록 스코프 ---
console.log("\n--- 블록 스코프 ---");
const total = 52000;
if (total >= 50000) {
  const badge = "무료 배송"; // 이 블록 안에서만 보입니다
  console.log("블록 안:", badge);
}
console.log("블록 밖에서 typeof badge:", typeof (globalThis as Record<string, unknown>)["badge"]);

// --- 호이스팅 1: 함수 선언은 선언보다 위에서 호출할 수 있습니다 ---
console.log("\n--- 호이스팅 ---");
console.log("선언보다 먼저 호출:", feeFor(12000));
function feeFor(subtotal: number): number {
  return subtotal >= 30000 ? 0 : 3000;
}

// --- 호이스팅 2: var 는 undefined 로 채워져 있습니다 ---
function readVarEarly(): string {
  // 직접 읽으면 TypeScript 가 "대입 전에 사용"(TS2454)으로 막아 주므로, 함수를 거쳐 읽습니다.
  const peek = () => String(legacyRate);
  const before = peek(); // 실행 중에는 오류가 아니라 undefined
  var legacyRate = 0.1;
  return `선언 전: ${before} / 선언 후: ${legacyRate}`;
}
console.log("var  →", readVarEarly());

// --- 호이스팅 3: let/const 는 TDZ — 접근하면 ReferenceError ---
function readRate(): number {
  return discountRate * 100; // 호출 시점에 discountRate 가 초기화되어 있어야 합니다
}
try {
  readRate(); // 아래의 const 줄이 아직 실행되지 않았습니다
} catch (error) {
  console.log("let/const →", (error as Error).name + ":", (error as Error).message);
}
const discountRate = 0.15;
console.log("선언이 실행된 뒤:", readRate());

// --- 반복문: var 는 변수 하나, let 은 반복마다 새 변수 ---
console.log("\n--- 반복문과 클로저 ---");
const withVar: (() => string)[] = [];
for (var i = 1; i <= 3; i++) {
  withVar.push(() => `${i}번 버튼`);
}
console.log("var:", withVar.map((handler) => handler()).join(", "), "← 모두 같은 i 를 봅니다");

const withLet: (() => string)[] = [];
for (let j = 1; j <= 3; j++) {
  withLet.push(() => `${j}번 버튼`);
}
console.log("let:", withLet.map((handler) => handler()).join(", "));

// var 는 블록을 무시합니다. 반복문이 끝난 뒤에도 i 가 보입니다.
console.log("반복문 밖의 i:", i);
