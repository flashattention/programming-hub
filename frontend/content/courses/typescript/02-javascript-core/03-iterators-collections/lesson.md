---
title: "이터레이터와 컬렉션"
summary: "for...of 와 스프레드가 배열 말고도 여러 자료 구조에서 동작하는 원리인 이터러블 프로토콜을 배웁니다. 제너레이터로 값을 필요할 때 하나씩 만들어 내는 지연 평가를 익히고, Map·Set·WeakMap 을 객체·배열과 비교해 골라 쓰며, 이터레이터 헬퍼로 지연 파이프라인을 조립합니다."
duration: 50
level: 초급
tags: [javascript, typescript, iterator, generator, map, set, weakmap]
requiresKey: false
objectives:
  - 이터러블 프로토콜(Symbol.iterator, next, value/done)을 설명하고 직접 구현할 수 있다
  - 제너레이터 함수로 지연 평가되는 시퀀스를 만들고 무한 시퀀스를 안전하게 다룰 수 있다
  - Map 과 객체, Set 과 배열의 차이를 알고 상황에 맞는 컬렉션을 고를 수 있다
  - WeakMap 이 필요한 경우(객체에 딸린 부가 데이터, 캐시)를 설명할 수 있다
  - 이터레이터 헬퍼(map·filter·take 등)로 필요한 만큼만 계산하는 파이프라인을 작성할 수 있다
---

## 왜 필요한가요?

수십만 줄짜리 주문 로그에서 "결제 실패 중 금액이 큰 것 다섯 건"을 찾는다고 합시다. 배열 메서드로 쓰면 이렇게 됩니다.

```ts
const result = lines.map(parse).filter(isFailed).filter(isLarge).slice(0, 5);
```

읽기에는 좋지만 실제로 일어나는 일은 낭비가 큽니다. `map` 이 전체 줄을 파싱해 새 배열을 만들고, `filter` 가 또 새 배열을 만들고, 그 뒤에야 다섯 건을 고릅니다. 다섯 건이 앞쪽 백 줄 안에 있었더라도 수십만 줄을 전부 처리합니다. 데이터가 파일이나 네트워크에서 조금씩 도착한다면 "전체 배열"을 만들 수조차 없습니다.

이럴 때 필요한 것이 **값을 한꺼번에 만들지 않고, 달라고 할 때 하나씩 내주는** 방식입니다. JavaScript 는 이것을 **이터레이터(iterator)** 라는 약속으로 표준화했고, `for...of`, 스프레드, 구조 분해, `Map`, `Set`, 제너레이터가 모두 이 약속 위에서 동작합니다.

그리고 "여러 값을 모아 두는 그릇"도 배열과 객체만 있는 것이 아닙니다. 중복 제거, 키로 빠르게 찾기, 등장 횟수 세기 같은 일에는 `Set` 과 `Map` 이 훨씬 잘 맞습니다. 이 강의에서는 순회하는 방법과 담는 그릇을 함께 정리합니다.

## 핵심 개념 1: 이터러블 프로토콜

`for...of` 는 배열, 문자열, `Map`, `Set` 에서 모두 동작합니다. 이들이 같은 클래스를 상속해서가 아니라 같은 **약속(프로토콜)** 을 지키기 때문입니다. 약속은 둘로 나뉩니다.

- **이터러블(iterable)**: `Symbol.iterator` 라는 키에 "이터레이터를 돌려주는 메서드"를 가진 객체. "나는 순회할 수 있다"는 표시입니다.
- **이터레이터(iterator)**: `next()` 메서드를 가진 객체. 호출할 때마다 `{ value, done }` 모양의 결과를 돌려줍니다. `done` 이 `true` 이면 끝입니다.

`Symbol.iterator` 는 언어가 미리 정해 둔 특별한 키입니다. 문자열 키 `"iterator"` 가 아니라 심벌(symbol)을 쓰는 것은 일반 프로퍼티 이름과 절대 겹치지 않게 하려는 것입니다.

`for...of` 가 하는 일을 손으로 풀어 쓰면 이렇습니다.

