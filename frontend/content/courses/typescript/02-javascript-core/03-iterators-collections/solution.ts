// 정답: 이터레이터와 컬렉션
//
// 다섯 개의 함수를 완성하세요.
//
// 1. range(start, end, step = 1)  — 제너레이터
//    start 부터 end "미만"까지 step 씩 증가하는 숫자를 차례로 내줍니다.
//    예: [...range(0, 5)] → [0, 1, 2, 3, 4],  [...range(10, 20, 5)] → [10, 15]
//
// 2. chunk(source, size)  — 제너레이터
//    source 의 값을 size 개씩 묶은 배열을 차례로 내줍니다. 마지막 묶음은 size 보다 작을 수 있습니다.
//    예: [...chunk(["a","b","c","d","e"], 2)] → [["a","b"], ["c","d"], ["e"]]
//    - 지연 동작해야 합니다: 첫 묶음만 꺼냈다면 source 에서 size 개만 소비해야 합니다
//      (source 를 배열로 먼저 바꾸면 안 됩니다. 무한 이터러블도 들어올 수 있습니다)
//
// 3. countWords(words)
//    각 단어가 몇 번 나왔는지를 Map 으로 돌려줍니다. 키의 순서는 처음 등장한 순서입니다.
//
// 4. uniqueCustomers(orders)
//    주문 목록에서 고객 이름을 중복 없이, 처음 등장한 순서대로 배열로 돌려줍니다. (Set)
//
// 5. firstLargeOrderIds(orders, minAmount, limit)
//    amount 가 minAmount 이상인 주문의 id 를 앞에서부터 최대 limit 개 돌려줍니다.
//    - 이터레이터 헬퍼(filter → map → take → toArray)로 작성하세요
//    - limit 개를 찾으면 orders 를 더 소비하지 않아야 합니다

import assert from "node:assert/strict";

type Order = { id: string; customer: string; amount: number };

function* range(start: number, end: number, step = 1): Generator<number> {
  for (let value = start; value < end; value += step) {
    yield value; // 값을 내주고 다음 next() 까지 멈춥니다
  }
}

function* chunk(source: Iterable<string>, size: number): Generator<string[]> {
  let current: string[] = [];
  for (const value of source) {
    current.push(value);
    if (current.length === size) {
      yield current;
      current = []; // 내준 배열을 재사용하지 않고 새 배열로 시작합니다
    }
  }
  if (current.length > 0) {
    yield current; // 남은 것
  }
}

function countWords(words: Iterable<string>): Map<string, number> {
  const counts = new Map<string, number>();
  for (const word of words) {
    counts.set(word, (counts.get(word) ?? 0) + 1);
  }
  return counts;
}

function uniqueCustomers(orders: Iterable<Order>): string[] {
  const names = new Set<string>(); // Set 은 넣은 순서를 기억합니다
  for (const order of orders) {
    names.add(order.customer);
  }
  return [...names];
}

function firstLargeOrderIds(orders: Iterable<Order>, minAmount: number, limit: number): string[] {
  // Iterator.from 은 어떤 이터러블이든 이터레이터 헬퍼를 쓸 수 있는 이터레이터로 감싸 줍니다.
  const iterator = Iterator.from(orders);
  return iterator
    .filter((order) => order.amount >= minAmount)
    .map((order) => order.id)
    .take(limit) // limit 개가 채워지면 앞 단계도 더 이상 소비하지 않습니다
    .toArray();
}

console.log([...range(0, 5)]);
console.log(countWords(["키보드", "마우스", "키보드"]));

// ---- 자가 채점 (이 아래는 수정하지 마세요)
// 소비한 개수를 세는 이터러블을 만드는 도우미
function counted<T>(values: Iterable<T>): { source: Iterable<T>; consumed: () => number } {
  let consumed = 0;
  function* generate(): Generator<T> {
    for (const value of values) {
      consumed += 1;
      yield value;
    }
  }
  return { source: generate(), consumed: () => consumed };
}
function* endless(): Generator<string> {
  let n = 1;
  while (true) yield `item-${n++}`;
}

// 1. range
assert.deepEqual([...range(0, 5)], [0, 1, 2, 3, 4], "range(0, 5) 는 0, 1, 2, 3, 4 를 내줘야 합니다 (end 미만)");
assert.deepEqual([...range(10, 20, 5)], [10, 15], "range(10, 20, 5) 는 10, 15 를 내줘야 합니다");
assert.deepEqual([...range(3, 3)], [], "start 와 end 가 같으면 아무것도 내주지 않습니다");
assert.deepEqual([...range(5, 0)], [], "start 가 end 보다 크면 아무것도 내주지 않습니다");
const bigRange = range(0, Number.MAX_SAFE_INTEGER);
assert.deepEqual([bigRange.next().value, bigRange.next().value], [0, 1], "range 는 값을 배열에 미리 담지 말고 하나씩 yield 해야 합니다");

