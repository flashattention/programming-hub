---
title: "트레이트"
summary: "여러 타입이 공유하는 행동을 계약으로 정의하는 트레이트를 배웁니다. 정의와 구현, 기본 메서드, 연관 타입, 트레이트 바운드와 impl Trait, 고아 규칙과 일관성까지 익혀 제네릭 코드의 경계를 설계합니다."
duration: 60
level: 중급
tags: [rust, traits, default-methods, associated-types, orphan-rule, impl-trait]
requiresKey: false
objectives:
  - "트레이트를 정의하고 여러 타입에 구현해 공통 행동을 계약으로 표현할 수 있다"
  - "기본 메서드를 작성하고 구현체가 필요한 부분만 재정의하게 할 수 있다"
  - "연관 타입과 제네릭 매개변수의 차이를 설명하고 상황에 맞게 선택할 수 있다"
  - "트레이트 바운드·impl Trait·where 절로 정적 디스패치 코드를 작성할 수 있다"
  - "고아 규칙과 일관성을 이해하고 뉴타입으로 외부 타입에 구현을 추가할 수 있다"
---

## 왜 필요한가요?

`Article` 과 `Video` 라는 두 타입이 있고, 둘 다 "요약"과 "미리보기"를 제공해야 한다고 합시다. 타입마다 함수를 따로 만들면 호출하는 쪽에서 분기해야 합니다.

```rust
fn notify_article(article: &Article) { /* ... */ }
fn notify_video(video: &Video) { /* ... */ }
```

새 미디어 타입이 추가될 때마다 함수와 분기가 늘어납니다. 반면 두 타입이 같은 **행동 계약**을 만족한다고 선언하면, `fn notify(item: &impl Summary)` 하나로 모두 받을 수 있습니다.

이 계약이 **트레이트(trait)** 입니다. 트레이트는 "이 타입은 다음 메서드를 제공한다"는 약속이고, `impl Trait for Type` 은 그 약속을 이행하는 선언입니다.

다른 언어의 인터페이스와 비슷하지만 중요한 차이가 있습니다.

- **상속이 없습니다.** 트레이트는 구현을 물려주는 계층이 아니라, 독립적인 행동 묶음입니다. 한 타입이 여러 트레이트를 구현할 수 있습니다.
- **기본 메서드를 가질 수 있습니다.** 공통 로직을 트레이트에 두고, 필요한 부분만 구현체가 재정의합니다.
- **연관 타입(associated type)을 가질 수 있습니다.** "이 트레이트를 구현하는 타입은 출력 타입을 하나 정한다"처럼 타입 수준의 약속을 표현합니다.
- **고아 규칙(orphan rule)이 있습니다.** 외부 타입과 외부 트레이트를 마음대로 조합해 구현할 수 없습니다. 일관성을 지키기 위한 규칙입니다.

이번 강의에서는 트레이트를 정의하고 구현하는 기본부터, 제네릭 코드의 바운드로 쓰는 법, 연관 타입과 고아 규칙까지 차례로 봅니다. 트레이트 객체(`dyn Trait`)는 다음 강의에서 다룹니다.

## 핵심 개념 1: 트레이트 정의와 구현

트레이트는 메서드 시그니처의 묶음입니다.

```rust
trait Summary {
    fn summarize(&self) -> String;
    fn word_count(&self) -> usize;
}

struct Article {
    title: String,
    body: String,
}

struct Video {
    title: String,
    transcript: String,
}

impl Summary for Article {
    fn summarize(&self) -> String {
        format!("{}: {}자", self.title, self.body.chars().count())
    }

    fn word_count(&self) -> usize {
        self.body.split_whitespace().count()
    }
}

impl Summary for Video {
    fn summarize(&self) -> String {
        format!("{} (영상)", self.title)
    }

    fn word_count(&self) -> usize {
        self.transcript.split_whitespace().count()
    }
}
```

`impl Summary for Article` 은 "Article 이 Summary 계약을 이행한다"는 뜻입니다. 계약의 메서드를 하나라도 빠뜨리면 컴파일 오류가 납니다.

