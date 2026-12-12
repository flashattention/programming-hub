---
title: "라이프타임 심화: 트레이트 객체·HRTB·variance·Cow"
summary: "구조체와 제네릭의 라이프타임 바운드, `Box<dyn Trait + 'a>`와 트레이트 객체의 수명, `for<'a>` 고차 트레이트 바운드(HRTB), variance와 `PhantomData`, `Cow`·`AsRef`로 빌림/소유를 유연하게 설계하는 법, GAT와 API 설계 원칙을 다룹니다."
duration: 65
level: 고급
tags: [rust, lifetimes, hrtb, variance, phantomdata, cow, trait-objects, gat]
requiresKey: false
objectives:
  - 구조체·제네릭·트레이트 객체에 라이프타임 바운드를 적용할 수 있다
  - for<'a> 고차 트레이트 바운드가 필요한 상황을 설명할 수 있다
  - variance와 PhantomData가 타입 안전성에 미치는 영향을 설명할 수 있다
  - Cow·AsRef로 불필요한 복사 없이 빌림/소유를 표현할 수 있다
  - 라이프타임이 복잡해질 때 API를 단순화하는 기준을 적용할 수 있다
---

## 왜 필요한가요?

기초 라이프타임은 "이 참조가 어디서 왔는가"를 표시했습니다. 실제 라이브러리에서는 더 복잡한 질문이 생깁니다.

- 트레이트 객체 `Box<dyn Trait>`가 참조를 담으면 그 참조는 얼마나 살아야 하는가?
- 클로저가 **어떤 수명의 참조든** 받아들이게 하려면 어떻게 타입을 써야 하는가?
- `&'a T`를 `&'b T`로 바꿔도 안전한가? 어떤 경우에 컴파일러가 막는가?
- 함수가 입력을 빌릴 수도, 새로 만들 수도 있을 때 반환 타입은 무엇인가?

이 강의는 라이프타임을 **API 설계 도구**로 다룹니다. 트레이트 객체·HRTB·variance·`Cow`를 이해하면 라이브러리 경계에서 유연성과 안전성을 함께 얻을 수 있습니다. 반대로 이 개념을 피하려고 `'static`·`clone`을 남용하면 성능과 사용성이 나빠집니다.

## 핵심 개념 1: 구조체와 제네릭의 라이프타임 바운드

```rust
struct Wrapper<'a, T: 'a> {
    value: &'a T,
}

impl<'a, T: 'a> Wrapper<'a, T> {
    fn new(value: &'a T) -> Self {
        Self { value }
    }

    fn get(&self) -> &'a T {
        self.value
    }
}
```

- `T: 'a`는 "T가 `'a`보다 오래 산다"는 뜻입니다.
- 참조 `&'a T`가 유효하려면 T 자체도 그동안 살아 있어야 합니다.
- `get`은 `&self`가 아니라 `&'a T`를 반환합니다. 원본 참조의 수명을 보존합니다.
- 제네릭 구조체에 참조를 담으면 라이프타임 매개변수와 바운드가 함께 필요합니다.

```rust
struct Pair<'a, T> {
    items: &'a [T],
}

impl<'a, T> Pair<'a, T> {
    fn first(&self) -> Option<&'a T> {
        self.items.first()
    }
}
```

## 핵심 개념 2: 트레이트 객체와 라이프타임

`dyn Trait`는 크기가 정해지지 않은 타입이므로 포인터 뒤에 둡니다. 참조를 담는 트레이트 객체에는 수명이 붙습니다.

```rust
trait Describe {
    fn describe(&self) -> String;
}

struct Borrowed<'a> {
    text: &'a str,
}

impl Describe for Borrowed<'_> {
    fn describe(&self) -> String {
        format!("빌린 텍스트: {}", self.text)
    }
}

fn make<'a>(text: &'a str) -> Box<dyn Describe + 'a> {
    Box::new(Borrowed { text })
}

let text = String::from("hello");
let d = make(&text);
println!("{}", d.describe());
```

- `Box<dyn Describe + 'a>`는 "`'a` 동안 유효한 트레이트 객체"입니다.
- `'a`를 생략하면 기본적으로 `'static`이 되어, 빌린 데이터를 담을 수 없습니다.
- `impl Describe for Borrowed<'_>`의 `'_`는 "익명 라이프타임"입니다.
- 트레이트 객체가 참조를 담으면 그 수명을 타입에 표시해야 합니다.

```rust
fn items<'a>(texts: &'a [String]) -> Vec<Box<dyn Describe + 'a>> {
    texts.iter().map(|t| Box::new(Borrowed { text: t }) as _).collect()
}
```