```ts
const prices = [1500, 3000];

const iterator = prices[Symbol.iterator]();   // 1) 이터레이터를 얻는다
iterator.next();   // { value: 1500, done: false }   2) 끝날 때까지 next() 를 부른다
iterator.next();   // { value: 3000, done: false }
iterator.next();   // { value: undefined, done: true }
```

```mermaid
sequenceDiagram
    participant L as for...of (소비자)
    participant C as 이터러블 (예: 배열)
    participant I as 이터레이터
    L->>C: [Symbol.iterator]()
    C-->>L: 이터레이터
    loop done 이 true 가 될 때까지
        L->>I: next()
        I-->>L: { value, done: false }
        Note over L: 반복문 본문 실행
    end
    L->>I: next()
    I-->>L: { value: undefined, done: true }
```

핵심은 **소비하는 쪽이 주도권을 가진다**는 점입니다. 이터레이터는 `next()` 가 불릴 때만 일하고, 소비자가 `break` 로 멈추면 그 뒤의 값은 만들어지지도 않습니다.

이 약속만 지키면 직접 만든 객체도 `for...of`, 스프레드, 구조 분해, `Array.from` 에서 배열처럼 쓸 수 있습니다.

```ts
class DateRange {
  #days: number;
  constructor(days: number) { this.#days = days; }

  [Symbol.iterator](): Iterator<string> {
    let day = 0;
    const days = this.#days;
    return {
      next: () => (day < days ? { value: `D+${day++}`, done: false } : { value: undefined, done: true }),
    };
  }
}

for (const label of new DateRange(3)) console.log(label);   // D+0, D+1, D+2
const all = [...new DateRange(3)];                          // ["D+0", "D+1", "D+2"]
```

TypeScript 에서 이 약속에 해당하는 타입은 `Iterable<T>`(순회할 수 있는 것)와 `Iterator<T>`(`next` 를 가진 것)입니다. `Iterable<string>` 은 "순회하면 `string` 이 하나씩 나오는 것"이라고 읽습니다. `string[]` 의 `[]` 처럼, 꺾쇠 안에 **안에 든 값의 타입**을 적는 표기입니다(제네릭이라고 하며 [제네릭 기초](/courses/typescript/03-type-system-basics/05-generics-basics)에서 자세히 배웁니다). 함수의 매개변수를 `string[]` 대신 `Iterable<string>` 으로 받으면 배열뿐 아니라 `Set`, 제너레이터, 직접 만든 이터러블까지 모두 받을 수 있습니다.

> [!NOTE]
> 이터러블과 이터레이터는 구분됩니다. 배열은 이터러블이고, `[Symbol.iterator]()` 를 부를 때마다 **새** 이터레이터를 내주므로 여러 번 순회할 수 있습니다. 반면 이터레이터는 한 번 끝까지 가면 되돌릴 수 없습니다. 뒤에서 볼 제너레이터 객체는 이터레이터이면서 "자기 자신을 돌려주는" 이터러블이라서, `for...of` 에 넣을 수는 있지만 **한 번만** 순회됩니다.

▶ 오른쪽 IDE의 `examples/01_iterable_protocol.ts` 를 실행해 보세요. `next()` 를 손으로 호출해 보고, 직접 만든 클래스가 `for...of`·스프레드·구조 분해에서 동작하는 것을 확인합니다.

## 핵심 개념 2: 제너레이터

이터레이터를 손으로 쓰려면 "지금 어디까지 왔는지"를 변수에 직접 관리해야 해서 번거롭습니다. **제너레이터(generator) 함수**는 이것을 언어가 대신해 줍니다. `function*` 로 선언하고, 값을 내줄 자리에 `yield` 를 씁니다.

```ts
function* orderNumbers(prefix: string, start: number): Generator<string> {
  let next = start;
  while (true) {                       // 무한 루프지만 멈춰 있을 수 있어 안전합니다
    yield `${prefix}-${next}`;         // 값을 내주고 여기서 "일시 정지"
    next += 1;
  }
}

const numbers = orderNumbers("ORD", 1);   // 아직 본문은 한 줄도 실행되지 않았습니다
numbers.next().value;   // "ORD-1"  — 첫 yield 까지 실행하고 멈춤
numbers.next().value;   // "ORD-2"  — 멈춘 자리에서 이어서 다음 yield 까지
```

