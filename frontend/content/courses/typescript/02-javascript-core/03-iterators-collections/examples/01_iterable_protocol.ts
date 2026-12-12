// 이터러블 프로토콜: for...of 가 내부에서 하는 일
export {};

// --- 1) next() 를 손으로 호출해 보기 ---
const prices = [1500, 3000];
const iterator = prices[Symbol.iterator](); // 이터레이터를 얻습니다
console.log("--- 손으로 순회 ---");
console.log(iterator.next());
console.log(iterator.next());
console.log(iterator.next(), "← done: true 이면 끝");

// for...of 는 위 과정을 대신 해 주는 문법입니다.
function manualForOf(source: Iterable<number>): number[] {
  const seen: number[] = [];
  const it = source[Symbol.iterator]();
  let result = it.next();
  while (!result.done) {
    seen.push(result.value);
    result = it.next();
  }
  return seen;
}
console.log("직접 구현한 순회:", manualForOf(prices));

// --- 2) 내장 이터러블들 ---
console.log("\n--- 내장 이터러블 ---");
console.log("문자열:", [..."A-10"]);
console.log("Set   :", [...new Set(["서울", "부산", "서울"])]);
console.log("Map   :", [...new Map([["KB-0087", 12]])]);
// 일반 객체는 이터러블이 아닙니다. Object.entries 로 배열을 만들어 순회합니다.
const order = { id: "A-1001", amount: 36000 };
console.log("객체에 Symbol.iterator 가 있는가?", Symbol.iterator in order);
console.log("Object.entries:", Object.entries(order));

// --- 3) 직접 만든 이터러블: 배송 예정일 범위 ---
class DeliveryWindow implements Iterable<string> {
  #start: Date;
  #days: number;

  constructor(start: string, days: number) {
    this.#start = new Date(`${start}T00:00:00Z`);
    this.#days = days;
  }

  // 이 메서드가 있으면 "이터러블"입니다. 호출될 때마다 새 이터레이터를 돌려줍니다.
  [Symbol.iterator](): Iterator<string> {
    let offset = 0;
    const start = this.#start;
    const days = this.#days;
    return {
      next: (): IteratorResult<string> => {
        if (offset >= days) {
          return { value: undefined, done: true };
        }
        const day = new Date(start.getTime() + offset * 24 * 60 * 60 * 1000);
        offset += 1;
        return { value: day.toISOString().slice(0, 10), done: false };
      },
    };
  }
}

const delivery = new DeliveryWindow("2026-12-30", 4);
console.log("\n--- 직접 만든 이터러블 ---");
for (const day of delivery) {
  console.log("배송 가능일:", day);
}
console.log("스프레드   :", [...delivery]); // 다시 순회할 수 있습니다(새 이터레이터)
const [firstDay, secondDay] = delivery; // 구조 분해도 같은 약속을 씁니다
console.log("구조 분해  :", firstDay, secondDay);
console.log("Array.from :", Array.from(delivery, (day) => day.slice(5)));

// --- 4) 소비자가 멈추면 뒤의 값은 만들어지지 않습니다 ---
console.log("\n--- 필요한 만큼만 ---");
let produced = 0;
const counting: Iterable<number> = {
  [Symbol.iterator]() {
    let n = 0;
    return {
      next: () => {
        produced += 1;
        n += 1;
        return { value: n, done: false }; // 끝이 없는 이터레이터
      },
    };
  },
};
for (const n of counting) {
  if (n === 3) break; // 여기서 멈추면 next() 는 더 불리지 않습니다
}
console.log("무한 이터러블에서 실제로 만들어진 값의 수:", produced);

// --- 5) 이터레이터는 일회용, 이터러블은 여러 번 ---
console.log("\n--- 일회용 ---");
const once = prices.values(); // 배열의 이터레이터
console.log("첫 번째 소비:", [...once]);
console.log("두 번째 소비:", [...once], "← 이미 끝까지 갔습니다");
console.log("배열 자체는 :", [...prices], [...prices]);
