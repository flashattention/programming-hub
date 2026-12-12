// 타입은 실행 전에 지워진다 — 실행 중에 들어오는 값은 타입 검사가 막아 주지 못한다

function totalPrice(price: number, quantity: number): number {
  return price * quantity;
}

// 1) 타입이 지워진 뒤의 함수 모습을 직접 봅니다.
//    함수.toString() 은 "실제로 실행되고 있는 코드"를 문자열로 돌려줍니다.
console.log("--- 실행 중인 함수의 실제 코드 ---");
console.log(totalPrice.toString());
console.log("→ ': number' 가 모두 사라졌습니다.\n");

// 2) 프로그램 밖에서 온 데이터. 서버 응답이나 입력 폼의 값이라고 생각하세요.
//    quantity 가 숫자 3 이 아니라 문자열 "3" 으로 들어 있습니다.
const fromServer = '{"price": 12000, "quantity": "3"}';

// 우리는 "price 와 quantity 는 number" 라고 선언만 합니다. (as 는 "이 타입이라고 믿어 달라"는 표시)
const order = JSON.parse(fromServer) as { price: number; quantity: number };

console.log("--- 타입 선언과 실제 값 ---");
console.log("선언한 타입: number / 실제 값의 종류:", typeof order.quantity);

// 곱셈은 문자열 "3" 을 숫자로 바꿔 계산하므로 우연히 맞습니다.
console.log("곱셈 12000 * quantity =", totalPrice(order.price, order.quantity));

// 덧셈은 문자열을 이어 붙입니다. 타입 검사는 통과했지만 결과는 틀립니다.
const withExtra = order.quantity + 1; // 타입상으로는 number + number
console.log("수량 + 1 =", withExtra, "(기대: 4)");

console.log("\n결론: 타입 검사는 '내 코드 안의 일관성'만 확인합니다.");
console.log("밖에서 들어오는 값은 실행 중에 직접 확인해야 합니다.");

// 실행 중에 값을 확인하는 가장 기본적인 방법: typeof
const raw: unknown = JSON.parse(fromServer).quantity;
const safeQuantity = typeof raw === "number" ? raw : Number(raw);
console.log("확인 후 변환한 수량 + 1 =", safeQuantity + 1);
