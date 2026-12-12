---
title: "제네릭"
summary: "구체 타입마다 같은 코드를 반복하지 않도록 제네릭 함수·구조체·열거형을 작성합니다. 트레이트 바운드와 where 절로 허용할 연산을 제한하고, 단형화(monomorphization)가 런타임 비용 없이 동작하는 원리와 코드 크기 trade-off 를 확인합니다."
duration: 60
level: 중급
tags: [rust, generics, trait-bounds, monomorphization, where-clause]
requiresKey: false
objectives:
  - "제네릭 함수와 제네릭 타입을 정의하고 타입 추론·터보피시를 사용할 수 있다"
  - "impl<T> 블록과 특정 타입 전용 impl 블록을 구분해 작성할 수 있다"
  - "트레이트 바운드와 where 절로 제네릭 타입이 사용할 수 있는 연산을 제한할 수 있다"
  - "단형화가 컴파일 시점에 어떤 코드를 만들고, 언제 코드 크기가 커지는지 설명할 수 있다"
  - "E0277·E0369 같은 제네릭 오류를 읽고 바운드나 타입을 고칠 수 있다"
---

## 왜 필요한가요?

정수 배열의 최댓값을 구하는 함수를 작성했다고 합시다. 다음 주에 부동소수점 배열, 그다음 주에 문자열 배열이 필요해집니다.

```rust
fn max_i32(values: &[i32]) -> Option<i32> { /* ... */ }
fn max_f64(values: &[f64]) -> Option<f64> { /* ... */ }
fn max_str(values: &[&str]) -> Option<&str> { /* ... */ }
```

세 함수의 로직은 완전히 같습니다. 다른 것은 타입뿐입니다. 복사해 붙이면 하나를 고칠 때 세 곳을 고쳐야 하고, 네 번째 타입이 생기면 또 복사해야 합니다. 반대로 `Vec<T>`, `Option<T>`, `HashMap<K, V>` 같은 표준 라이브러리 타입은 어떤 타입이든 담습니다. 이것이 **제네릭(generics)** 입니다.

제네릭은 "타입을 매개변수로 받는 코드"입니다. 함수 하나로 `i32`, `f64`, `String` 을 모두 처리하고, 컴파일러가 각 타입에 맞는 코드를 만들어 줍니다. 런타임에 타입을 검사하거나 박싱하지 않으므로 성능 손실도 없습니다.

하지만 아무 타입이나 받으면 `>` 나 `+` 를 쓸 수 없습니다. 컴파일러는 `T` 가 무엇을 할 수 있는지 모르기 때문입니다. 그래서 **트레이트 바운드(trait bound)** 로 "이 타입은 비교할 수 있어야 한다" 같은 조건을 붙입니다. 제네릭의 절반은 바운드 설계입니다.

## 핵심 개념 1: 제네릭 함수

타입 매개변수는 함수 이름 뒤 `<T>` 에 선언합니다.

```rust
fn largest<T: PartialOrd + Copy>(values: &[T]) -> Option<T> {
    let mut best = *values.first()?;
    for value in &values[1..] {
        if *value > best {
            best = *value;
        }
    }
    Some(best)
}

let a = largest(&[3, 9, 2]);       // T = i32
let b = largest(&[1.5, 2.5]);      // T = f64
let c = largest(&["a", "c", "b"]); // T = &str
```

`<T: PartialOrd + Copy>` 는 "T 는 순서 비교가 가능하고 복사 가능한 타입"이라는 뜻입니다. `>` 연산은 `PartialOrd` 가, `*value` 복사는 `Copy` 가 필요합니다. 이 두 바운드가 없으면 컴파일러는 다음처럼 알려 줍니다.

```text
error[E0369]: binary operation `>` cannot be applied to type `T`
 --> main.rs:3:18
  |
3 |         if *value > best {
  |            ------ ^ ---- T
  |
help: consider restricting type parameter `T` with trait `PartialOrd`
```

타입 추론은 대부분 자동입니다. 인자에서 `T` 를 추론할 수 없을 때는 터보피시(turbofish)로 명시합니다.

```rust
let empty: Vec<u32> = Vec::new();
let parsed = "42".parse::<u32>().unwrap();
let values = Vec::<i32>::new();
```

`parse::<u32>()` 의 `::<u32>` 가 터보피시입니다. 컬렉션을 만들 때 원소 타입을 나중에 정하고 싶으면 `let mut v = Vec::new();` 뒤에 `v.push(1u32);` 처럼 사용처에서 추론되게 합니다.

## 핵심 개념 2: 제네릭 구조체와 impl

구조체와 열거형도 타입 매개변수를 가질 수 있습니다.