```text
error[E0046]: not all trait items implemented, missing: `word_count`
 --> main.rs:12:1
  |
12 | impl Summary for Article {
  | ^^^^^^^^^^^^^^^^^^^^^^^^ missing `word_count` in implementation
```

트레이트 메서드를 호출하려면 트레이트가 **현재 범위에 있어야** 합니다.

```rust
use crate::summary::Summary;

let article = Article { /* ... */ };
println!("{}", article.summarize());
```

같은 크레이트 안에서는 `use` 없이도 경로를 통해 호출할 수 있지만, 다른 모듈·크레이트의 트레이트는 `use` 로 가져와야 합니다. "메서드가 분명히 구현돼 있는데 찾을 수 없다"는 E0599 오류의 흔한 원인입니다.

> [!NOTE]
> 트레이트는 타입에 새로운 메서드를 붙이는 강력한 도구입니다. 하지만 모든 메서드를 트레이트로 빼면 코드가 흩어집니다. 그 타입만의 핵심 동작은 `impl Type` 에, 여러 타입이 공유하는 계약은 트레이트에 두세요.

## 핵심 개념 2: 기본 메서드

트레이트 메서드에 본문을 쓰면 **기본 구현(default implementation)** 이 됩니다. 구현체는 필요한 것만 재정의합니다.

```rust
trait Summary {
    fn summarize(&self) -> String;

    fn preview(&self) -> String {
        let text = self.summarize();
        let limit = 20;
        if text.chars().count() <= limit {
            text
        } else {
            let cut: String = text.chars().take(limit).collect();
            format!("{cut}…")
        }
    }
}
```

`preview` 는 `summarize` 를 호출합니다. 트레이트의 기본 메서드는 같은 트레이트의 다른 메서드를 자유롭게 사용할 수 있습니다. 구현체가 `summarize` 만 제공하면 `preview` 는 자동으로 따라옵니다.

기본 메서드를 재정의할 수도 있습니다.

```rust
impl Summary for Video {
    fn summarize(&self) -> String {
        format!("{} (영상)", self.title)
    }

    fn word_count(&self) -> usize {
        self.transcript.split_whitespace().count()
    }

    fn preview(&self) -> String {
        format!("▶ {}", self.title)
    }
}
```

기본 메서드는 "공통 로직"을 한곳에 모으는 장치입니다. 다만 기본 구현이 모든 타입에 적절한지 검토해야 합니다. 예를 들어 `preview` 가 글자 수로 자르는 규칙은 영상에는 어울리지 않을 수 있습니다. 그럴 때 재정의합니다.

> [!WARNING]
> 기본 메서드가 다른 메서드의 의미에 의존하면, 구현체가 그 메서드를 이상하게 재정의했을 때 기본 메서드도 깨집니다. 트레이트 문서에 "summarize 는 한 줄 요약을 반환해야 한다" 같은 계약을 명시하세요.

## 핵심 개념 3: 트레이트 바운드와 impl Trait

트레이트는 제네릭의 바운드로 가장 많이 쓰입니다.

```rust
fn notify(item: &impl Summary) {
    println!("알림: {}", item.preview());
}

fn notify_all<T: Summary>(items: &[T]) {
    for item in items {
        println!("- {}", item.summarize());
    }
}
```

`&impl Summary` 는 `<T: Summary>(item: &T)` 의 축약입니다. 인자 위치의 `impl Trait` 은 "이 타입은 Summary 를 구현한다"는 뜻이고, 호출자는 구체 타입을 그대로 넘깁니다. **정적 디스패치(static dispatch)** 이므로 런타임 비용이 없습니다.

여러 바운드를 조합할 수 있습니다.

```rust
use std::fmt::Display;

fn show<T>(items: &[T])
where
    T: Summary + Display + Clone,
{
    for item in items {
        let copy = item.clone();
        println!("{copy} / {}", item.summarize());
    }
}
```

`impl Trait` 은 반환 위치에도 쓸 수 있습니다.

