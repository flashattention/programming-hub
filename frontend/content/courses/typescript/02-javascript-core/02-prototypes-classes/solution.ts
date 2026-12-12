// 정답: 재고 클래스 만들기
//
// 창고의 재고 품목을 나타내는 클래스 두 개를 완성하세요.
//
// 1. StockItem
//    - 공개 필드: sku(문자열, readonly), name(문자열, readonly)  ← 이미 작성되어 있습니다
//    - 수량은 비공개 필드 #quantity 에 저장합니다(처음에는 0).
//      지금은 공개 필드 quantity 로 되어 있습니다. #quantity 로 바꾸고,
//      읽기 전용 접근자 `get quantity()` 를 만드세요.
//    - receive(count): 입고. count 가 1 이상의 정수가 아니면 Error 를 던지고, 아니면 수량을 늘립니다.
//    - ship(count): 출고. count 가 1 이상의 정수가 아니거나 현재 수량보다 크면 Error 를 던지고,
//      아니면 수량을 줄입니다. (오류가 나면 수량은 그대로여야 합니다)
//    - label(): `${sku} ${name} x${수량}` 형식의 문자열
//    - static create(sku, name, quantity): 품목을 만들고 quantity 만큼 입고한 뒤 돌려주는 팩토리
//      (quantity 가 0 이면 입고하지 않습니다)
//    - static created: 지금까지 생성자로 만들어진 품목(자식 클래스 포함)의 수를 돌려주는 정적 접근자
//
// 2. PerishableItem extends StockItem  (유통기한이 있는 품목)
//    - 생성자(sku, name, shelfLifeDays): 부모 생성자를 호출하고 shelfLifeDays 를 저장
//    - ship(count) 재정의: 한 번에 10개를 넘게 출고하려 하면 Error 를 던지고,
//      아니면 부모의 ship 에 맡깁니다(super.ship)
//    - label() 재정의: 부모의 label() 결과 뒤에 ` (유통기한 ${shelfLifeDays}일)` 을 붙입니다

import assert from "node:assert/strict";

class StockItem {
  static #created = 0;

  readonly sku: string;
  readonly name: string;
  #quantity = 0; // 클래스 밖에서는 접근할 수 없는 비공개 필드

  constructor(sku: string, name: string) {
    this.sku = sku;
    this.name = name;
    StockItem.#created += 1;
  }

  static get created(): number {
    return StockItem.#created;
  }

  static create(sku: string, name: string, quantity: number): StockItem {
    const item = new StockItem(sku, name);
    if (quantity > 0) {
      item.receive(quantity); // 검증을 거치도록 receive 를 통해 넣습니다
    }
    return item;
  }

  // 읽는 창구만 엽니다. setter 가 없으므로 밖에서 대입할 수 없습니다.
  get quantity(): number {
    return this.#quantity;
  }

  receive(count: number): void {
    if (!Number.isInteger(count) || count < 1) {
      throw new Error("입고 수량은 1 이상의 정수여야 합니다");
    }
    this.#quantity += count;
  }

  ship(count: number): void {
    if (!Number.isInteger(count) || count < 1) {
      throw new Error("출고 수량은 1 이상의 정수여야 합니다");
    }
    if (count > this.#quantity) {
      throw new Error(`재고가 부족합니다 (요청 ${count}, 재고 ${this.#quantity})`);
    }
    this.#quantity -= count;
  }

  label(): string {
    return `${this.sku} ${this.name} x${this.#quantity}`;
  }
}

class PerishableItem extends StockItem {
  readonly shelfLifeDays: number;

  constructor(sku: string, name: string, shelfLifeDays: number) {
    super(sku, name);
    this.shelfLifeDays = shelfLifeDays;
  }

  // 한도만 추가로 검사하고, 나머지 검증과 차감은 부모 구현에 맡깁니다.
  override ship(count: number): void {
    if (count > 10) {
      throw new Error("유통기한 품목은 한 번에 10개까지만 출고할 수 있습니다");
    }
    super.ship(count);
  }

  override label(): string {
    return `${super.label()} (유통기한 ${this.shelfLifeDays}일)`;
  }
}

const demo = StockItem.create("KB-0087", "기계식 키보드", 12);
console.log(demo.label());

// ---- 자가 채점 (이 아래는 수정하지 마세요)
const createdBefore = StockItem.created;
const pen = new StockItem("PN-0001", "볼펜");
assert.equal(StockItem.created, createdBefore + 1, "생성자에서 StockItem.#created 를 1 늘려야 합니다");
assert.equal(pen.quantity, 0, "새 품목의 수량은 0 이어야 합니다");

pen.receive(30);
assert.equal(pen.quantity, 30, "receive(30) 후 수량은 30 이어야 합니다");
pen.receive(5);
assert.equal(pen.quantity, 35, "receive 는 수량을 누적해야 합니다");
assert.throws(() => pen.receive(0), Error, "receive(0) 은 Error 를 던져야 합니다");
assert.throws(() => pen.receive(-3), Error, "receive(-3) 은 Error 를 던져야 합니다");
assert.throws(() => pen.receive(1.5), Error, "receive(1.5) 는 Error 를 던져야 합니다 (Number.isInteger)");
assert.equal(pen.quantity, 35, "오류가 난 입고는 수량을 바꾸면 안 됩니다");

