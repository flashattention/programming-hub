// hub: expect-fail
// 일부러 타입 오류를 넣은 예제입니다. 실행하면 프로그램은 한 줄도 돌지 않고
// tsc 의 오류 메시지만 나옵니다. 메시지에서 파일(줄,칸) · 오류 코드 · 원인을 읽어 보세요.

function totalPrice(price: number, quantity: number): number {
  return price * quantity;
}

console.log("이 줄은 출력되지 않습니다. 타입 검사에서 멈추기 때문입니다.");

const quantityFromInput = "3"; // 입력 칸에서 온 값은 문자열입니다
console.log(totalPrice(12000, quantityFromInput));

// 고치는 방법: 문자열을 숫자로 바꿔서 넘깁니다.
//   console.log(totalPrice(12000, Number(quantityFromInput)));
// 위 줄로 바꾸고 다시 실행하면 36000 이 출력됩니다.
