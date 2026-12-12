// 실습: 객체 타입과 구조적 타이핑
//
// 상품 카탈로그와 재고 모듈입니다. 타입 선언을 데이터의 실제 제약에 맞게 고치고, 함수 세 개를 완성하세요.
//
// 1. Product
//    - sku 는 만들어진 뒤 바뀌면 안 됩니다 (readonly)
//    - description 은 없을 수도 있습니다 (선택 프로퍼티)
//
// 2. DigitalProduct
//    - Product 의 모든 프로퍼티에 downloadUrl: string 을 더한 타입입니다 (interface extends)
//
// 3. Inventory
//    - 키가 상품 코드(string), 값이 재고 수량(number)인 사전입니다 (인덱스 시그니처 또는 Record)
//
// 4. restock(inventory, sku, quantity)  — 런타임
//    sku 의 재고를 quantity 만큼 늘린 "새" Inventory 를 돌려줍니다. 원본은 바꾸지 않습니다.
//    없던 sku 면 0 에서 시작합니다. quantity 가 0 이하이면 Error 를 던집니다.
//
// 5. outOfStock(inventory)  — 런타임
//    재고가 0 인 sku 목록을 사전에 들어 있는 순서대로 돌려줍니다.
//
// 6. describe(item)  — 런타임
//    { sku, name } 만 가진 값이면 무엇이든 받아 "[sku] name" 을 돌려줍니다.
//    description 이 있는 값이면 " - description" 을 덧붙입니다. (매개변수 타입은 이미 적혀 있습니다)

import assert from "node:assert/strict";

// TODO: sku 는 readonly, description 은 선택 프로퍼티로 고치세요.
interface Product {
  sku: string;
  name: string;
  price: number;
  description: string;
}

// TODO: Product 를 확장해 downloadUrl: string 을 더하세요.
type DigitalProduct = Product;

// TODO: 어떤 문자열 키든 number 값을 가지는 사전 타입으로 바꾸세요.
type Inventory = { [sku: string]: string };

function restock(inventory: Inventory, sku: string, quantity: number): Inventory {
  // TODO: quantity 검사 → 스프레드로 새 객체를 만들고 [sku] 의 값을 (기존 값 ?? 0) + quantity 로.
  return inventory;
}

function outOfStock(inventory: Inventory): string[] {
  // TODO: Object.entries 로 [sku, count] 쌍을 얻어 count 가 0 인 sku 만 모으세요.
  return [];
}

function describe(item: { sku: string; name: string; description?: string }): string {
  // TODO: "[sku] name" 을 만들고, description 이 있으면 " - description" 을 덧붙이세요.
  return item.name;
}

console.log(describe({ sku: "KB-0087", name: "무선 키보드" }));

// ---- 자가 채점 (이 아래는 수정하지 마세요)
type Equal<X, Y> = (<T>() => T extends X ? 1 : 2) extends (<T>() => T extends Y ? 1 : 2) ? true : false;
type Expect<T extends true> = T;

// 1. description 이 없어도 Product 입니다 (선택 프로퍼티가 아니면 여기서 오류)
const mouse: Product = { sku: "MS-0031", name: "무선 마우스", price: 29000 };
type _t1 = Expect<Equal<Product["description"], string | undefined>>;
// @ts-expect-error  sku 는 readonly 여야 합니다 (이 줄이 오류가 아니면 실패)
const _renameSku = () => { mouse.sku = "MS-9999"; };

// 2. DigitalProduct 는 Product 의 프로퍼티 + downloadUrl (지금처럼 Product 와 같으면 downloadUrl 이 초과 프로퍼티 오류)
const ebook: DigitalProduct = { sku: "EB-0001", name: "TypeScript 입문", price: 18000, downloadUrl: "https://cdn.example.com/eb-0001" };
type _t2 = Expect<Equal<DigitalProduct["downloadUrl"], string>>;
const asProduct: Product = ebook; // DigitalProduct 는 Product 자리에 들어갈 수 있어야 합니다

// 3. Inventory 는 아무 문자열 키에 number
const inventory: Inventory = { "KB-0087": 12, "MS-0031": 0, "HD-0001": 3 };
type _t3 = Expect<Equal<Inventory[string], number>>;

// 4. restock
const after = restock(inventory, "MS-0031", 5);
assert.equal(after["MS-0031"], 5, "MS-0031 은 0 + 5 = 5 가 되어야 합니다");
assert.equal(after["KB-0087"], 12, "다른 상품의 재고는 그대로여야 합니다");
assert.equal(inventory["MS-0031"], 0, "원본 inventory 를 바꾸면 안 됩니다 (새 객체를 돌려주세요)");
assert.notEqual(after, inventory, "새 객체를 돌려줘야 합니다");
assert.equal(restock(inventory, "NEW-0001", 7)["NEW-0001"], 7, "없던 상품은 0 에서 시작합니다");
assert.equal(restock(restock(inventory, "HD-0001", 2), "HD-0001", 1)["HD-0001"], 6, "여러 번 입고하면 누적됩니다");
assert.throws(() => restock(inventory, "KB-0087", 0), Error, "수량이 0 이면 Error 를 던져야 합니다");
assert.throws(() => restock(inventory, "KB-0087", -3), Error, "수량이 음수면 Error 를 던져야 합니다");

// 5. outOfStock
assert.deepEqual(outOfStock(inventory), ["MS-0031"], "재고 0 인 상품은 MS-0031 하나입니다");
assert.deepEqual(outOfStock({ a: 0, b: 2, c: 0 }), ["a", "c"], "재고 0 인 sku 를 순서대로 모두 돌려줘야 합니다");
assert.deepEqual(outOfStock(after), [], "모두 재고가 있으면 빈 배열입니다");
assert.deepEqual(outOfStock({}), [], "빈 사전이면 빈 배열입니다");

// 6. describe — 구조적 타이핑: Product, DigitalProduct, 아무 관계 없는 객체 모두 받습니다
assert.equal(describe(mouse), "[MS-0031] 무선 마우스", "description 이 없으면 [sku] name 형식입니다");
assert.equal(describe({ ...asProduct, description: "PDF 320쪽" }), "[EB-0001] TypeScript 입문 - PDF 320쪽", "description 이 있으면 \" - description\" 을 덧붙입니다");
const shelfLabel = { sku: "HD-0001", name: "외장 SSD", location: "B-3" };
assert.equal(describe(shelfLabel), "[HD-0001] 외장 SSD", "sku 와 name 만 있으면 어떤 객체든 받을 수 있어야 합니다");
console.log("✅ 모든 테스트 통과!");
