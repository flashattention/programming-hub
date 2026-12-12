---
title: "스코프·클로저·this"
summary: "변수가 어디에서 보이는지를 정하는 렉시컬 스코프, 선언 전에 접근할 때 일어나는 일(호이스팅과 TDZ), 함수가 바깥 변수를 기억하는 클로저, 그리고 호출 방식에 따라 달라지는 this 바인딩 규칙을 다룹니다. 콜백으로 넘긴 메서드에서 this 가 사라지는 버그를 재현하고 고칩니다."
duration: 50
level: 초급
tags: [javascript, typescript, scope, closure, this, hoisting]
requiresKey: false
objectives:
  - 렉시컬 스코프 규칙으로 어떤 식별자가 어느 변수를 가리키는지 추적할 수 있다
  - var·let·const·함수 선언의 호이스팅 차이와 TDZ 를 설명할 수 있다
  - 클로저로 비공개 상태를 가진 함수(카운터, once, 메모이제이션)를 만들 수 있다
  - 네 가지 this 바인딩 규칙과 화살표 함수의 this 를 구분해 this 값을 예측할 수 있다
  - 메서드를 콜백으로 넘길 때 this 가 사라지는 문제를 진단하고 고칠 수 있다
---

## 왜 필요한가요?

다음 세 가지는 JavaScript 를 쓰는 사람이라면 누구나 한 번은 겪는 장면입니다.

- 버튼 다섯 개에 클릭 처리를 달았는데 어느 버튼을 눌러도 "5번"이 찍힌다.
- 잘 동작하던 `logger.log` 를 `setTimeout(logger.log, 1000)` 처럼 넘겼더니 `Cannot read properties of undefined` 로 죽는다.
- 분명히 선언한 변수인데 `Cannot access 'x' before initialization` 이 난다.

세 문제 모두 문법을 몰라서가 아니라 **실행 모델**을 몰라서 생깁니다. 이름이 어느 변수를 가리키는지(스코프), 함수가 만들어진 곳의 변수를 어떻게 계속 쓰는지(클로저), 함수 안의 `this` 가 무엇인지(this 바인딩)는 JavaScript 의 뼈대입니다. 앞 모듈에서 "함수를 돌려주는 함수가 바깥 값을 기억한다"고만 하고 넘어갔던 것도 여기서 설명합니다.

React 의 훅, 이벤트 처리기, 타이머, 미들웨어처럼 현업에서 매일 쓰는 것들이 전부 클로저 위에 서 있습니다. 그리고 TypeScript 는 이 영역의 실수 상당수를 컴파일 단계에서 잡아 주지만, 전부는 아닙니다. 어디까지 잡아 주는지도 함께 봅니다.

## 핵심 개념 1: 렉시컬 스코프

**스코프(scope)** 는 "이 이름을 쓸 수 있는 범위"입니다. JavaScript 에서 스코프를 만드는 것은 세 가지입니다.

- **모듈(파일) 스코프**: 파일 최상위에 선언한 것. `import`/`export` 가 있는 파일은 파일마다 스코프가 따로입니다.
- **함수 스코프**: 함수의 매개변수와 본문에서 선언한 것.
- **블록 스코프**: `{ }` 로 감싼 구역(`if`, `for`, 그냥 중괄호)에서 `let`·`const` 로 선언한 것.

스코프는 안쪽에서 바깥쪽으로 겹겹이 쌓입니다. 이름을 만나면 엔진은 **가장 안쪽 스코프부터 바깥으로** 한 단계씩 나가며 찾고, 처음 발견한 것을 씁니다. 안에서 밖은 보이지만 밖에서 안은 보이지 않습니다.

```ts
const taxRate = 0.1;                       // 모듈 스코프

function priceWithTax(price: number) {     // 함수 스코프: price
  const tax = price * taxRate;             // 바깥의 taxRate 를 찾아 씀
  if (tax > 1000) {
    const note = "고액";                    // 블록 스코프: note
    console.log(note, tax);
  }
  // console.log(note);                    // 오류: note 는 if 블록 안에서만 보입니다
  return price + tax;
}
```

여기서 핵심 규칙이 나옵니다. **어느 변수를 가리키는지는 함수를 "어디서 호출했는가"가 아니라 "어디에 적었는가"로 정해집니다.** 코드의 글자 배치(lexical)만 보고 결정된다고 해서 **렉시컬 스코프(lexical scope)** 라고 합니다.

