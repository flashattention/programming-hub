---
title: "타입 레벨 프로그래밍과 한계"
summary: "튜플 길이·덧셈·불리언 논리처럼 타입 수준에서 계산을 하는 기법과, 변성(variance)·재귀 깊이·유니온 폭발·컴파일 성능 같은 한계를 다룹니다. 타입으로 풀 문제와 런타임 검증·코드 생성으로 넘길 문제를 구분하는 판단 기준을 세웁니다."
duration: 60
level: 전문가
tags: [typescript, type-level-programming, variance, performance, type-limits]
requiresKey: false
objectives:
  - "튜플과 재귀 조건부 타입으로 길이·덧셈·불리언 논리 같은 타입 수준 계산을 구현할 수 있다"
  - "공변·반공변·불변·이변의 차이를 설명하고 in/out 애너테이션으로 의도를 표시할 수 있다"
  - "재귀 깊이·유니온 폭발·분배 조건부 타입이 컴파일 성능과 오류 메시지에 미치는 영향을 진단할 수 있다"
  - "extendedDiagnostics·generateTrace·skipLibCheck 같은 도구로 타입 성능을 측정하고 개선할 수 있다"
  - "타입 수준 해법과 런타임 검증·코드 생성·단순한 타입 설계 중 무엇을 선택할지 근거를 들어 판단할 수 있다"
---

## 왜 필요한가요?

TypeScript 의 타입 시스템은 단순한 라벨이 아니라 작은 프로그래밍 언어입니다. 조건부 타입, 재귀, 튜플, `infer` 를 조합하면 타입 수준에서 길이를 세고, 문자열을 파싱하고, 객체를 변환할 수 있습니다. 라이브러리의 `Awaited`, `ReturnType`, 라우터의 경로 파싱, ORM 의 스키마 추론이 모두 이런 계산 위에 서 있습니다.

```ts
type Length<T extends readonly unknown[]> = T["length"];
type Add<A extends number, B extends number> =
  [...BuildTuple<A>, ...BuildTuple<B>]["length"];
```

이 코드는 런타임에 아무 일도 하지 않지만, 컴파일러는 `Add<2, 3>` 이 `5` 인지 계산합니다. 타입 수준 프로그래밍(type-level programming)은 강력하지만, 잘못 쓰면 컴파일이 느려지고 오류 메시지가 수십 줄이 되며, 작성자 외에는 이해할 수 없는 코드가 됩니다.

이번 강의는 두 가지를 함께 다룹니다. 하나는 타입 수준에서 **무엇을 할 수 있는가**, 다른 하나는 **무엇을 하지 말아야 하는가**입니다. 변성(variance)은 "어떤 타입이 어떤 타입 자리에 들어갈 수 있는가"를 결정하는 규칙이고, 타입 성능은 "그 계산이 얼마나 비싼가"입니다. 이 두 가지를 이해하면 라이브러리 타입을 읽는 수준을 넘어, 우리 제품에 맞는 타입 설계를 판단할 수 있습니다.

## 핵심 개념 1: 타입 수준 계산

타입 수준 계산의 재료는 튜플, 조건부 타입, 재귀, 그리고 `infer` 입니다. 숫자를 직접 더할 수는 없지만, 튜플의 길이를 이용해 작은 자연수 연산을 흉내낼 수 있습니다.

```ts
type BuildTuple<N extends number, T extends unknown[] = []> = T["length"] extends N
  ? T
  : BuildTuple<N, [...T, unknown]>;

type Add<A extends number, B extends number> =
  [...BuildTuple<A>, ...BuildTuple<B>]["length"];

type Five = Add<2, 3>;   // 5
```

`BuildTuple<3>` 은 `[unknown, unknown, unknown]` 이 되고, 두 튜플을 이어 붙인 길이가 합입니다. 튜플 조작도 같은 방식입니다.

```ts
type Length<T extends readonly unknown[]> = T["length"];
type Push<T extends readonly unknown[], U> = [...T, U];
type Concat<T extends readonly unknown[], U extends readonly unknown[]> = [...T, ...U];
```