// 2. chunk
assert.deepEqual([...chunk(["a", "b", "c", "d", "e"], 2)], [["a", "b"], ["c", "d"], ["e"]], "chunk 는 size 개씩 묶고, 마지막 묶음은 남은 것만 담아야 합니다");
assert.deepEqual([...chunk(["a", "b", "c", "d"], 2)], [["a", "b"], ["c", "d"]], "딱 나누어떨어지면 빈 묶음이 생기면 안 됩니다");
assert.deepEqual([...chunk([], 3)], [], "빈 입력에서는 아무 묶음도 내주지 않아야 합니다");
assert.deepEqual([...chunk(new Set(["x", "y", "z"]), 5)], [["x", "y", "z"]], "배열이 아닌 이터러블(Set)도 받을 수 있어야 합니다");
const lazySource = counted(["a", "b", "c", "d", "e", "f", "g"]);
const chunks = chunk(lazySource.source, 3);
assert.deepEqual(chunks.next().value, ["a", "b", "c"], "첫 묶음은 [\"a\", \"b\", \"c\"] 여야 합니다");
assert.equal(lazySource.consumed(), 3, "첫 묶음만 꺼냈다면 원본에서 3개만 소비해야 합니다. source 를 미리 배열로 바꾸지 마세요");
assert.deepEqual(chunk(endless(), 2).next().value, ["item-1", "item-2"], "무한 이터러블에서도 첫 묶음을 꺼낼 수 있어야 합니다");
const firstChunk = chunk(["a", "b", "c", "d"], 2);
const one = firstChunk.next().value;
const two = firstChunk.next().value;
assert.notEqual(one, two, "묶음마다 새 배열을 만들어야 합니다 (같은 배열을 비워서 재사용하면 안 됩니다)");
assert.deepEqual(one, ["a", "b"], "이미 내준 묶음의 내용이 나중에 바뀌면 안 됩니다");

// 3. countWords
const counts = countWords(["키보드", "마우스", "키보드", "모니터", "키보드", "마우스"]);
assert.ok(counts instanceof Map, "countWords 는 Map 을 돌려줘야 합니다");
assert.deepEqual([...counts], [["키보드", 3], ["마우스", 2], ["모니터", 1]], "단어별 횟수가 처음 등장한 순서대로 들어 있어야 합니다");
assert.deepEqual([...countWords(["constructor", "toString", "constructor"])], [["constructor", 2], ["toString", 1]], "\"constructor\" 같은 단어도 정확히 세어야 합니다");
assert.equal(countWords([]).size, 0, "빈 입력이면 빈 Map 이어야 합니다");
assert.deepEqual([...countWords(new Set(["a", "b"]))], [["a", 1], ["b", 1]], "배열이 아닌 이터러블도 받을 수 있어야 합니다");

// 4. uniqueCustomers
const orders: Order[] = [
  { id: "A-1001", customer: "김하늘", amount: 36000 },
  { id: "A-1002", customer: "이도윤", amount: 8500 },
  { id: "A-1003", customer: "김하늘", amount: 129000 },
  { id: "A-1004", customer: "박서연", amount: 254000 },
  { id: "A-1005", customer: "이도윤", amount: 112000 },
  { id: "A-1006", customer: "최지우", amount: 310000 },
];
assert.deepEqual(uniqueCustomers(orders), ["김하늘", "이도윤", "박서연", "최지우"], "고객 이름을 중복 없이, 처음 등장한 순서대로 돌려줘야 합니다");
assert.deepEqual(uniqueCustomers([]), [], "주문이 없으면 빈 배열입니다");
assert.ok(Array.isArray(uniqueCustomers(orders)), "uniqueCustomers 는 Set 이 아니라 배열을 돌려줘야 합니다 ([...set])");

// 5. firstLargeOrderIds
assert.deepEqual(firstLargeOrderIds(orders, 100000, 2), ["A-1003", "A-1004"], "100000 이상인 주문 중 앞의 2건은 A-1003, A-1004 입니다");
assert.deepEqual(firstLargeOrderIds(orders, 100000, 10), ["A-1003", "A-1004", "A-1005", "A-1006"], "limit 이 충분히 크면 조건에 맞는 주문 전부를 돌려줍니다");
assert.deepEqual(firstLargeOrderIds(orders, 1000000, 3), [], "조건에 맞는 주문이 없으면 빈 배열입니다");
assert.deepEqual(firstLargeOrderIds(new Set(orders), 300000, 1), ["A-1006"], "배열이 아닌 이터러블도 받을 수 있어야 합니다");
const lazyOrders = counted(orders);
assert.deepEqual(firstLargeOrderIds(lazyOrders.source, 100000, 1), ["A-1003"], "첫 번째로 조건에 맞는 주문은 A-1003 입니다");
assert.equal(lazyOrders.consumed(), 3, "limit 개를 찾았으면 더 소비하면 안 됩니다. 세 번째 주문에서 멈춰야 합니다 (take 를 toArray 앞에 두세요)");
console.log("✅ 모든 테스트 통과!");