pen.ship(20);
assert.equal(pen.quantity, 15, "ship(20) 후 수량은 15 여야 합니다");
assert.throws(() => pen.ship(16), Error, "현재 수량(15)보다 많이 출고하면 Error 를 던져야 합니다");
assert.throws(() => pen.ship(0), Error, "ship(0) 은 Error 를 던져야 합니다");
assert.throws(() => pen.ship(2.5), Error, "ship(2.5) 는 Error 를 던져야 합니다");
assert.equal(pen.quantity, 15, "오류가 난 출고는 수량을 바꾸면 안 됩니다");
pen.ship(15);
assert.equal(pen.quantity, 0, "남은 수량 전부를 출고할 수 있어야 합니다");

pen.receive(7);
assert.equal(pen.label(), "PN-0001 볼펜 x7", "label() 은 `${sku} ${name} x${수량}` 형식이어야 합니다");

// 캡슐화: 수량이 실제로 숨겨져 있는가
assert.deepEqual(Object.keys(pen).sort(), ["name", "sku"], "수량은 #quantity 비공개 필드에 저장해야 합니다. 인스턴스의 공개 프로퍼티는 sku 와 name 뿐이어야 합니다");
assert.ok(!JSON.stringify(pen).includes("7"), "수량이 JSON 에 노출됩니다. # 필드로 숨기세요");
assert.throws(
  () => {
    (pen as unknown as { quantity: number }).quantity = 999;
  },
  TypeError,
  "quantity 는 getter 만 있어야 합니다. 밖에서 대입하면 TypeError 가 나야 합니다 (setter 를 만들지 마세요)",
);
assert.equal(pen.quantity, 7, "밖에서 수량을 바꿀 수 없어야 합니다");

// 메서드와 접근자는 프로토타입에 있어야 한다
for (const member of ["receive", "ship", "label", "quantity"]) {
  assert.ok(Object.hasOwn(StockItem.prototype, member), `${member} 는 StockItem.prototype 에 있어야 합니다 (화살표 함수 필드가 아니라 메서드/접근자로 정의하세요)`);
}

// 정적 팩토리
const before = StockItem.created;
const keyboard = StockItem.create("KB-0087", "기계식 키보드", 12);
assert.ok(keyboard instanceof StockItem, "create 는 StockItem 인스턴스를 돌려줘야 합니다");
assert.equal(keyboard.quantity, 12, "create 는 quantity 만큼 입고된 품목을 돌려줘야 합니다");
assert.equal(keyboard.label(), "KB-0087 기계식 키보드 x12", "create 로 만든 품목의 label 을 확인하세요");
assert.equal(StockItem.create("EM-0001", "빈 품목", 0).quantity, 0, "create 의 quantity 가 0 이면 입고 없이 수량 0 이어야 합니다");
assert.equal(StockItem.created, before + 2, "create 로 만든 품목도 created 에 반영되어야 합니다");

// 상속
const milk = new PerishableItem("MK-0001", "우유", 7);
assert.equal(StockItem.created, before + 3, "자식 클래스 인스턴스도 created 에 반영되어야 합니다 (super 가 부모 생성자를 실행합니다)");
assert.ok(milk instanceof StockItem, "PerishableItem 은 StockItem 을 상속해야 합니다");
assert.equal(milk.shelfLifeDays, 7, "shelfLifeDays 를 저장해야 합니다");
milk.receive(40);
assert.equal(milk.quantity, 40, "부모의 receive 를 그대로 쓸 수 있어야 합니다");
assert.throws(() => milk.ship(11), Error, "유통기한 품목은 한 번에 10개를 넘게 출고할 수 없습니다");
assert.equal(milk.quantity, 40, "한도를 넘은 출고는 수량을 바꾸면 안 됩니다");
milk.ship(10);
assert.equal(milk.quantity, 30, "10개는 출고할 수 있어야 합니다 (super.ship 호출)");
assert.throws(() => milk.ship(-1), Error, "부모의 검증(1 이상의 정수)도 그대로 적용되어야 합니다");
assert.ok(Object.hasOwn(PerishableItem.prototype, "ship"), "PerishableItem 에서 ship 을 재정의(override)해야 합니다");
assert.ok(Object.hasOwn(PerishableItem.prototype, "label"), "PerishableItem 에서 label 을 재정의(override)해야 합니다");
assert.equal(milk.label(), "MK-0001 우유 x30 (유통기한 7일)", "재정의한 label 은 `${super.label()} (유통기한 ${shelfLifeDays}일)` 이어야 합니다");

// 다형성
const shelf: StockItem[] = [pen, milk];
assert.deepEqual(
  shelf.map((item) => item.label()),
  ["PN-0001 볼펜 x7", "MK-0001 우유 x30 (유통기한 7일)"],
  "StockItem[] 에 담아도 각 객체 자신의 label 이 호출되어야 합니다",
);
console.log("✅ 모든 테스트 통과!");