| 연산 | 타입 | 결과 |
|---|---|---|
| 길이 | `Length<[1, 2, 3]>` | `3` |
| 추가 | `Push<[1, 2], 3>` | `[1, 2, 3]` |
| 연결 | `Concat<[1], [2, 3]>` | `[1, 2, 3]` |
| 합 | `Add<2, 3>` | `5` |
| 불리언 부정 | `Not<true>` | `false` |

불리언 논리도 조건부 타입으로 만들 수 있습니다.

```ts
type Not<B extends boolean> = B extends true ? false : true;
type And<A extends boolean, B extends boolean> = A extends true ? B : false;
type Or<A extends boolean, B extends boolean> = A extends true ? true : B;
```

`never` 와 `any` 판별은 조금 특이합니다.

```ts
type IsNever<T> = [T] extends [never] ? true : false;
type IsAny<T> = 0 extends 1 & T ? true : false;
```

`IsNever` 는 `never` 가 빈 유니온이라 분배하면 결과도 `never` 가 되는 성질을 이용합니다. `[T]` 로 감싸 분배를 막고 "T 전체가 never 인가"를 묻습니다. `IsAny` 는 `any` 와의 교차가 `any` 가 되는 성질을 이용한 관용구입니다. 이런 타입은 라이브러리 내부에서 방어 코드로 쓰이지만, 애플리케이션 코드에서는 자주 필요하지 않습니다.

```mermaid
flowchart LR
    A["숫자 리터럴 2"] --> B["BuildTuple<2>"]
    B --> C["[unknown, unknown]"]
    D["숫자 리터럴 3"] --> E["BuildTuple<3>"]
    E --> F["[unknown, unknown, unknown]"]
    C --> G["스프레드로 연결"]
    F --> G
    G --> H["길이 5"]
```

## 핵심 개념 2: 변성(variance)

변성은 제네릭 타입이 타입 인자의 서브타입 관계를 어떻게 따르는지를 나타냅니다. `Dog` 가 `Animal` 의 서브타입일 때 `Box<Dog>` 와 `Box<Animal>` 의 관계가 어떻게 되는지가 변성입니다.

| 변성 | 규칙 | 예 |
|---|---|---|
| 공변(covariant) | `Dog` → `Animal` 방향 유지 | `() => Dog` 를 `() => Animal` 에 대입 |
| 반공변(contravariant) | 방향 반전 | `(Animal) => void` 를 `(Dog) => void` 에 대입 |
| 불변(invariant) | 양방향 모두 불가 | 읽기·쓰기를 모두 하는 `Box<T>` |
| 이변(bivariant) | 양방향 모두 허용 | 메서드 매개변수(strictFunctionTypes 예외) |

```ts
type Producer<T> = () => T;
const dogProducer: Producer<Dog> = () => dog;
const animalProducer: Producer<Animal> = dogProducer;   // 공변: OK

type Consumer<T> = (value: T) => void;
const animalConsumer: Consumer<Animal> = (animal) => {};
const dogConsumer: Consumer<Dog> = animalConsumer;      // 반공변: OK

// @ts-expect-error — Dog 만 받는 함수를 Animal 자리에 넣으면 Cat 이 들어올 수 있습니다
const badConsumer: Consumer<Animal> = (dog: Dog) => {};
```

출력 위치(반환 타입)는 공변, 입력 위치(매개변수)는 반공변입니다. 그래서 "입력은 넓게, 출력은 좁게"가 안전한 함수 설계의 기본입니다.

### in/out 애너테이션

TypeScript 4.7부터 제네릭 타입 매개변수에 `in`·`out` 을 붙여 변성 의도를 명시할 수 있습니다.

```ts
interface ReadOnlyBox<out T> {
  get(): T;
}

interface WriteOnlyBox<in T> {
  set(value: T): void;
}
```

`out T` 는 "T 는 출력에만 쓰인다"는 뜻으로 공변을, `in T` 는 "T 는 입력에만 쓰인다"는 뜻으로 반공변을 나타냅니다. 컴파일러가 검사하므로, 실제 사용과 다르면 오류가 납니다. 라이브러리 공개 타입에서 의도를 문서화하는 효과도 있습니다.