> [!WARNING]
> `Box<dyn Trait>`의 기본 라이프타임은 `'static`입니다. 빌린 데이터를 담으려면 `+ 'a`를 명시합니다. 이 사실을 모르면 "왜 빌린 값을 넣을 수 없지?"에서 막힙니다.

## 핵심 개념 3: HRTB — 어떤 수명이든 받는 함수

고차 트레이트 바운드(HRTB, higher-ranked trait bound)는 "모든 라이프타임에 대해"를 표현합니다.

```rust
fn apply_to_str<F>(f: F) -> usize
where
    F: for<'a> Fn(&'a str) -> usize,
{
    f("hello")
}
```

- `for<'a> Fn(&'a str) -> usize`는 "어떤 `'a`의 `&str`에도 적용 가능한 함수"입니다.
- 클로저가 특정 수명에 묶이지 않고, 호출 시점의 참조를 받습니다.
- `Fn(&str) -> usize`로 줄여도 대부분 동작하지만, 명시하면 의도가 분명해집니다.
- 콜백·파서·방문자 API에서 자주 등장합니다.

```rust
fn count_matches<F>(texts: &[&str], predicate: F) -> usize
where
    F: for<'a> Fn(&'a str) -> bool,
{
    texts.iter().filter(|t| predicate(t)).count()
}
```

## 핵심 개념 4: variance

variance는 "라이프타임이 긴 타입을 짧은 타입 자리에 쓸 수 있는가"를 결정합니다.

- **공변(covariant)**: `&'long T`를 `&'short T`로 사용할 수 있습니다. 참조는 공변입니다.
- **반변(contravariant)**: 함수 인자는 반대 방향입니다. `fn(&'short T)`를 `fn(&'long T)` 자리에 쓸 수 있습니다.
- **불변(invariant)**: `&mut T`, `Cell<T>`, `PhantomData<fn(T)>` 등은 방향을 바꿀 수 없습니다.

```rust
fn use_short<'s>(_: &'s str) {}

let long = String::from("long");
use_short(&long);   // &'long str → &'short str (공변)
```

variance는 컴파일러가 자동으로 추론합니다. 라이브러리에서 `PhantomData`로 variance를 의도적으로 고정할 수 있습니다.

```rust
use std::marker::PhantomData;

struct Invariant<'a, T> {
    value: &'a T,
    _marker: PhantomData<fn(T) -> T>,
}
```

- `PhantomData<&'a T>`는 공변에 가깝습니다.
- `PhantomData<fn(T)>`는 반변, `PhantomData<fn(T) -> T>`는 불변입니다.
- unsafe 코드·FFI·self-referential 구조에서 variance를 정확히 맞춰야 합니다.

대부분의 애플리케이션 코드에서는 variance를 직접 다루지 않습니다. 라이브러리 API·unsafe 코드에서 중요합니다.

## 핵심 개념 5: PhantomData

`PhantomData<T>`는 "이 타입을 사용하는 것처럼" 표시하지만 런타임 크기는 0입니다.

```rust
use std::marker::PhantomData;

struct Id<T> {
    value: u64,
    _marker: PhantomData<T>,
}

struct User;
struct Order;

fn user_id(id: Id<User>) -> u64 {
    id.value
}
```

- 타입 안전한 ID를 만들 수 있습니다.
- `Id<User>`와 `Id<Order>`는 다른 타입이라 혼용을 막습니다.
- `PhantomData`는 소유권·variance·drop check를 표현합니다.
- 런타임 비용은 없습니다.

## 핵심 개념 6: Cow와 AsRef

`Cow<'a, B>`는 빌림과 소유를 하나의 타입으로 표현합니다.

```rust
use std::borrow::Cow;

fn normalize(input: &str) -> Cow<'_, str> {
    if input.contains(' ') {
        Cow::Owned(input.replace(' ', "_"))
    } else {
        Cow::Borrowed(input)
    }
}

let a = normalize("hello");
let b = normalize("hello world");
println!("{a} {b}");
```

- 변환이 필요 없으면 빌리고, 필요하면 소유 값을 만듭니다.
- 호출자는 `Cow`를 `&str`처럼 쓸 수 있습니다.
- `into_owned()`로 소유 값을 얻습니다.
- 라이프타임이 API에 드러나지만 불필요한 복사를 줄입니다.

`AsRef<T>`는 "T로 빌릴 수 있는" 타입을 받습니다.

```rust
fn read_config(path: impl AsRef<std::path::Path>) -> std::io::Result<String> {
    std::fs::read_to_string(path)
}
```

- `&str`·`String`·`Path`·`PathBuf`를 모두 받을 수 있습니다.
- 제네릭 `AsRef`는 유연하지만 타입 추론이 복잡해질 수 있습니다.
- 공개 API에서 널리 쓰는 관용구입니다.