```rust
fn make_titles(articles: &[Article]) -> impl Iterator<Item = String> + '_ {
    articles.iter().map(|article| article.title.clone())
}
```

반환 위치의 `impl Trait` 은 "구체 타입은 숨기지만, 이 트레이트를 구현한다"는 뜻입니다. 호출자는 반환 타입의 정체를 몰라도 메서드를 쓸 수 있습니다. `+ '_` 는 반환값이 입력 슬라이스를 빌린다는 라이프타임 표기입니다.

| 형태 | 의미 | 디스패치 |
|---|---|---|
| `fn f<T: Trait>(x: T)` | 제네릭 바운드 | 정적 |
| `fn f(x: impl Trait)` | 인자 위치 impl Trait | 정적 |
| `fn f() -> impl Trait` | 반환 타입 숨김 | 정적 |
| `fn f(x: &dyn Trait)` | 트레이트 객체 | 동적 |

정적 디스패치는 타입마다 코드가 생성되므로 빠르지만, 서로 다른 타입을 한 컬렉션에 담을 수 없습니다. `Vec<impl Summary>` 는 하나의 구체 타입만 담습니다. 여러 타입을 섞어야 하면 `Vec<Box<dyn Summary>>` 를 씁니다(다음 강의).

## 핵심 개념 4: 연관 타입

트레이트가 타입 매개변수를 가질 수 있는 것처럼, **연관 타입(associated type)** 을 선언할 수 있습니다.

```rust
trait Parser {
    type Output;

    fn parse(&self, raw: &str) -> Option<Self::Output>;
}

struct NumberParser;

impl Parser for NumberParser {
    type Output = u32;

    fn parse(&self, raw: &str) -> Option<Self::Output> {
        raw.trim().parse().ok()
    }
}

struct CsvParser;

impl Parser for CsvParser {
    type Output = Vec<String>;

    fn parse(&self, raw: &str) -> Option<Self::Output> {
        if raw.is_empty() {
            None
        } else {
            Some(raw.split(',').map(|s| s.trim().to_string()).collect())
        }
    }
}
```

연관 타입은 "이 구현에서 Output 은 무엇인가"를 한 번만 정합니다. 그래서 한 타입이 같은 트레이트를 서로 다른 Output 으로 두 번 구현할 수 없습니다. 반면 제네릭 매개변수 `trait Parser<T>` 는 `impl Parser<u32> for X` 와 `impl Parser<String> for X` 를 모두 허용합니다.

| 기준 | 연관 타입 `trait Parser { type Output; }` | 제네릭 `trait Parser<T>` |
|---|---|---|
| 구현 수 | 타입당 하나 | 타입 매개변수 조합마다 가능 |
| 바운드 표기 | `P: Parser<Output = u32>` | `P: Parser<u32>` |
| 의미 | "출력은 이 타입의 일부" | "여러 입력 타입을 받는 변환" |
| 호출자 추론 | 보통 쉽게 추론 | 타입 명시가 필요할 수 있음 |

연관 타입은 `Iterator` 의 `Item`, `Deref` 의 `Target` 처럼 "트레이트 구현에 따라 하나로 정해지는 타입"에 적합합니다. 제네릭은 "같은 타입이 여러 매개변수 조합으로 동작해야 할 때" 적합합니다.

연관 상수도 있습니다.

```rust
trait Versioned {
    const VERSION: u32;

    fn version(&self) -> u32 {
        Self::VERSION
    }
}

impl Versioned for NumberParser {
    const VERSION: u32 = 2;
}
```

연관 상수는 타입 수준의 설정값을 표현합니다. `Self::VERSION` 으로 기본 메서드에서 참조할 수 있습니다.

## 핵심 개념 5: 고아 규칙과 일관성

Rust 는 트레이트 구현에 **고아 규칙(orphan rule)** 을 적용합니다.

> 어떤 트레이트를 어떤 타입에 구현하려면, **트레이트나 타입 중 적어도 하나는 현재 크레이트에 정의**되어 있어야 한다.