제너레이터 함수를 호출하면 본문이 실행되는 것이 아니라 **제너레이터 객체**(이터레이터)가 만들어집니다. `next()` 를 부를 때마다 본문이 다음 `yield` 까지만 실행되고 멈춥니다. 지역 변수(`next`)는 멈춰 있는 동안에도 유지됩니다. 앞에서 배운 클로저 카운터와 하는 일은 같지만, "어디까지 실행했는가"까지 기억해 준다는 점이 다릅니다.

여기서 나오는 성질이 **지연 평가(lazy evaluation)** 입니다. 값은 요청받은 순간에만 계산됩니다. 그래서 위처럼 끝이 없는 시퀀스도 표현할 수 있고, 필요한 만큼만 꺼내 쓰면 됩니다.

제너레이터는 다른 이터러블을 받아 가공하는 **파이프라인의 한 단계**로 쓰기 좋습니다.

```ts
function* take(source: Iterable<string>, limit: number): Generator<string> {
  if (limit <= 0) return;
  let count = 0;
  for (const value of source) {
    yield value;
    count += 1;
    if (count >= limit) return;        // return 은 제너레이터를 끝냅니다(done: true)
  }
}

[...take(orderNumbers("ORD", 1), 3)];  // ["ORD-1", "ORD-2", "ORD-3"]
```

`yield*` 는 다른 이터러블의 값을 통째로 이어서 내줍니다(`yield* otherIterable`). 여러 소스를 이어 붙이거나 트리를 재귀적으로 순회할 때 씁니다.

> [!WARNING]
> 무한 제너레이터를 **통째로** 소비하려 하면 프로그램이 끝나지 않습니다. `[...orderNumbers("ORD", 1)]`, `Array.from(...)`, 조건 없는 `for...of` 가 그렇습니다. 무한 시퀀스는 반드시 `take` 처럼 개수를 제한하거나 `break` 조건을 두고 소비합니다.

▶ `examples/02_generators.ts` 를 실행해 보세요. 로그를 한 줄씩 파싱하는 제너레이터 파이프라인이 필요한 건수만 처리하고 멈추는 것을, 실제 파싱 횟수 출력으로 확인합니다.

## 핵심 개념 3: Map 과 Set

### Map — 키로 값을 찾는 그릇

"키 → 값" 저장소로 지금까지는 객체를 썼습니다. `Map` 은 이 용도에 맞춰 만든 전용 컬렉션입니다.

```ts
const stock = new Map<string, number>();     // 키는 string, 값은 number
stock.set("KB-0087", 12);
stock.set("MS-0031", 0);

stock.get("KB-0087");     // 12
stock.get("XX-0000");     // undefined — 타입도 number | undefined
stock.has("MS-0031");     // true (값이 0 이어도 "있음")
stock.size;               // 2
stock.delete("MS-0031");

for (const [sku, quantity] of stock) { /* 넣은 순서대로 순회 */ }
```

| | 객체 `{}` | `Map` |
|---|---|---|
| 키로 쓸 수 있는 것 | 문자열·심벌 (숫자는 문자열로 바뀜) | 모든 값 (객체, 숫자, 불리언 포함) |
| 크기 | `Object.keys(o).length` | `map.size` |
| 순회 | `Object.entries` 로 변환해야 함 | 그 자체가 이터러블, 넣은 순서 보장 |
| 처음부터 들어 있는 키 | 프로토타입의 `toString` 등이 보임 | 없음 |
| JSON 변환 | 바로 됨 | 직접 변환해야 함 (`[...map]`, `Object.fromEntries(map)`) |
| 잦은 추가·삭제 | 느려질 수 있음 | 이 용도로 최적화됨 |