```ts
const region = "서울";

function printRegion() {
  console.log(region);       // 이 함수가 "적힌" 자리에서 보이는 region → "서울"
}

function run() {
  const region = "부산";      // 이름만 같은 별개의 변수
  printRegion();             // "서울" — 호출한 자리의 region 은 관계없습니다
}
```

안쪽 스코프에서 바깥과 같은 이름을 선언하면 안쪽 것이 바깥 것을 가립니다. 이것을 **섀도잉(shadowing)** 이라 합니다. 문법적으로는 합법이지만 읽는 사람을 헷갈리게 하므로 피하는 것이 좋습니다.

## 핵심 개념 2: 호이스팅과 TDZ

엔진은 스코프에 들어설 때 그 안의 **선언을 먼저 등록**한 다음 코드를 위에서부터 실행합니다. 선언이 스코프 맨 위로 끌어올려진 것처럼 보여서 **호이스팅(hoisting)** 이라고 부릅니다. 선언의 종류에 따라 "등록된 직후의 상태"가 다릅니다.

| 선언 | 스코프 | 선언 줄에 도달하기 전의 상태 |
|---|---|---|
| `function f() {}` | 함수 | 이미 호출할 수 있음 |
| `var x` | 함수 (블록을 무시) | `undefined` 로 채워져 있음 |
| `let x` / `const x` / `class C` | 블록 | 등록은 됐지만 **접근하면 오류** |

`let`·`const` 변수가 등록된 시점부터 선언 줄이 실행될 때까지의 구간을 **TDZ(Temporal Dead Zone, 일시적 사각지대)** 라고 합니다. 이 구간에서 변수를 읽으면 `ReferenceError: Cannot access 'x' before initialization` 이 납니다.

```ts
function report() {
  return discountRate * 100;   // 호출 시점에 discountRate 가 TDZ 에 있으면 ReferenceError
}

// report();                   // 여기서 호출하면 오류
const discountRate = 0.15;
report();                      // 15 — 선언이 실행된 뒤라 정상
```

TDZ 는 불편해 보이지만 안전장치입니다. `var` 는 같은 상황에서 오류 없이 `undefined` 를 내놓았고, 그 값이 계산에 섞여 `NaN` 이 되어 멀리서 터졌습니다. TDZ 는 문제를 원인 지점에서 드러냅니다. TypeScript 도 같은 스코프 안에서 선언보다 먼저 쓰는 코드는 컴파일 오류(TS2448)로 잡습니다. 다만 위 예처럼 **함수 안에서 참조하고 그 함수를 일찍 호출하는 경우**는 정적으로 판단할 수 없어 통과시키므로, 실행 중에 TDZ 오류를 만날 수 있습니다.

### var 를 쓰지 않는 이유

`var` 는 블록을 무시하고 **함수 전체**가 스코프입니다. 그리고 반복문에서 결정적인 차이를 만듭니다. `for (let i ...)` 는 **반복마다 새 `i`** 를 만들지만 `for (var i ...)` 의 `i` 는 **하나뿐**입니다.

```ts
const tasks: (() => void)[] = [];
for (var i = 1; i <= 3; i++) {
  tasks.push(() => console.log(`${i}번 버튼`));
}
tasks.forEach((task) => task());   // "4번 버튼" 이 세 번 출력됩니다
```

세 함수가 모두 같은 `i` 하나를 보고 있고, 함수가 실행될 때는 반복이 끝나 `i` 가 4 이기 때문입니다. 도입부의 "어느 버튼을 눌러도 같은 번호" 버그가 이것입니다. `var` 를 `let` 으로 바꾸면 반복마다 별개의 `i` 가 생겨 1, 2, 3 이 출력됩니다. 새 코드에서 `var` 를 쓸 이유는 없습니다.

▶ 오른쪽 IDE의 `examples/01_scope_hoisting.ts` 를 실행해 보세요. 렉시컬 스코프, 함수 선언의 호이스팅, `var` 의 `undefined` 와 `let` 의 TDZ 오류, 반복문에서의 차이를 출력으로 확인합니다.

## 핵심 개념 3: 클로저

함수는 만들어질 때 **자신이 적힌 자리의 스코프에 대한 연결**을 함께 갖습니다. 이 "함수 + 그 함수가 만들어진 스코프"의 묶음을 **클로저(closure)** 라고 합니다. 렉시컬 스코프의 당연한 귀결이지만, 바깥 함수가 **끝난 뒤에도** 연결이 유지된다는 점에서 위력이 나옵니다.