```rust
#[derive(Debug)]
struct Pair<A, B> {
    first: A,
    second: B,
}

impl<A, B> Pair<A, B> {
    fn new(first: A, second: B) -> Self {
        Self { first, second }
    }

    fn swap(self) -> Pair<B, A> {
        Pair { first: self.second, second: self.first }
    }
}

let pair = Pair::new(1, "one");
let swapped = pair.swap(); // Pair<&str, i32>
```

`impl<A, B> Pair<A, B>` 의 `<A, B>` 를 빠뜨리면 컴파일 오류가 납니다. impl 블록은 "어떤 타입에 대한 구현인가"를 스스로 선언해야 하기 때문입니다.

제네릭 메서드도 만들 수 있습니다.

```rust
impl<A, B> Pair<A, B> {
    fn map_first<C>(self, f: impl FnOnce(A) -> C) -> Pair<C, B> {
        Pair { first: f(self.first), second: self.second }
    }
}
```

`impl FnOnce(A) -> C` 는 "A 를 받아 C 를 돌려주는 함수 한 번"이라는 바운드입니다. 클로저는 다음 강의에서 자세히 다룹니다.

특정 타입에만 메서드를 추가할 수도 있습니다.

```rust
impl Pair<i32, i32> {
    fn sum(&self) -> i32 {
        self.first + self.second
    }
}
```

이 `sum` 은 `Pair<i32, i32>` 에만 있습니다. `Pair<String, String>` 에는 없습니다. 제네릭 코드와 특화 코드를 자연스럽게 섞는 방법입니다.

### const 제네릭

배열 길이처럼 컴파일 시점 상수를 타입 매개변수로 받을 수 있습니다.

```rust
struct Buffer<const N: usize> {
    data: [u8; N],
}

impl<const N: usize> Buffer<N> {
    fn new() -> Self {
        Self { data: [0; N] }
    }

    fn len(&self) -> usize {
        N
    }
}

let small: Buffer<16> = Buffer::new();
let large = Buffer::<1024>::new();
```

`const N: usize` 는 값 매개변수이고, `Buffer<16>` 과 `Buffer<1024>` 는 서로 다른 타입입니다. 길이를 런타임까지 들고 다니지 않아도 되므로, 고정 크기 버퍼에 유용합니다.

## 핵심 개념 3: 트레이트 바운드와 where 절

바운드는 "이 제네릭 타입이 할 수 있는 일"을 선언합니다. 필요한 만큼만 붙이는 것이 원칙입니다.

```rust
use std::fmt::Display;

fn print_all<T: Display>(items: &[T]) {
    for item in items {
        println!("{item}");
    }
}

fn largest_by<T, F>(items: &[T], key: F) -> Option<&T>
where
    F: Fn(&T) -> u64,
{
    items.iter().max_by_key(|item| key(item))
}
```

바운드가 길어지면 `where` 절로 빼서 시그니처를 읽기 쉽게 합니다.

```rust
fn summarize<T>(items: &[T]) -> String
where
    T: Display + Clone,
{
    items.iter().map(|item| item.to_string()).collect::<Vec<_>>().join(", ")
}
```

여러 바운드를 조합할 때는 `+` 를 씁니다. `T: Clone + Default + PartialEq` 처럼 필요한 연산을 나열합니다. `?Sized` 는 "크기가 정해지지 않은 타입도 허용"이라는 특별한 바운드로, `&T` 나 `Box<T>` 를 받을 때 씁니다.

| 바운드 | 허용하는 연산 | 예 |
|---|---|---|
| `Copy` | 값 복사 | `*value` |
| `Clone` | `.clone()` | 소유 사본 만들기 |
| `PartialOrd` | `<`, `>`, `<=`, `>=` | 최댓값 |
| `Ord` | 전체 순서, 정렬 | `sort` |
| `Display` | `{}` 출력 | 사용자 메시지 |
| `Debug` | `{:?}` 출력 | 로그 |
| `Default` | `T::default()` | 빈 값 |
| `Into<U>` | `.into()` | 타입 변환 |
| `Fn`/`FnMut`/`FnOnce` | 호출 | 콜백 |

바운드를 너무 넓게 잡으면 호출자가 불편해지고, 너무 좁게 잡으면 구현이 불가능합니다. "이 함수가 실제로 쓰는 연산"만 나열하세요. 예를 들어 정렬만 하면 `Ord` 가 필요하지만, 최댓값만 찾으면 `PartialOrd` 로 충분합니다.

## 핵심 개념 4: 단형화 — 제네릭은 런타임 비용이 없다