### 배열의 공변성과 메서드 이변성

TypeScript 의 배열은 공변입니다. `Dog[]` 를 `Animal[]` 에 대입할 수 있습니다.

```ts
const dogs: Dog[] = [dog];
const animals: Animal[] = dogs;
animals.push(cat);   // 컴파일러는 막지 않습니다. dogs 에 Cat 이 섞입니다
```

읽기만 한다면 안전하지만, 쓰기까지 허용하면 타입 구멍이 생깁니다. `readonly Animal[]` 로 받으면 쓰기를 막을 수 있습니다. 또한 `strictFunctionTypes` 는 함수 프로퍼티에는 적용되지만 **메서드 매개변수에는 적용되지 않습니다**(이변). 이 차이 때문에 같은 모양이라도 `{ consume(value: T): void }` 와 `{ consume: (value: T) => void }` 의 대입 가능성이 달라집니다.

## 핵심 개념 3: 타입 성능

타입 수준 계산은 공짜가 아닙니다. 컴파일러는 타입을 인스턴스화하고, 조건을 평가하고, 유니온을 확장합니다. 비용이 커지는 대표적인 원인은 다음과 같습니다.

**재귀 깊이.** `BuildTuple`, `DeepPartial`, `Split` 같은 재귀 타입은 입력이 커질수록 깊어집니다. 컴파일러에는 인스턴스화 깊이 제한이 있어, 결국 `Type instantiation is excessively deep and possibly infinite` 오류가 납니다. 깊이 제한을 두거나 입력 크기를 제한하세요.

**유니온 폭발.** 템플릿 리터럴·매핑·조건부 타입이 유니온을 곱집합으로 확장하면 타입 수가 지수적으로 늘어납니다. 자동 완성 목록이 느려지고, 오류 메시지에 수백 개의 리터럴이 나열됩니다.

**분배 조건부 타입.** `T extends U ? X : Y` 가 큰 유니온에 분배되면 각 멤버마다 평가됩니다. `Exclude`·`Extract` 는 유용하지만, 큰 유니온에 반복 적용하면 비용이 커집니다.

**깊은 중첩.** `Omit<Partial<Pick<...>>>` 처럼 타입을 여러 겹 쌓으면 오류 메시지에서 원본 타입을 찾기 어려워지고, IDE 가 타입을 표시하는 데 시간이 걸립니다.

```mermaid
flowchart TD
    A["타입 인스턴스화"] --> B{"재귀인가"}
    B -->|"예"| C["깊이 증가"]
    C --> D{"깊이 제한 초과"}
    D -->|"예"| E["excessively deep 오류"]
    D -->|"아니오"| F["결과 타입"]
    B -->|"아니오"| G{"유니온 확장"}
    G -->|"예"| H["타입 수 증가"]
    H --> I["자동 완성·오류 메시지 느려짐"]
    G -->|"아니오"| F
```

### 측정 도구

타입 성능은 추측하지 말고 측정합니다.

```bash
tsc --noEmit --extendedDiagnostics
tsc --noEmit --generateTrace trace
```

`--extendedDiagnostics` 는 타입 검사 시간, 인스턴스화 수, 메모리 사용량을 요약합니다. `--generateTrace` 는 Chrome Trace Viewer 로 열 수 있는 추적 파일을 만들어 어떤 타입이 비싼지 보여 줍니다. `--skipLibCheck` 는 `node_modules` 의 선언 파일 검사를 건너뛰어 빌드 시간을 줄입니다. 다만 라이브러리 타입 자체의 문제를 숨길 수 있으므로, 원인 분석 때는 끄고 확인하세요.

IDE 에서는 다음 신호를 관찰합니다.

- 파일을 열 때 자동 완성이 몇 초씩 걸린다.
- 오류 메시지가 화면을 넘길 만큼 길다.
- 같은 파일을 저장할 때마다 타입 검사가 느려진다.
- `tsc` 시간이 코드 변경 없이도 계속 늘어난다.

## 핵심 개념 4: 타입 시스템의 한계

타입 수준 프로그래밍으로 할 수 없는 일을 알아야 합니다.