```ts
function createCounter() {
  let count = 0;                 // createCounter 의 지역 변수
  return () => {
    count += 1;                  // 바깥 스코프의 count 를 읽고 씁니다
    return count;
  };
}

const nextOrderNo = createCounter();
nextOrderNo();   // 1
nextOrderNo();   // 2  — createCounter 는 이미 끝났지만 count 는 살아 있습니다

const nextTicketNo = createCounter();
nextTicketNo();  // 1  — 호출할 때마다 새 스코프, 새 count
```

```mermaid
flowchart LR
    subgraph S1["createCounter() 첫 번째 호출의 스코프"]
      C1["count = 2"]
    end
    subgraph S2["createCounter() 두 번째 호출의 스코프"]
      C2["count = 1"]
    end
    F1["nextOrderNo<br/>(함수)"] -- "스코프 연결" --> S1
    F2["nextTicketNo<br/>(함수)"] -- "스코프 연결" --> S2
```

정확히 이해해야 할 점이 세 가지 있습니다.

**클로저는 값의 복사본이 아니라 변수 자체를 붙잡습니다.** 그래서 `count` 를 바꾸면 다음 호출에서 바뀐 값이 보입니다. 앞에서 본 `var` 반복문 버그도 같은 원리입니다. 세 함수가 "그 순간의 값"이 아니라 "변수 `i`"를 붙잡았기 때문입니다.

**바깥 함수를 호출할 때마다 스코프가 새로 만들어집니다.** `nextOrderNo` 와 `nextTicketNo` 는 서로의 `count` 에 영향을 주지 않습니다.

**붙잡힌 변수는 밖에서 접근할 방법이 없습니다.** `count` 를 바꿀 수 있는 것은 돌려받은 함수뿐입니다. 클로저가 **비공개 상태**를 만드는 수단이 되는 이유입니다.

### 클로저로 만드는 실용 패턴

**설정을 기억하는 함수.** 앞 모듈의 `percentOff(10)` 이 이것입니다. 인자로 받은 `percent` 가 클로저에 남습니다.

**한 번만 실행(once).** 초기화, 결제 요청처럼 두 번 실행되면 안 되는 동작을 감쌉니다.

```ts
function once(action: () => string): () => string {
  let done = false;
  let result = "";
  return () => {
    if (!done) {
      result = action();
      done = true;
    }
    return result;
  };
}
```

**메모이제이션(memoization).** 계산 결과를 클로저 안의 캐시에 저장해 같은 입력에 대해 다시 계산하지 않습니다.

```ts
function memoize(compute: (key: string) => number): (key: string) => number {
  const cache = new Map<string, number>();   // Map 은 키-값 저장소입니다(이 모듈 3강에서 자세히)
  return (key) => {
    if (!cache.has(key)) {
      cache.set(key, compute(key));
    }
    return cache.get(key)!;                  // 위에서 넣었으므로 반드시 있습니다(! 는 "없지 않다"는 단언)
  };
}
```

> [!WARNING]
> 클로저가 살아 있는 동안 그 스코프의 변수도 메모리에서 해제되지 않습니다. 커다란 배열을 붙잡은 콜백을 이벤트 처리기나 타이머에 등록해 두고 해제하지 않으면 메모리 누수가 됩니다. 끝없이 커지는 캐시도 같은 문제입니다. 오래 사는 클로저가 무엇을 붙잡고 있는지 의식해야 합니다.

▶ `examples/02_closures.ts` 를 실행해 보세요. 카운터 두 개가 독립된 상태를 갖는 모습, `once` 와 `memoize` 가 실제 호출 횟수를 줄이는 모습을 확인합니다.

## 핵심 개념 4: this 바인딩 규칙

`this` 는 스코프와 정반대로 동작합니다. 변수는 "어디에 적었는가"로 정해지지만, **`this` 는 함수를 "어떻게 호출했는가"로 정해집니다.** 같은 함수라도 호출 방식이 다르면 `this` 가 다릅니다. 규칙은 네 가지이고, 여기에 화살표 함수의 예외가 하나 있습니다.

| 호출 형태 | `this` | 예 |
|---|---|---|
| `new` 호출 | 새로 만들어진 객체 | `new Cart()` |
| 명시적 지정 | 지정한 값 | `fn.call(obj)`, `fn.apply(obj)`, `fn.bind(obj)()` |
| 메서드 호출 | 점(`.`) 앞의 객체 | `cart.total()` → `cart` |
| 그냥 호출 | `undefined` (엄격 모드) | `fn()` |