이 규칙이 없으면 두 크레이트가 같은 외부 타입에 같은 외부 트레이트를 서로 다르게 구현할 수 있고, 컴파일러는 어느 구현을 써야 할지 결정할 수 없습니다.

```rust
// 현재 크레이트에 정의한 트레이트 → 외부 타입에 구현 가능
trait Describe {
    fn describe(&self) -> String;
}

impl Describe for String {
    fn describe(&self) -> String {
        format!("문자열 {}자", self.chars().count())
    }
}

// 현재 크레이트에 정의한 타입 → 외부 트레이트 구현 가능
struct Wrapper(Vec<u8>);

impl std::fmt::Display for Wrapper {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{} bytes", self.0.len())
    }
}

// 둘 다 외부면 불가능
// impl std::fmt::Display for Vec<u8> { ... } // E0117
```

외부 타입에 외부 트레이트를 구현하고 싶으면 **뉴타입**으로 감쌉니다. `struct Wrapper(Vec<u8>)` 는 현재 크레이트의 타입이므로 `Display` 를 구현할 수 있습니다. 뉴타입은 런타임 비용이 없고, 의도하지 않은 메서드 노출도 막습니다.

**일관성(coherence)** 은 같은 타입에 같은 트레이트의 구현이 하나만 존재하도록 보장합니다. 그래서 겹치는 blanket impl 을 만들 수 없습니다.

```rust
trait Loggable {
    fn log(&self);
}

// 모든 Display 타입에 Loggable 을 제공하는 blanket impl
impl<T: std::fmt::Display> Loggable for T {
    fn log(&self) {
        println!("[log] {self}");
    }
}
```

이 구현이 있으면 어떤 타입에도 `Loggable` 이 자동으로 붙습니다. 단, 같은 크레이트에서 `impl Loggable for MyType` 을 또 쓰면 겹쳐서 E0119 가 납니다. Blanket impl 은 강력하지만, 나중에 구체 구현을 추가할 여지를 없앱니다.

수퍼트레이트(supertrait)로 트레이트 사이의 요구를 표현할 수 있습니다.

```rust
trait Named: std::fmt::Display {
    fn name(&self) -> &str;
}
```

`Named` 를 구현하는 타입은 `Display` 도 구현해야 합니다. 트레이트 상속과 비슷해 보이지만, 구현을 물려주는 것이 아니라 **요구사항을 추가**하는 것입니다.

## 핵심 개념 6: 트레이트 설계

좋은 트레이트는 작고 목적이 분명합니다.

- **하나의 책임.** `Repository` 가 저장·조회·캐시·로깅을 모두 요구하면 구현이 부담스럽습니다. `ReadRepository`, `WriteRepository` 로 나눕니다.
- **기본 메서드로 공통 로직 제공.** 구현체가 반복할 코드를 트레이트에 둡니다.
- **연관 타입으로 의미를 고정.** "출력 타입"이 구현마다 하나라면 제네릭보다 연관 타입이 읽기 쉽습니다.
- **수퍼트레이트로 최소 요구.** `Display` 가 필요하면 `trait Named: Display` 로 명시합니다.
- **공개 트레이트는 semver 계약.** 메서드를 추가하면 모든 구현체가 깨질 수 있습니다. 기본 구현을 제공하면 완화됩니다.
- **봉인 트레이트(sealed trait).** 외부 구현을 막고 싶으면 비공개 수퍼트레이트를 둡니다. 라이브러리가 허용한 타입만 구현하게 할 수 있습니다.

```rust
mod private {
    pub trait Sealed {}
}

pub trait Plugin: private::Sealed {
    fn run(&self);
}
```

`Plugin` 은 공개되지만, `private::Sealed` 를 구현할 수 있는 것은 이 크레이트뿐이므로 외부에서는 `Plugin` 을 구현할 수 없습니다. 확장 지점을 통제하면서 공개 API 로 노출하는 패턴입니다.