판단 기준은 이렇습니다. **필드가 고정된 "레코드"(주문, 사용자)는 객체, 실행 중에 키가 늘고 줄어드는 "사전"(상품 코드별 재고, ID 별 캐시)은 `Map`** 입니다. 특히 키가 사용자 입력에서 온다면 `Map` 이 안전합니다. 객체는 앞 강의에서 본 것처럼 프로토타입 체인을 따라가므로, `counts["toString"]` 이나 `counts["constructor"]` 처럼 넣은 적 없는 키가 "있는" 것으로 읽힙니다.

`get` 의 반환 타입이 `number | undefined` 인 점은 불편이 아니라 장점입니다. 없는 키를 읽을 수 있다는 사실을 컴파일러가 잊지 않게 해 줍니다. 등장 횟수를 셀 때의 관용구는 다음과 같습니다.

```ts
const counts = new Map<string, number>();
for (const word of words) {
  counts.set(word, (counts.get(word) ?? 0) + 1);
}
```

분류별로 묶는 일은 `Map.groupBy(orders, (order) => order.status)` 한 줄로 할 수 있습니다.

### Set — 중복 없는 모음

`Set` 은 같은 값을 한 번만 담는 컬렉션입니다. "들어 있는가"를 빠르게 확인하는 데 최적화되어 있습니다.

```ts
const seen = new Set<string>();
seen.add("A-1001");
seen.add("A-1001");       // 이미 있으므로 변화 없음
seen.size;                // 1
seen.has("A-1001");       // true

const unique = [...new Set(["서울", "부산", "서울"])];   // ["서울", "부산"] — 중복 제거 관용구
```

배열의 `includes` 는 처음부터 하나씩 비교하므로 요소가 많을수록 느려지지만, `Set` 의 `has` 는 크기와 거의 무관하게 빠릅니다. 큰 목록에 대해 포함 여부를 반복해서 확인한다면 `Set` 으로 바꾸는 것만으로 성능 문제가 사라지는 경우가 많습니다.

> [!CAUTION]
> `Map` 의 키와 `Set` 의 값이 "같은가"는 `===` 와 거의 같은 기준으로 판단합니다. 따라서 **객체는 참조가 같아야 같은 것**입니다. `set.add({ id: 1 }); set.has({ id: 1 })` 은 `false` 입니다. 내용으로 중복을 걸러 내려면 `order.id` 같은 원시 값을 키로 쓰세요.

두 집합의 합집합·교집합을 구하는 `union`, `intersection`, `difference` 같은 메서드도 ES2025 에 추가되었습니다. 이 실습 환경의 Node 22 에서는 실행되지만, 타입 검사 설정(`lib`)이 ES2024 기준이라 타입 오류가 납니다. 실행 환경이 지원하는 기능과 타입 검사가 아는 기능은 별개의 설정이라는 점을 보여 주는 예이며, [tsconfig와 strict](/courses/typescript/05-practical-typescript/01-tsconfig)에서 다룹니다.

## 핵심 개념 4: WeakMap

객체를 키로 쓰는 `Map` 에는 숨은 비용이 있습니다. `Map` 이 키를 붙잡고 있으므로, 프로그램의 다른 곳에서 그 객체를 더 이상 쓰지 않아도 **`Map` 에 들어 있는 한 메모리에서 해제되지 않습니다.** 요청 객체마다 부가 정보를 `Map` 에 넣어 두고 지우는 것을 잊으면 서버 메모리가 계속 늘어납니다.

`WeakMap` 은 키를 **약하게(weak)** 참조합니다. 키 객체를 가리키는 곳이 `WeakMap` 말고는 없어지면, 가비지 컬렉터(garbage collector, 쓰지 않는 메모리를 회수하는 장치)가 그 객체와 딸린 값을 함께 회수할 수 있습니다.

```ts
type Session = { userId: string };

const lastSeen = new WeakMap<Session, number>();   // 세션 객체에 "딸린" 부가 데이터

function touch(session: Session, now: number): void {
  lastSeen.set(session, now);
}
// session 객체가 버려지면 lastSeen 의 항목도 알아서 사라집니다. 지우는 코드가 필요 없습니다.
```