위에서부터 우선순위가 높습니다. 그리고 **화살표 함수는 자기 `this` 가 없습니다.** 화살표 함수 안의 `this` 는 일반 변수처럼 렉시컬 스코프를 따라, 화살표 함수가 **적힌 자리의 바깥 `this`** 를 그대로 씁니다. 호출 방식의 영향을 받지 않고 `call`·`bind` 로도 바꿀 수 없습니다.

```mermaid
flowchart TD
    A["함수 안의 this 는 무엇인가?"] --> B{"화살표 함수인가?"}
    B -- "예" --> C["바깥 스코프의 this<br/>(적힌 자리로 결정)"]
    B -- "아니오" --> D{"new 로 호출?"}
    D -- "예" --> E["새로 만든 객체"]
    D -- "아니오" --> F{"call / apply / bind?"}
    F -- "예" --> G["지정한 값"]
    F -- "아니오" --> H{"obj.method() 형태?"}
    H -- "예" --> I["점 앞의 obj"]
    H -- "아니오" --> J["undefined"]
```

> [!NOTE]
> 표의 "그냥 호출하면 `undefined`"는 엄격 모드(strict mode) 기준입니다. ES 모듈과 `class` 본문은 항상 엄격 모드이고 TypeScript 도 엄격 모드 코드를 만들어 내므로, 현대 코드에서는 이 규칙만 기억하면 됩니다. 옛 비엄격 스크립트에서는 전역 객체(브라우저의 `window`)가 되었습니다.

### 사라지는 this

실무에서 문제가 되는 것은 거의 항상 한 가지 상황입니다. **메서드를 객체에서 떼어 내 함수 값으로 넘기는 순간, 점 앞의 객체가 사라집니다.**

```ts
const logger = {
  prefix: "[주문]",
  log(message: string) {
    console.log(`${this.prefix} ${message}`);
  },
};

logger.log("결제 완료");            // "[주문] 결제 완료" — 메서드 호출, this 는 logger

const log = logger.log;            // 함수만 꺼냈습니다
log("결제 완료");                   // TypeError — 그냥 호출, this 는 undefined

setTimeout(logger.log, 1000);      // 같은 문제: 타이머는 나중에 "그냥 호출"합니다
orders.forEach(logger.log);        // 같은 문제
```

`logger.log` 라고 쓰는 것은 "함수 값을 꺼내는 것"일 뿐, `logger` 와의 연결을 함께 가져오지 않습니다. 고치는 방법은 세 가지입니다.

```ts
// 1) 화살표 함수로 감싸 "메서드 호출" 형태를 유지한다 — 가장 흔한 방법
setTimeout(() => logger.log("결제 완료"), 1000);

// 2) bind 로 this 를 고정한 새 함수를 만든다
const boundLog = logger.log.bind(logger);

// 3) 처음부터 this 를 쓰지 않는다 — 클로저로 상태를 붙잡는다
function createLogger(prefix: string) {
  return { log: (message: string) => console.log(`${prefix} ${message}`) };
}
```

세 번째 방법을 눈여겨보세요. `this.prefix` 대신 클로저 변수 `prefix` 를 쓰면 함수를 어떻게 넘기든 동작합니다. 변수는 적힌 자리로 결정되기 때문입니다. 요즘 JavaScript 코드가 `this` 보다 클로저를 선호하는 큰 이유입니다.

반대 방향의 실수도 있습니다. **객체 리터럴의 메서드를 화살표 함수로 쓰면** `this` 가 그 객체가 아니라 바깥(모듈 최상위에서는 `undefined`)이 됩니다. 메서드는 `log(message) { ... }` 단축 문법으로 쓰고, 메서드 **안에서** 넘기는 콜백을 화살표 함수로 쓰는 것이 올바른 조합입니다. 그래야 콜백이 메서드의 `this` 를 그대로 이어받습니다.

### TypeScript 가 도와주는 부분

TypeScript 의 엄격 모드는 `this` 의 타입을 알 수 없는 곳에서 `this` 를 쓰면 오류(TS2683)를 냅니다. 함수가 기대하는 `this` 를 타입으로 적을 수도 있습니다. 첫 번째 매개변수 자리에 `this` 라는 이름으로 쓰며, 이것은 실제 매개변수가 아니라 타입 선언일 뿐이어서 실행 전에 지워집니다.

```ts
function describe(this: { prefix: string }, message: string): string {
  return `${this.prefix} ${message}`;
}

describe("안녕");                          // 오류 TS2684: this 가 맞지 않습니다
describe.call({ prefix: "[알림]" }, "안녕"); // 통과
```