Rust 의 제네릭은 **단형화(monomorphization)** 로 구현됩니다. 컴파일러가 제네릭 함수를 사용하는 각 타입마다 별도의 구체 함수를 만들어 냅니다.

```rust
fn identity<T>(value: T) -> T { value }

let a = identity(1u32);
let b = identity("hello");
```

컴파일러는 개념적으로 `identity_u32` 와 `identity_str` 두 함수를 만듭니다. 그래서 런타임에는 타입 정보가 필요 없고, 함수 호출은 일반 함수 호출과 같습니다. 이것이 "제로 코스트 추상화(zero-cost abstraction)"의 한 예입니다.

```mermaid
flowchart TD
    A["fn identity<T>(value: T) -> T"] --> B["사용처: identity(1u32)"]
    A --> C["사용처: identity(hello)"]
    B --> D["컴파일러가 생성<br/>identity_u32"]
    C --> E["컴파일러가 생성<br/>identity_str"]
    D --> F["실행 파일에는<br/>구체 함수만 남음"]
    E --> F
```

대가도 있습니다. 같은 제네릭 함수를 많은 타입으로 호출하면 그만큼 코드가 복제되어 바이너리 크기가 커집니다. `Vec<T>` 를 20개 타입으로 인스턴스화하면 관련 코드가 20벌 생깁니다. 컴파일 시간도 늘어납니다. 반면 `&dyn Trait` 를 쓰면 코드는 한 벌이지만 vtable 을 통한 간접 호출 비용이 생깁니다. 이 trade-off 는 트레이트 객체 강의에서 자세히 비교합니다.

> [!NOTE]
> 제네릭 함수 안에서 `std::any::type_name::<T>()` 를 호출하면 실제 인스턴스화된 타입 이름을 볼 수 있습니다. 디버깅에 유용하지만, 타입 이름 형식은 컴파일러 버전에 따라 달라질 수 있으므로 로직에 의존하지 마세요.

## 핵심 개념 5: 제네릭 설계의 기준

제네릭은 강력하지만 남용하면 코드가 읽기 어려워집니다. 다음 기준을 사용하세요.

- **중복이 실제로 있을 때 도입합니다.** 두세 번 반복된다고 바로 제네릭을 만들면, 바운드 지옥에 빠지기 쉽습니다. 세 번째 복사가 보일 때 추출하세요.
- **매개변수는 슬라이스·참조로 받습니다.** `fn sum<T>(values: &[T])` 가 `fn sum<T>(values: Vec<T>)` 보다 유연합니다. 호출자가 소유권을 넘길 필요가 없습니다.
- **바운드는 최소로, 그러나 충분히.** `T: Clone` 이 없는데 `.clone()` 을 쓰면 E0599 가 납니다. 컴파일러의 제안을 따라 필요한 바운드를 추가하세요.
- **공개 API 에서는 바운드를 문서화합니다.** 사용자가 어떤 타입을 넘길 수 있는지 시그니처만 보고 알 수 있어야 합니다.
- **너무 많은 타입 매개변수는 냄새입니다.** `Foo<A, B, C, D>` 는 대개 책임이 너무 많다는 신호입니다. 관련 타입을 묶는 구조체나 트레이트로 나누세요.
- **`impl Trait` 은 단순한 경우에.** 인자 위치의 `impl Display` 는 `<T: Display>` 의 축약이고, 반환 위치의 `impl Iterator` 는 구체 타입을 숨깁니다. 둘 다 다음 강의의 트레이트와 함께 이해하면 좋습니다.

제네릭 오류를 읽는 순서도 정리합니다.

1. **E0277 (trait bound not satisfied)**: `T` 에 필요한 트레이트가 없다. help 에 제안된 바운드를 추가한다.
2. **E0369 (binary operation cannot be applied)**: `+`, `>`, `==` 등 연산자에 해당 트레이트가 없다. `Add`, `PartialOrd`, `PartialEq` 바운드를 추가한다.
3. **E0599 (method not found)**: 메서드가 요구하는 바운드가 빠졌거나, 해당 타입에 그 메서드가 없다.
4. **E0282/E0283 (type annotations needed)**: 추론할 정보가 부족하다. 터보피시나 변수 타입을 명시한다.

## 핵심 개념 6: 제네릭과 소유권

제네릭 함수 안에서 값을 다룰 때 소유권 규칙은 그대로 적용됩니다.

```rust
fn first<T>(items: Vec<T>) -> Option<T> {
    items.into_iter().next()
}
```

이 함수는 `Vec<T>` 를 소비합니다. 호출자는 벡터를 잃습니다. 반대로 참조를 반환하려면 라이프타임이 필요합니다.

```rust
fn first_ref<T>(items: &[T]) -> Option<&T> {
    items.first()
}
```