## 핵심 개념 7: GAT와 고급 추상화

GAT(generic associated type)는 트레이트의 연관 타입에 제네릭을 붙입니다.

```rust
trait LendingIterator {
    type Item<'a> where Self: 'a;

    fn next<'a>(&'a mut self) -> Option<Self::Item<'a>>;
}
```

- `Item<'a>`는 각 호출의 수명에 따라 달라지는 연관 타입입니다.
- lending iterator처럼 참조를 반환하는 추상화에 필요합니다.
- 복잡도가 높아 라이브러리 내부에서 제한적으로 사용합니다.
- 대부분의 애플리케이션은 `Iterator`·`Vec`·슬라이스로 충분합니다.

## 핵심 개념 8: API 설계 원칙

- 입력은 가능한 한 빌립니다(`&str`, `&[T]`, `impl AsRef`).
- 출력이 입력을 빌리면 라이프타임으로 관계를 표시합니다.
- 출력이 새 값이면 소유 타입(`String`, `Vec`)을 반환합니다.
- 장기 보관·스레드 공유가 필요하면 `Arc`·소유 값·ID를 씁니다.
- `'static`은 정적 데이터에만 사용하고, 오류 회피용으로 쓰지 않습니다.
- 라이프타임 매개변수가 3개를 넘으면 설계를 단순화합니다.
- 공개 API에는 문서·예제·컴파일 테스트를 붙입니다.

```rust
// 빌림 입력, 소유 출력
fn parse(text: &str) -> Result<Vec<String>, String> {
    Ok(text.split(',').map(|s| s.trim().to_owned()).collect())
}

// 빌림 입력, 빌림 출력
fn first_field<'a>(text: &'a str) -> Option<&'a str> {
    text.split(',').next()
}
```

## 핵심 개념 9: 트레이트의 라이프타임

트레이트 자체에 라이프타임 매개변수를 둘 수 있습니다.

```rust
trait Repository<'a> {
    fn find(&self, id: &str) -> Option<&'a str>;
}

struct MemoryRepo<'a> {
    rows: Vec<&'a str>,
}

impl<'a> Repository<'a> for MemoryRepo<'a> {
    fn find(&self, id: &str) -> Option<&'a str> {
        self.rows.iter().copied().find(|row| row.starts_with(id))
    }
}
```

- `Repository<'a>`는 "`'a` 동안 유효한 참조를 반환하는 저장소"입니다.
- 구현체는 데이터의 수명을 타입에 표시합니다.
- 트레이트 객체로 만들면 `Box<dyn Repository<'a> + 'a>`처럼 수명을 함께 표시합니다.
- 라이프타임이 트레이트 매개변수로 올라가면 API가 복잡해지므로, 정말 필요한지 확인합니다.

## 핵심 개념 10: `'_`와 익명 라이프타임

```rust
struct View<'a> {
    text: &'a str,
}

impl View<'_> {
    fn len(&self) -> usize {
        self.text.len()
    }
}

fn first(text: &str) -> &str {
    text.split(',').next().unwrap_or("")
}
```

- `impl View<'_>`는 "어떤 라이프타임의 View든"을 뜻합니다.
- 함수 반환의 `&str`은 생략 규칙으로 입력 수명을 받습니다.
- `'_`는 타입을 짧게 쓰는 문법이지, 수명을 무시하는 것이 아닙니다.
- 구조체 정의에는 `'_`를 쓸 수 없습니다. 매개변수 이름이 필요합니다.

## 핵심 개념 11: 자기 참조와 Pin

자기 자신을 가리키는 참조를 담는 구조체는 이동하면 참조가 깨집니다.

```rust
struct SelfRef {
    data: String,
    // ptr: &'? str,  // 자신의 data를 가리키는 참조는 안전하게 표현하기 어렵다
}
```

- 자기 참조 구조체는 `Pin`·`unsafe`·라이브러리(async 런타임)의 도움 없이 직접 만들기 어렵습니다.
- 대부분은 소유 값·인덱스·`Arc`로 우회합니다.
- `Pin`은 "이 값은 이동하지 않는다"는 계약을 표현합니다.
- async 상태 머신이 대표적인 자기 참조 구조입니다.

## 핵심 개념 12: drop check과 PhantomData

`PhantomData<T>`는 "이 타입이 T를 소유/사용한다"는 정보를 컴파일러에 줍니다.

- `PhantomData<T>`: T를 소유하는 것처럼 표시.
- `PhantomData<&'a T>`: `'a` 동안 T를 빌리는 것처럼 표시.
- `PhantomData<fn(T)>`: T를 사용하지만 소유하지 않는 표시(반변).
- drop check은 값이 drop될 때 참조가 유효한지 검사합니다.
- unsafe 코드에서 `PhantomData`를 빠뜨리면 수명 검사가 느슨해져 UB가 가능합니다.