```mermaid
flowchart TD
    T["trait Summary"] --> A["impl for Article"]
    T --> V["impl for Video"]
    T --> D["기본 메서드 preview"]
    T --> B["바운드: T 는 Summary"]
    A --> C["정적 디스패치<br/>구체 코드 생성"]
    V --> C
    B --> C
    C --> R["런타임 비용 없음"]
```

▶ 오른쪽 IDE의 `examples/01_trait_basics.rs` 를 실행해 보세요. 트레이트 정의, 기본 메서드, 제네릭 바운드 호출을 볼 수 있습니다.

▶ `examples/02_associated_types.rs` 에서는 연관 타입과 연관 상수를 사용하는 파서를 작성합니다.

▶ `examples/03_orphan_and_bounds.rs` 에서는 뉴타입·blanket impl·수퍼트레이트를 확인합니다.

## 실무에서는

- **트레이트는 "무엇을 할 수 있는가"에 이름을 붙입니다.** `Serializable`, `Retryable`, `Clock` 처럼 행동이나 역할로 이름을 짓고, `Utils` 같은 모호한 이름은 피합니다.
- **구현체가 하나뿐이면 트레이트를 서두르지 않습니다.** 테스트에서 대체 구현이 필요하거나, 공개 API 의 확장점이 될 때 도입합니다.
- **`impl Trait` 인자는 간결하지만, 바운드가 복잡하면 제네릭 + where 가 낫습니다.** 호출자가 타입을 명시해야 하는 경우도 있습니다.
- **연관 타입을 기본으로 고려합니다.** "이 트레이트의 출력은 하나"라면 제네릭보다 연관 타입이 호출자 추론을 돕습니다.
- **고아 규칙을 우회하려고 뉴타입을 씁니다.** 외부 타입에 메서드를 붙이고 싶을 때 `struct MyVec(Vec<T>)` 로 감싸고 필요한 트레이트만 구현합니다.
- **공개 트레이트에 새 메서드를 추가할 때는 기본 구현을 함께.** 그러지 않으면 모든 사용자 구현체가 컴파일되지 않습니다.

## 정리

- 트레이트는 여러 타입이 공유하는 행동 계약입니다. `impl Trait for Type` 으로 이행하고, 메서드를 빠뜨리면 E0046 이 납니다.
- 기본 메서드는 공통 로직을 제공하고 구현체가 필요할 때 재정의합니다. 기본 메서드가 다른 메서드의 계약에 의존하면 문서화합니다.
- 트레이트 바운드와 `impl Trait` 은 정적 디스패치입니다. 타입마다 코드가 생성되지만 런타임 비용이 없습니다.
- 연관 타입은 구현당 하나로 정해지는 타입을, 제네릭 매개변수는 여러 조합을 표현합니다.
- 고아 규칙: 트레이트나 타입 중 하나는 현재 크레이트에 있어야 합니다. 외부 타입에는 뉴타입으로 감쌉니다.
- 좋은 트레이트는 작고 목적이 분명하며, 기본 구현·수퍼트레이트·봉인으로 계약을 관리합니다.

## 다음 강의 예고

다음 강의 [트레이트 객체](/courses/rust/04-abstraction/03-trait-objects)에서는 서로 다른 타입을 한 컬렉션에 담는 `dyn Trait` 를 배웁니다. vtable 과 동적 디스패치의 비용, 객체 안전성(object safety) 규칙, 정적 디스패치와의 선택 기준을 실제 플러그인 파이프라인 예제로 확인합니다.

## 더 읽을거리

- [The Rust Programming Language — 10.2 Traits: Defining Shared Behavior](https://doc.rust-lang.org/book/ch10-02-traits.html)
- [Rust Reference — Traits](https://doc.rust-lang.org/reference/items/traits.html)
- [Rust API Guidelines — Traits](https://rust-lang.github.io/api-guidelines/predictability.html)
- [rustc --explain E0117 (orphan rule)](https://doc.rust-lang.org/error_codes/E0117.html)
- [Rust Design Patterns — Newtype](https://rust-unofficial.github.io/patterns/patterns/behavioural/newtype.html)