여기서 반환된 `&T` 는 입력 `items` 를 빌립니다. 라이프타임 생략 규칙 덕분에 표기를 생략할 수 있습니다. 제네릭이라고 해서 소유권 규칙이 달라지지 않습니다. 오히려 타입 매개변수가 늘어나면 "누가 이 값을 소유하는가"를 더 명시적으로 설계해야 합니다.

`Copy` 바운드는 값을 복사해 소유권 문제를 피하는 가장 간단한 방법입니다. 하지만 큰 구조체에 `Copy` 를 붙이면 복사 비용이 커집니다. 참조를 받아 빌리는 편이 나을 수 있습니다.

▶ 오른쪽 IDE의 `examples/01_generic_functions.rs` 를 실행해 보세요. 하나의 `largest` 가 정수·실수·문자열에서 동작하는 것을 볼 수 있습니다.

▶ `examples/02_generic_types.rs` 에서는 `Pair`, `Stack`, const 제네릭 `Buffer` 를 확인합니다.

▶ `examples/03_bounds.rs` 에서는 where 절과 여러 바운드, `impl Trait` 인자를 연습합니다.

## 실무에서는

- **표준 라이브러리 타입을 먼저 의심합니다.** `Vec`, `Option`, `HashMap`, `Result` 로 해결되는 일에 새 제네릭 타입을 만들 필요는 없습니다.
- **바운드는 호출 지점이 아니라 정의 지점에.** 제네릭 함수가 `T: Display` 를 요구하면 시그니처에 적습니다. 호출자마다 `map_err` 로 우회하게 만들지 마세요.
- **`where` 절로 가독성을 지킵니다.** 바운드가 세 개를 넘으면 줄을 나누세요. rustfmt 가 자동으로 정리해 줍니다.
- **단형화 비용을 측정합니다.** 바이너리 크기가 문제라면 `cargo bloat` 로 어떤 인스턴스화가 큰지 확인하고, 핫패스가 아닌 곳은 `dyn` 으로 바꿉니다.
- **제네릭 코드는 컴파일 오류가 길어집니다.** 오류의 첫 줄과 "help" 를 먼저 읽고, 타입 매개변수를 구체 타입으로 바꿔 재현해 보세요. 문제가 사라지면 바운드 문제입니다.
- **공개 API 의 제네릭은 semver 부담이 됩니다.** 바운드를 추가하는 것은 보통 호환이지만, 제거하거나 타입 매개변수를 늘리면 깨질 수 있습니다.

## 정리

- 제네릭은 타입을 매개변수로 받아 중복을 없앱니다. 함수는 `<T>`, 구조체는 `struct Pair<A, B>`, impl 은 `impl<T> ...` 로 선언합니다.
- 타입 추론이 안 되면 터보피시(`::<u32>`)나 변수 타입을 명시합니다. 특정 타입 전용 impl 블록도 만들 수 있습니다.
- 트레이트 바운드는 허용할 연산을 선언합니다. `PartialOrd`, `Copy`, `Display`, `Clone` 등 실제 쓰는 연산만 붙이고, 길면 `where` 절로 뺍니다.
- 단형화는 사용 타입마다 구체 코드를 만들어 런타임 비용을 없애지만, 코드 크기와 컴파일 시간을 늘립니다.
- 제네릭에서도 소유권 규칙은 그대로입니다. 참조를 반환하면 라이프타임이 따라오고, `Copy` 바운드는 복사 비용을 결정합니다.
- E0277·E0369·E0599 오류는 대부분 빠진 바운드를 알려 줍니다. help 를 따라 최소 바운드를 추가하세요.

## 다음 강의 예고

다음 강의 [트레이트](/courses/rust/04-abstraction/02-traits)에서는 제네릭 바운드에 쓰는 그 트레이트를 직접 정의합니다. 메서드 시그니처와 기본 구현, 연관 타입, 고아 규칙, `impl Trait` 을 배우고, 여러 타입이 공유하는 행동을 계약으로 표현하는 법을 익힙니다.

## 더 읽을거리

- [The Rust Programming Language — 10.1 Generic Data Types](https://doc.rust-lang.org/book/ch10-01-syntax.html)
- [The Rust Programming Language — 10.2 Traits: Defining Shared Behavior](https://doc.rust-lang.org/book/ch10-02-traits.html)
- [Rust Reference — Generic parameters](https://doc.rust-lang.org/reference/items/generics.html)
- [Rust Performance Book — Monomorphization](https://nnethercote.github.io/perf-book/build-configuration.html)
- [rustc --explain E0277](https://doc.rust-lang.org/error_codes/E0277.html)
