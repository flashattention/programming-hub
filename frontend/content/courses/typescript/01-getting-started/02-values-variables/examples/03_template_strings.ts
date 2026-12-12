// 템플릿 문자열과 자주 쓰는 문자열·숫자 기능으로 주문 확인 문구 만들기

const customer = "김하늘";
const productCode = "  kb-0087 "; // 입력값에는 공백과 소문자가 섞여 있곤 합니다
const unitPrice = 89000;
const quantity = 2;
const orderNo = 42;
const nickname: string | null = null;

// 입력값 정리: 메서드를 이어서 호출하면 왼쪽부터 차례로 적용됩니다.
const code = productCode.trim().toUpperCase();

// 계산은 숫자로
const subtotal = unitPrice * quantity;
const shippingFee = subtotal >= 30000 ? 0 : 3000;
const total = subtotal + shippingFee;

// + 로 이어 붙이기와 템플릿 문자열 비교
const withPlus = customer + "님, 결제 금액은 " + total + "원입니다.";
const withTemplate = `${customer}님, 결제 금액은 ${total}원입니다.`;
console.log(withPlus);
console.log(withTemplate);
console.log("두 문자열이 같은가?", withPlus === withTemplate);

// 표시는 마지막에: 숫자를 사람이 읽는 형식으로
const won = (amount: number) => `${amount.toLocaleString("ko-KR")}원`;

// 여러 줄 문자열과 ${ } 안의 식
const receipt = `
[주문 확인] #${String(orderNo).padStart(6, "0")}
주문자   : ${nickname ?? customer}
상품 코드: ${code} (${code.startsWith("KB-") ? "키보드" : "기타"})
수량     : ${quantity}개 × ${won(unitPrice)}
배송비   : ${shippingFee === 0 ? "무료" : won(shippingFee)}
합계     : ${won(total)}
`;
console.log(receipt);

// 문자열의 길이와 일부 꺼내기 (위치는 0부터 셉니다)
console.log("코드 길이:", code.length);
console.log("번호 부분:", code.slice(3));
console.log("숫자로   :", Number(code.slice(3)), "← 앞의 0 은 사라집니다");
