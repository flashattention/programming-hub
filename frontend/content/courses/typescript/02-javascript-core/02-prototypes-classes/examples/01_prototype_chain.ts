// 프로토타입 체인: 객체에 없는 프로퍼티는 [[Prototype]] 을 따라가며 찾습니다
export {};

type Product = { name: string; price: number; currency: string; label(): string };

// 공유할 기능을 담은 객체
const baseProduct = {
  currency: "KRW",
  label(this: Product): string {
    return `${this.name} ${this.price.toLocaleString("ko-KR")}${this.currency === "KRW" ? "원" : " " + this.currency}`;
  },
};

// Object.create(proto): [[Prototype]] 이 proto 인 새 객체를 만듭니다.
const keyboard: Product = Object.create(baseProduct);
keyboard.name = "키보드";
keyboard.price = 89000;

const mouse: Product = Object.create(baseProduct);
mouse.name = "마우스";
mouse.price = 32000;

console.log("--- 위임 ---");
console.log("keyboard.label():", keyboard.label()); // label 은 baseProduct 에, this 는 keyboard
console.log("mouse.label()   :", mouse.label());
console.log("keyboard 의 자기 프로퍼티:", Object.keys(keyboard));
console.log("label 은 자기 것인가?", Object.hasOwn(keyboard, "label"));
console.log("프로토타입이 baseProduct 인가?", Object.getPrototypeOf(keyboard) === baseProduct);
console.log("두 객체가 같은 함수를 공유하는가?", keyboard.label === mouse.label);

// --- 쓰기는 체인을 타지 않습니다(섀도잉) ---
console.log("\n--- 섀도잉 ---");
console.log("쓰기 전 mouse.currency:", mouse.currency, "/ 자기 것?", Object.hasOwn(mouse, "currency"));
mouse.currency = "USD"; // baseProduct 를 고치지 않고 mouse 에 새 프로퍼티가 생깁니다
console.log("쓴 뒤   mouse.currency:", mouse.currency, "/ 자기 것?", Object.hasOwn(mouse, "currency"));
console.log("baseProduct.currency 는 그대로:", baseProduct.currency, "/ keyboard.currency:", keyboard.currency);

// --- 프로토타입을 고치면 이미 만든 객체의 동작도 바뀝니다(복사가 아니라 위임이므로) ---
console.log("\n--- 프로토타입 수정의 영향 ---");
baseProduct.label = function (this: Product): string {
  return `[${this.name}]`;
};
console.log("keyboard.label():", keyboard.label());

// --- 체인을 끝까지 따라가 보기 ---
function chainOf(label: string, value: object): string {
  const names: string[] = [label];
  let current: object | null = Object.getPrototypeOf(value);
  while (current !== null) {
    // 내장 프로토타입은 자기 프로퍼티 constructor 로 이름을 알 수 있습니다.
    const name = Object.hasOwn(current, "constructor")
      ? `${(current as { constructor: { name: string } }).constructor.name}.prototype`
      : "(직접 만든 객체 baseProduct)";
    names.push(name);
    current = Object.getPrototypeOf(current);
  }
  return [...names, "null"].join(" → ");
}
console.log("\n--- 체인 ---");
console.log("keyboard:", chainOf("keyboard", keyboard));
console.log("배열    :", chainOf("[1, 2, 3]", [1, 2, 3]));
console.log("함수    :", chainOf("() => 0", () => 0));

// --- 내장 메서드도 프로토타입에 한 벌만 있습니다 ---
console.log("\n--- 내장 메서드의 위치 ---");
const prices = [89000, 32000];
console.log("배열의 자기 프로퍼티:", Object.getOwnPropertyNames(prices));
console.log("map 은 자기 것인가?", Object.hasOwn(prices, "map"), "/ Array.prototype 에 있는가?", Object.hasOwn(Array.prototype, "map"));
console.log("toString 은 어디에?", Object.hasOwn(Object.prototype, "toString") ? "Object.prototype" : "?");
console.log(`문자열도 마찬가지: "abc".toUpperCase === String.prototype.toUpperCase →`, "abc".toUpperCase === String.prototype.toUpperCase);

// 체인 끝까지 없으면 오류가 아니라 undefined 입니다.
console.log("없는 프로퍼티:", (keyboard as unknown as Record<string, unknown>)["discount"]);