대가로 제약이 있습니다. 키는 객체여야 하고(문자열·숫자 불가), **순회할 수 없으며 `size` 도 없습니다.** 언제 회수될지 알 수 없는 항목을 나열할 수는 없기 때문입니다. `get`, `set`, `has`, `delete` 만 됩니다.

쓰임새는 분명합니다. **내가 소유하지 않은 객체에 정보를 덧붙일 때**(DOM 요소별 상태, 요청 객체별 메타데이터), 그리고 **객체를 입력으로 하는 계산의 캐시**입니다. 같은 성질의 `WeakSet` 은 "이 객체를 이미 처리했는가" 표시에 씁니다.

| 필요한 것 | 고를 것 |
|---|---|
| 순서가 있는 목록, 인덱스 접근 | 배열 |
| 필드가 고정된 레코드 | 객체 (`type` 으로 모양 정의) |
| 실행 중에 키가 변하는 사전, 원시 값이 아닌 키 | `Map` |
| 중복 제거, 포함 여부 확인 | `Set` |
| 객체의 수명에 맞춰 사라져야 하는 부가 데이터·캐시 | `WeakMap` / `WeakSet` |

▶ `examples/03_map_set_weakmap.ts` 를 실행해 보세요. 객체를 사전으로 쓸 때의 함정, `Map` 으로 집계하고 `Set` 으로 중복을 제거하는 모습, `WeakMap` 캐시가 같은 객체에 대해 계산을 한 번만 하는 것을 확인합니다.

## 핵심 개념 5: 이터레이터 헬퍼

배열의 `map`·`filter` 는 편리하지만 단계마다 새 배열을 만들고 전체를 처리합니다. 제너레이터는 지연 평가되지만 `take`, `filter` 같은 단계를 직접 써야 했습니다. **이터레이터 헬퍼(iterator helpers)** 는 ES2025 에 들어온 기능으로, 이터레이터에 직접 `map`, `filter`, `take`, `drop`, `flatMap`, `some`, `every`, `find`, `reduce`, `toArray` 를 붙여 줍니다. Node 22 에서 동작합니다.

```ts
function* naturals(): Generator<number> {
  let n = 1;
  while (true) yield n++;
}

const result = naturals()               // 무한 시퀀스
  .filter((n) => n % 3 === 0)           // 지연: 아직 아무것도 계산하지 않음
  .map((n) => n * n)                    // 지연
  .take(4)                              // 지연: 네 개까지만
  .toArray();                           // 여기서 비로소 값을 끌어당깁니다 → [9, 36, 81, 144]
```

배열 메서드와 모양은 같지만 동작 방식이 다릅니다. 배열은 **단계별로 전체**를 처리하고, 이터레이터 헬퍼는 **값 하나가 모든 단계를 통과한 뒤** 다음 값으로 넘어갑니다. `take(4)` 가 채워지면 앞 단계들도 더 이상 일하지 않습니다. 도입부의 로그 예가 다섯 건을 찾는 즉시 멈추게 되는 것입니다.

배열, `Set`, `Map` 에서 시작하려면 먼저 이터레이터를 얻습니다. `array.values()`, `map.entries()`, `set.values()` 가 이터레이터를 돌려주고, 임의의 이터러블은 `Iterator.from(iterable)` 로 감쌀 수 있습니다.

```ts
const firstBig = orders.values().filter((o) => o.amount >= 100000).take(1).toArray();
```

| 메서드 | 성격 | 설명 |
|---|---|---|
| `map`, `filter`, `take`, `drop`, `flatMap` | 지연 (새 이터레이터를 돌려줌) | 호출만으로는 아무것도 계산하지 않음 |
| `toArray`, `reduce`, `forEach`, `some`, `every`, `find` | 소비 (값을 끌어당김) | 이 중 하나가 호출되어야 파이프라인이 움직임 |

> [!TIP]
> 지연 파이프라인이 항상 더 좋은 것은 아닙니다. 수백 건짜리 배열을 전부 변환하는 일이라면 배열 메서드가 더 단순하고 충분히 빠릅니다. 이터레이터 헬퍼는 **데이터가 크거나 끝이 없을 때, 그리고 앞부분 일부만 필요할 때** 값을 합니다. 또 하나 주의할 점은 이터레이터가 일회용이라는 것입니다. 한 번 소비한 파이프라인을 다시 쓰면 빈 결과가 나옵니다.