| 한계 | 설명 | 대안 |
|---|---|---|
| 임의의 산술 | 튜플 길이로 작은 자연수만 가능 | 런타임 계산 |
| 정규식 | 템플릿 리터럴은 정규식이 아님 | 런타임 `RegExp` + 타입 가드 |
| 외부 데이터 검증 | 타입은 실행 중 값을 검사하지 않음 | zod 등 스키마 검증 |
| 부수 효과 | 타입은 값을 만들거나 바꾸지 않음 | 코드 생성·런타임 로직 |
| 무한 재귀 | 컴파일러 깊이 제한 | 깊이 제한·반복문 |
| 성능 | 큰 유니온·깊은 재귀는 비쌈 | 단순한 타입·분할 |

**타입은 데이터를 검증하지 않습니다.** `type User = { id: string }` 은 "이 코드가 id:string 을 기대한다"는 선언일 뿐, 서버 응답이 정말 그런지 확인하지 않습니다. 외부 경계에서는 [런타임 검증](/courses/typescript/05-practical-typescript/02-runtime-validation)이 필요합니다.

**타입은 코드를 생성하지 않습니다.** `RouteParams<"/orders/:id">` 로 매개변수 이름을 계산해도, 실제 경로를 파싱하는 함수는 사람이 작성해야 합니다. 코드 생성이나 런타임 파서가 더 적합한 경우가 많습니다.

**타입은 비즈니스 규칙의 실행기가 아닙니다.** "재고가 0보다 커야 한다", "할인율은 30% 이하" 같은 규칙은 런타임 검증의 영역입니다. 타입으로 표현할 수 있는 것은 "상태의 모양"과 "가능한 조합"입니다.

## 핵심 개념 5: 무엇을 타입으로 풀 것인가

타입 수준 해법을 선택하기 전에 다음 질문을 던집니다.

1. **이 타입이 공개 API 인가?** 라이브러리 소비자가 보는 타입이라면 정확도가 중요합니다. 내부 구현이라면 단순한 타입이 낫습니다.
2. **오류가 났을 때 소비자가 이해할 수 있는가?** 오류 메시지가 원본 타입을 가리키지 않으면 실패입니다.
3. **입력 크기가 제한되는가?** 경로·이벤트 이름처럼 짧고 구조적이면 안전합니다. 사용자 입력·긴 문자열은 위험합니다.
4. **런타임 검증으로 더 싸게 해결할 수 있는가?** 외부 데이터는 스키마 검증이 정답인 경우가 많습니다.
5. **테스트로 고정할 수 있는가?** `Expect<Equal<...>>` 로 의도를 고정하세요.

| 상황 | 선택 |
|---|---|
| 라이브러리 공개 타입, 경로·이벤트 이름 | 타입 수준 계산 |
| 서버 응답·환경 변수·폼 입력 | 런타임 스키마 검증 |
| 반복적인 보일러플레이트 | 코드 생성 또는 매크로 |
| 작은 도메인 규칙 | 브랜드 타입 + 스마트 생성자 |
| 복잡한 타입 변환 | 단순한 타입 + 런타임 함수 |
| 깊은 재귀가 필요한 변환 | 깊이 제한 또는 라이브러리 사용 |

브랜드 타입은 좋은 중간 지점입니다.

```ts
type Brand<T, B extends string> = T & { readonly __brand: B };
type UserId = Brand<string, "UserId">;

function asUserId(value: string): UserId {
  if (!value.startsWith("U-")) throw new Error("사용자 ID 형식이 아닙니다");
  return value as UserId;
}
```

타입 수준 계산 없이도 "검증된 문자열"이라는 의미를 표현하고, 잘못된 대입을 막을 수 있습니다. [에러 처리와 브랜드 타입](/courses/typescript/05-practical-typescript/03-error-handling-branded)에서 더 자세히 다룹니다.

▶ 오른쪽 IDE의 `examples/01_type_computations.ts` 를 실행해 보세요. 튜플 길이·추가·연결·덧셈과 `IsNever`·`IsAny`·`UnionToIntersection` 을 확인합니다. 이어서 `examples/02_variance.ts` 에서 공변·반공변·불변·이변을, `examples/03_limits.ts` 에서 단순화·깊이 제한·성능 측정을 살펴보세요.

