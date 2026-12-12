// 첫 TypeScript 프로그램: 타입 애너테이션이 붙은 변수와 함수
// 실행 순서: (1) tsc 가 타입을 검사한다 → (2) 타입을 지우고 Node 가 실행한다

// 변수 이름 뒤의 ": 타입" 이 타입 애너테이션입니다.
const shopName: string = "허브 문구";
const unitPrice: number = 12000;
const inStock: boolean = true;

// 타입을 적지 않아도 오른쪽 값을 보고 타입을 알아냅니다(타입 추론).
const quantity = 3; // number 로 추론

// 함수: 매개변수 둘은 number, 돌려주는 값도 number
function totalPrice(price: number, count: number): number {
  return price * count;
}

console.log("가게:", shopName);
console.log("단가:", unitPrice, "수량:", quantity);
console.log("합계:", totalPrice(unitPrice, quantity));
console.log("재고 있음:", inStock);

// typeof 는 "실행 중인 값"의 종류를 문자열로 알려 주는 JavaScript 연산자입니다.
console.log("typeof shopName  →", typeof shopName);
console.log("typeof unitPrice →", typeof unitPrice);
console.log("typeof inStock   →", typeof inStock);

// 이 프로그램이 실행되는 환경 정보 (Node 가 제공하는 기능)
console.log("Node 버전:", process.version);