## 실무에서는

**함수의 입력은 넓게, 출력은 구체적으로.** 순회만 할 매개변수는 `Iterable<T>` 로 받으면 호출하는 쪽이 배열·`Set`·제너레이터 무엇이든 넘길 수 있습니다. 반환은 호출자가 바로 쓸 수 있게 배열이나 `Map` 처럼 구체적인 타입으로 줍니다.

**제너레이터는 "큰 것을 조금씩"에 씁니다.** 페이지 단위로 내려오는 API 결과, 큰 파일의 줄, 트리 구조의 순회처럼 전체를 메모리에 올리기 부담스러운 경우입니다. 비동기 데이터에는 같은 구조의 `async function*` 과 `for await...of` 가 쓰이고, Node 의 스트림도 이 방식으로 읽을 수 있습니다. 비동기는 이 모듈의 뒤 강의에서 다룹니다.

**ID 로 찾는 일이 반복되면 `Map` 으로 인덱스를 만듭니다.** 주문 목록을 돌면서 매번 `customers.find((c) => c.id === order.customerId)` 를 부르면 두 목록의 크기를 곱한 만큼 비교합니다. 먼저 `new Map(customers.map((c) => [c.id, c]))` 를 한 번 만들고 `get` 으로 찾으면 목록이 커져도 느려지지 않습니다. 코드 리뷰에서 가장 자주 지적되는 성능 문제 중 하나입니다.

**`Map`·`Set` 은 JSON 으로 그대로 나가지 않습니다.** `JSON.stringify(new Map(...))` 의 결과는 `{}` 입니다. 경계를 넘길 때는 `[...map]`(쌍의 배열)이나 `Object.fromEntries(map)` 으로 바꾸고, 받을 때는 `new Map(Object.entries(obj))` 로 되돌립니다.

**캐시에는 끝이 있어야 합니다.** 문자열 키의 `Map` 캐시는 스스로 줄어들지 않습니다. 키가 객체라면 `WeakMap` 을, 그렇지 않다면 최대 크기나 만료 시간을 둡니다.

## 정리

- 이터러블은 `[Symbol.iterator]()` 로 이터레이터를 내주고, 이터레이터는 `next()` 로 `{ value, done }` 을 내줍니다. `for...of`·스프레드·구조 분해가 이 약속을 사용합니다.
- 제너레이터(`function*`, `yield`)는 실행을 멈췄다 이어 가며 값을 하나씩 내주는 이터레이터를 쉽게 만듭니다. 값은 요청받을 때만 계산됩니다(지연 평가).
- 키가 변하는 사전은 `Map`, 중복 제거와 포함 확인은 `Set`, 객체 수명에 묶인 부가 데이터는 `WeakMap` 을 씁니다. 객체 키와 값은 참조로 비교됩니다.
- 이터레이터 헬퍼는 `map`·`filter`·`take` 를 지연 방식으로 제공해, 필요한 만큼만 계산하는 파이프라인을 만듭니다.
- 이터레이터는 일회용이고, 무한 시퀀스는 반드시 제한을 두고 소비합니다.

실습 과제(`exercise.ts`)에서는 범위를 만드는 제너레이터, 지연 동작하는 `chunk`, `Map` 으로 단어 세기, `Set` 으로 중복 제거, 이터레이터 헬퍼 파이프라인을 구현합니다. 채점은 결과뿐 아니라 **원본을 필요한 만큼만 소비했는지**도 확인합니다.

## 다음 강의 예고

지금까지의 코드는 위에서 아래로 한 줄씩, 기다림 없이 실행되었습니다. 다음 강의 [이벤트 루프와 Promise](/courses/typescript/02-javascript-core/04-event-loop-promises)에서는 네트워크 요청이나 타이머처럼 "나중에 끝나는 일"을 JavaScript 가 어떻게 다루는지, 그 바탕인 이벤트 루프와 Promise 를 배웁니다.
