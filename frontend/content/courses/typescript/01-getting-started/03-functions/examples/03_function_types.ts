// 함수 타입과 고차 함수: 할인 규칙을 값으로 주고받기

// "가격을 받아 할인된 가격을 돌려주는 함수"의 타입에 이름을 붙입니다.
type DiscountRule = (price: number) => number;

// 규칙들. 변수의 타입이 정해져 있으므로 price 에 타입을 적지 않아도 됩니다(문맥적 타이핑).
const noDiscount: DiscountRule = (price) => price;
const tenPercentOff: DiscountRule = (price) => price * 0.9;
const threeThousandOff: DiscountRule = (price) => Math.max(price - 3000, 0);

// 고차 함수 1: 함수를 인자로 받습니다. 틀(적용 + 반올림)만 알고 규칙은 모릅니다.
function applyDiscount(price: number, rule: DiscountRule): number {
  return Math.round(rule(price));
}

console.log("--- 같은 틀, 다른 규칙 ---");
console.log("할인 없음  :", applyDiscount(19990, noDiscount));
console.log("10% 할인   :", applyDiscount(19990, tenPercentOff));
console.log("3000원 할인:", applyDiscount(19990, threeThousandOff));
// 이름 없는 함수를 그 자리에서 만들어 넘겨도 됩니다.
console.log("반값       :", applyDiscount(19990, (price) => price / 2));

// 고차 함수 2: 함수를 돌려줍니다. 설정(percent)을 받아 규칙을 만들어 냅니다.
function percentOff(percent: number): DiscountRule {
  return (price) => price * (1 - percent / 100);
}

const memberDiscount = percentOff(15); // "15% 할인" 함수
console.log("\n--- 함수를 만들어 주는 함수 ---");
console.log("회원 15% :", applyDiscount(20000, memberDiscount));
console.log("특가 40% :", applyDiscount(20000, percentOff(40)));

// 고차 함수 3: 규칙 여러 개를 차례로 적용하는 규칙 하나로 합칩니다.
function combine(...rules: DiscountRule[]): DiscountRule {
  return (price) => {
    let result = price;
    for (const rule of rules) {
      result = rule(result); // 앞 규칙의 결과가 다음 규칙의 입력이 됩니다
    }
    return result;
  };
}

const eventDiscount = combine(percentOff(10), threeThousandOff);
console.log("\n--- 규칙 합치기: 10% 할인 후 3000원 할인 ---");
console.log("20000원 →", applyDiscount(20000, eventDiscount));
console.log(" 2000원 →", applyDiscount(2000, eventDiscount), "(0원 아래로 내려가지 않음)");

// 콜백은 "나중에 불러 달라"고 넘기는 함수입니다. 언제·몇 번 부를지는 받는 쪽이 정합니다.
function repeat(times: number, action: (round: number) => void): void {
  for (let round = 1; round <= times; round++) {
    action(round);
  }
}
console.log("\n--- 콜백은 받는 쪽이 호출한다 ---");
repeat(3, (round) => console.log(`${round}회차 재고 확인`));