```rust
use std::marker::PhantomData;

struct Token<'a> {
    id: u32,
    _borrow: PhantomData<&'a ()>,
}
```

## 핵심 개념 13: API 사례

```mermaid
flowchart TB
    A["입력"] --> B{"결과가 입력 조각인가?"}
    B -->|"예"| C["&'a 반환 + 라이프타임"]
    B -->|"아니오"| D["String·Vec 반환"]
    C --> E{"장기 보관?"}
    E -->|"예"| F["소유 값·Arc·ID"]
    E -->|"아니오"| G["빌림 유지"]
```

- **CSV 파서**: 입력 라인을 빌린 `&str` 필드를 반환. 라이프타임 필요.
- **설정 로더**: 파일을 읽어 소유 `String`을 반환. 라이프타임 없음.
- **요청 컨텍스트**: 요청 수명 동안 헤더를 빌림. `<'req>`.
- **캐시**: 소유 값·`Arc`로 수명 문제 회피.
- **에러**: 메시지를 소유해 라이프타임 제거.

## 핵심 개념 14: 컴파일 테스트

공개 API의 라이프타임 계약은 컴파일 테스트로 고정할 수 있습니다.

- `trybuild`로 "컴파일되면 안 되는 코드"를 테스트합니다.
- 문서 예제(`doc test`)로 올바른 사용법을 검증합니다.
- 실패 메시지·오류 코드를 스냅샷으로 저장합니다.
- 라이브러리 변경이 사용자 코드를 깨는지 조기에 발견합니다.

```rust
// 개념: doc test
/// ```
/// let text = String::from("a,b");
/// assert_eq!(first_field(&text), Some("a"));
/// ```
pub fn first_field<'a>(text: &'a str) -> Option<&'a str> {
    text.split(',').next()
}
```

## 실무에서는

**트레이트 객체 수명을 명시합니다.** `Box<dyn Trait + 'a>`로 빌린 데이터를 담습니다. 기본 `'static`을 기억합니다.

**HRTB는 콜백 API에.** 어떤 수명의 참조든 받아야 하는 파서·방문자·필터에 `for<'a>`를 씁니다.

**variance는 라이브러리·unsafe에서.** 일반 코드는 컴파일러 추론을 따르고, `PhantomData`로 의도를 고정할 때만 다룹니다.

**Cow로 복사를 줄입니다.** 변환이 드물거나 입력을 그대로 쓸 때 유용합니다.

**라이프타임이 복잡하면 소유권을 바꿉니다.** `String`·`Arc`·인덱스로 단순화하는 것이 유지보수에 낫습니다.

**흔한 실수**를 정리합니다.

- `Box<dyn Trait>`에 빌린 값을 넣으려다 실패합니다(`+ 'a` 누락).
- 모든 콜백에 불필요하게 `'static`을 요구합니다.
- `PhantomData`의 variance를 잘못 선택합니다.
- `Cow`를 항상 `into_owned()`해 이득을 없앱니다.
- 라이프타임 매개변수를 남발해 API를 복잡하게 만듭니다.
- GAT를 필요한 곳이 아닌데 도입합니다.

## 정리

- 구조체·제네릭·트레이트 객체에는 라이프타임 바운드가 필요할 수 있습니다.
- `Box<dyn Trait + 'a>`는 빌린 데이터를 담는 트레이트 객체의 수명을 표현합니다.
- HRTB(`for<'a>`)는 어떤 수명의 참조든 받는 콜백 타입을 표현합니다.
- variance와 `PhantomData`는 타입 안전성·unsafe 경계에서 중요합니다.
- `Cow`·`AsRef`로 빌림/소유를 유연하게 설계하고, 복잡하면 소유 타입으로 단순화합니다.

## 다음 강의 예고

다음 모듈 [타입 만들기](/courses/rust/03-types/01-structs-methods)에서는 구조체·메서드·연관 함수로 도메인 타입을 설계하는 법을 다룹니다.

## 더 읽을거리

- [Rustonomicon — Variance](https://doc.rust-lang.org/nomicon/subtyping.html)
- [Rust Reference — Higher-ranked trait bounds](https://doc.rust-lang.org/reference/trait-bounds.html#higher-ranked-trait-bounds)
- [Rust — std::borrow::Cow](https://doc.rust-lang.org/std/borrow/enum.Cow.html)
- [Rust — PhantomData](https://doc.rust-lang.org/std/marker/struct.PhantomData.html)
- [Rust — GATs](https://doc.rust-lang.org/reference/items/associated-items.html#associated-types)
