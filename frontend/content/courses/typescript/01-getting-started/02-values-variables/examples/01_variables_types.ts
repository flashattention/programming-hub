// 변수 선언과 원시 타입, 그리고 number 의 함정

// --- const 와 let ---
const taxRate = 0.1; // 다시 대입할 수 없음
let cartCount = 0; // 다시 대입할 수 있음
cartCount = cartCount + 1;
cartCount += 2; // cartCount = cartCount + 2 의 줄임
console.log("장바구니 개수:", cartCount, "/ 세율:", taxRate);

// --- 원시 타입과 typeof ---
const productName = "기계식 키보드";
const price = 89000;
const inStock = true;
const coupon = null;
let memo: string | undefined; // 값을 넣지 않은 변수는 undefined

console.log("\n--- typeof 결과 ---");
console.log("문자열 :", typeof productName);
console.log("숫자   :", typeof price);
console.log("불리언 :", typeof inStock);
console.log("undefined:", typeof memo);
// 주의: typeof null 은 "object" 입니다. 언어 초기의 실수가 호환성 때문에 남아 있는 것입니다.
console.log("null   :", typeof coupon, "← 역사적인 버그. null 확인은 === null 로 합니다");

// --- 원시 값은 불변: 메서드는 새 값을 돌려준다 ---
const code = "  a-102 ";
code.trim().toUpperCase(); // 결과를 받지 않으면 아무 일도 일어나지 않습니다
console.log("\n원본 그대로:", JSON.stringify(code));
const cleaned = code.trim().toUpperCase();
console.log("새 값      :", JSON.stringify(cleaned));

// --- 부동소수점 오차 ---
console.log("\n--- number 의 함정 ---");
console.log("0.1 + 0.2 =", 0.1 + 0.2);
console.log("0.1 + 0.2 === 0.3 ?", 0.1 + 0.2 === 0.3);

// 돈은 정수(원 단위)로 계산합니다.
const unitPrice = 1990;
const vat = Math.round(unitPrice * 3 * taxRate); // 소수가 나오는 지점에서 반올림
console.log("1990원 × 3 의 부가세:", vat, "원");
console.log("정수가 정확한 한계:", Number.MAX_SAFE_INTEGER);

// --- NaN ---
const badQuantity = Number("세 개");
console.log("\nNumber('세 개') =", badQuantity, "/ typeof:", typeof badQuantity);
console.log("NaN 이 섞인 계산:", badQuantity * unitPrice);
console.log("NaN === NaN ?", badQuantity === badQuantity);
console.log("Number.isNaN 으로 확인:", Number.isNaN(badQuantity));

// --- 문자열 → 숫자 변환 비교 ---
console.log("\n--- 변환 비교 ---");
console.log(`Number("42")    =`, Number("42"));
console.log(`Number("42개")  =`, Number("42개"), "← 잘못된 입력을 걸러 냄");
console.log(`parseInt("42개") =`, parseInt("42개", 10), "← 조용히 통과시킴");
console.log(`Number("")      =`, Number(""), "← 빈 문자열은 0. 변환 전에 따로 걸러야 함");