## 실무에서는

**라이브러리 타입 읽기.** `Awaited`, `ReturnType`, 라우터의 `RouteParams`, ORM 의 `$inferSelect` 는 모두 타입 수준 계산입니다. 내부 구현을 모두 이해할 필요는 없지만, "이 타입이 어떤 입력을 받아 어떤 결과를 내는가"를 읽을 수 있어야 합니다.

**공개 API 설계.** 라이브러리를 만든다면 타입의 정확도와 오류 메시지가 제품 경험입니다. `Simplify` 로 교차 타입을 펼치고, `NoInfer` 로 추론을 제한하고, 타입 테스트로 계약을 고정하세요.

**점진적 도입.** 기존 코드에 타입 수준 기법을 한 번에 도입하지 않습니다. 먼저 경계에 런타임 검증을 붙이고, 반복이 보이는 곳에 제네릭을, 정말 필요한 곳에만 조건부·매핑 타입을 적용합니다.

**성능 회귀 방지.** CI 에서 `tsc --noEmit` 시간을 측정하고, 급격히 늘어나면 `--extendedDiagnostics` 로 원인을 찾습니다. 타입 테스트는 `tsd`·`vitest` 의 타입 검사 기능으로 자동화할 수 있습니다.

**팀 합의.** 타입 수준 기법은 팀 전체가 읽을 수 있어야 유지됩니다. 주석과 문서로 의도를 남기고, 새로운 패턴은 코드 리뷰에서 설명하세요. "똑똑한 타입"보다 "다음 사람이 고칠 수 있는 타입"이 낫습니다.

## 정리

- 타입 수준에서 튜플 길이·추가·연결·작은 덧셈·불리언 논리를 계산할 수 있습니다.
- 변성은 공변·반공변·불변·이변으로 나뉘고, 입력은 반공변·출력은 공변입니다.
- `in`·`out` 애너테이션으로 변성 의도를 표시하고 컴파일러가 검사하게 합니다.
- 재귀 깊이·유니온 폭발·깊은 중첩은 컴파일 성능과 오류 메시지를 나쁘게 만듭니다.
- `--extendedDiagnostics`·`--generateTrace`·`--skipLibCheck` 로 측정하고 개선합니다.
- 타입은 데이터 검증·코드 생성·비즈니스 규칙 실행을 대신하지 못합니다.
- 공개 API·짧은 문자열 규칙에는 타입 계산을, 외부 데이터에는 런타임 검증을 선택합니다.
- 브랜드 타입과 스마트 생성자는 타입 수준 계산 없이 의미를 표현하는 좋은 대안입니다.

실습 과제(`exercise.ts`)에서는 `Length`, `Push`, `Concat`, `BuildTuple`, `Add`, `IsNever` 를 구현합니다. 채점은 타입 계산 결과가 정확한지와 잘못된 숫자 대입이 거부되는지를 확인합니다.

## 다음 강의 예고

타입 시스템 심화 모듈을 마쳤습니다. 다음 모듈 [실무 TypeScript](/courses/typescript/05-practical-typescript/01-tsconfig)에서는 타입이 실제 프로젝트에서 작동하는 환경을 다룹니다. 첫 강의는 `tsconfig` 와 strict 옵션으로, `strictNullChecks`·`noUncheckedIndexedAccess`·`moduleResolution`·`erasableSyntaxOnly`·프로젝트 레퍼런스가 코드와 빌드에 어떤 영향을 주는지 배웁니다.

## 더 읽을거리

- [TypeScript Handbook — Conditional Types](https://www.typescriptlang.org/docs/handbook/2/conditional-types.html)
- [TypeScript 4.7 — Variance Annotations](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-4-7.html)
- [TypeScript Wiki — Performance](https://github.com/microsoft/TypeScript/wiki/Performance)
- [TypeScript — tsc CLI Options](https://www.typescriptlang.org/docs/handbook/compiler-options.html)
