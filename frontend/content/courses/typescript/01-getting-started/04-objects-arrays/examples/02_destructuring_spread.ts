// 구조 분해(꺼내기)와 스프레드(펼쳐서 새로 만들기)

type Order = {
  id: string;
  customer: string;
  amount: number;
  status: "pending" | "paid" | "shipped";
  memo?: string;
};

const order: Order = { id: "A-1001", customer: "김하늘", amount: 36000, status: "paid" };
const prices = [89000, 4500, 12000];

// --- 객체 구조 분해 ---
console.log("--- 객체 구조 분해 ---");
const { id, amount } = order;
const { customer: buyer } = order; // 다른 이름(buyer)으로 받기
const { memo = "메모 없음" } = order; // 값이 undefined 일 때의 기본값
console.log(id, amount, buyer, memo);

// 일부만 꺼내고 나머지를 객체로 모으기
const { status: orderStatus, ...rest } = order;
console.log("status:", orderStatus, "/ 나머지:", rest);

// --- 배열 구조 분해 ---
console.log("\n--- 배열 구조 분해 ---");
const [first, second] = prices;
const [head, ...tail] = prices;
console.log("first, second:", first, second);
console.log("head:", head, "/ tail:", tail);

// --- 매개변수에서 구조 분해: 이름 붙은 인자 ---
type ShippingInput = { subtotal: number; region?: string; express?: boolean };

function shippingFee({ subtotal, region = "domestic", express = false }: ShippingInput): number {
  if (subtotal >= 50000 && !express) return 0;
  return (region === "jeju" ? 6000 : 3000) + (express ? 2000 : 0);
}
console.log("\n--- 객체로 받는 매개변수 ---");
console.log("기본          :", shippingFee({ subtotal: 12000 }));
console.log("제주          :", shippingFee({ subtotal: 12000, region: "jeju" }));
console.log("빠른 배송만 지정:", shippingFee({ subtotal: 12000, express: true }));

// --- 배열 스프레드 ---
console.log("\n--- 배열 스프레드 ---");
const added = [...prices, 7000];
const merged = [1000, ...prices, 2000];
console.log("추가한 새 배열:", added);
console.log("앞뒤에 끼우기 :", merged);
console.log("원본은 그대로 :", prices);

// --- 객체 스프레드: 뒤에 쓴 프로퍼티가 이깁니다 ---
console.log("\n--- 객체 스프레드 ---");
const shipped: Order = { ...order, status: "shipped" };
console.log("바뀐 새 객체:", shipped);
console.log("원본        :", order);

const defaults = { region: "domestic", express: false, giftWrap: false };
const userInput = { express: true };
console.log("기본값 위에 입력 덮기:", { ...defaults, ...userInput });
console.log("순서를 바꾸면       :", { ...userInput, ...defaults }, "← 기본값이 입력을 덮어 버림");

// --- 스프레드는 한 단계만 복사합니다(얕은 복사) ---
console.log("\n--- 얕은 복사 ---");
const cart = { owner: "김하늘", items: ["키보드", "마우스"] };
const shallow = { ...cart };
shallow.owner = "이도윤"; // 첫 단계는 독립
shallow.items.push("모니터"); // 안쪽 배열은 원본과 공유!
console.log("원본 owner:", cart.owner, "/ 원본 items:", cart.items);

const safe = { ...cart, items: [...cart.items, "헤드셋"] }; // 안쪽도 새로 만들기
console.log("안쪽까지 새로 만든 경우 — 원본 items:", cart.items, "/ 새 items:", safe.items);