하지만 **메서드를 떼어 내 넘기는 실수는 기본 설정의 TypeScript 가 잡지 못합니다.** `const log = logger.log; log("...")` 는 타입 검사를 통과하고 실행 중에 죽습니다. 이 실수는 타입 정보를 쓰는 린트 규칙(typescript-eslint 의 `unbound-method`)이 잡아 줍니다. 타입 검사를 통과했다고 안심할 수 없는 대표적인 영역입니다.

▶ `examples/03_this_binding.ts` 를 실행해 보세요. 같은 함수가 호출 방식에 따라 서로 다른 `this` 를 받는 모습, 떼어 낸 메서드가 실패하는 모습과 세 가지 해결책을 확인합니다.

## 실무에서는

**상태를 숨기는 기본 도구는 클로저입니다.** 모듈 최상위의 `let` 변수는 그 파일의 모든 함수가 고칠 수 있어 추적이 어렵습니다. 상태를 만드는 함수 안에 넣고 필요한 동작만 돌려주면, 그 상태를 건드릴 수 있는 코드가 눈에 보이는 몇 줄로 한정됩니다.

**"낡은 클로저(stale closure)"를 의심하세요.** 클로저는 변수를 붙잡지만, 붙잡은 변수가 "그 시점에 만들어진 것"이라는 점은 변하지 않습니다. React 에서 렌더링마다 상태 변수가 새로 만들어지기 때문에, 오래전에 등록한 콜백이 옛 렌더링의 값을 계속 보는 버그가 흔합니다. 원인은 이 강의의 `for (let ...)` 예와 같습니다. 반복(렌더링)마다 별개의 변수가 생깁니다.

**콜백에는 화살표 함수를 기본으로.** `items.map((item) => this.format(item))` 처럼 쓰면 `this` 문제 자체가 생기지 않습니다. `items.map(this.format)` 처럼 메서드를 직접 넘기는 형태는 `format` 이 `this` 를 쓰는 순간 깨집니다.

**라이브러리가 `this` 를 정해 주는 경우에만 일반 함수를 씁니다.** 일부 오래된 API 는 콜백의 `this` 에 의미 있는 값을 넣어 호출합니다. 그런 경우가 아니라면 `this` 에 의존하지 않는 편이 안전합니다.

**`bind` 는 호출할 때마다 새 함수를 만듭니다.** `addEventListener("click", this.onClick.bind(this))` 로 등록하면 나중에 같은 함수로 해제할 수 없습니다. 한 번 만든 함수를 변수에 저장해 등록과 해제에 같이 써야 합니다. 클래스에서 이 문제를 다루는 관용구는 다음 강의에서 봅니다.

## 정리

- 변수가 가리키는 대상은 코드가 **적힌 자리**로 정해집니다(렉시컬 스코프). 안에서 밖으로 찾고, 밖에서 안은 보이지 않습니다.
- 선언은 스코프에 먼저 등록됩니다. 함수 선언은 바로 쓸 수 있고, `var` 는 `undefined`, `let`·`const` 는 TDZ 에 있어 접근하면 오류가 납니다.
- 함수는 만들어진 스코프를 붙잡습니다(클로저). 값이 아니라 변수를 붙잡고, 바깥 함수를 호출할 때마다 새 스코프가 생깁니다.
- `this` 는 **호출 방식**으로 정해집니다: `new` → `call`/`apply`/`bind` → 점 앞의 객체 → `undefined`. 화살표 함수만 바깥의 `this` 를 그대로 씁니다.
- 메서드를 떼어 내 넘기면 `this` 가 사라집니다. 화살표 함수로 감싸거나, `bind` 하거나, 클로저로 `this` 를 쓰지 않게 설계합니다.

실습 과제(`exercise.ts`)에서는 클로저로 주문 번호 발급기, `once`, 호출 횟수를 줄이는 `memoize` 를 만들고, 떼어 내도 동작하는 로거를 완성합니다.

## 다음 강의 예고

다음 강의 [프로토타입과 클래스](/courses/typescript/02-javascript-core/02-prototypes-classes)에서는 `this` 가 본격적으로 쓰이는 곳을 다룹니다. 객체가 다른 객체에게서 기능을 물려받는 프로토타입 체인, 그 위에 얹은 `class` 문법, 진짜로 숨겨지는 `#private` 필드와 상속을 배웁니다.
