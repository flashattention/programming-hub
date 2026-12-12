---
title: "매크로 — macro_rules! 부터 절차적 매크로까지"
summary: "macro_rules! 의 매처·트랜스크라이버·반복·위생을 이해하고, 반복 코드를 줄이는 선언적 매크로를 직접 작성합니다. derive·attribute·함수형 절차적 매크로의 구조와 syn/quote 의 역할, 매크로를 쓰지 말아야 할 기준까지 다룹니다."
duration: 60
level: 고급
tags: [rust, macros, macro-rules, proc-macro, hygiene, syn]
requiresKey: false
objectives:
  - "macro_rules! 의 매처와 트랜스크라이버를 작성하고 조각 지정자(expr·ident·tt)를 구분할 수 있다"
  - "반복 $(...)* 문법으로 여러 항목을 처리하는 매크로를 만들 수 있다"
  - "매크로 위생과 $crate·macro_export 의 역할을 설명할 수 있다"
  - "derive·attribute·함수형 절차적 매크로의 차이와 크레이트 구조를 설명할 수 있다"
  - "매크로가 함수·제네릭보다 나쁜 선택인 상황을 판단할 수 있다"
---

## 왜 필요한가요?

Rust 코드를 읽다 보면 `println!`, `vec!`, `format!`, `assert_eq!`, `json!`, `tokio::select!` 같은 매크로를 계속 만납니다. 이들은 함수가 아닙니다. 인자 개수가 정해져 있지 않고, 타입이 아니라 **토큰**을 받아 코드를 만들어 냅니다. `println!` 은 컴파일 타임에 형식 문자열을 검사하고, `vec!` 은 `Vec::new()` 와 `push` 호출로 펼쳐집니다.

직접 매크로를 만들어야 할 때도 있습니다. 같은 구조의 `impl` 이 열 번 반복되거나, 테스트 케이스 목록을 선언적으로 쓰고 싶거나, 도메인 특화 문법(`query!`, `html!`)을 만들고 싶을 때입니다. 함수로는 인자 개수를 가변으로 받을 수 없고, 제네릭으로는 서로 다른 타입의 필드를 한 번에 선언할 수 없습니다.

하지만 매크로는 공짜가 아닙니다. 오류 메시지가 매크로 내부를 가리켜 이해하기 어려워지고, IDE 의 자동 완성이 약해지며, 남용하면 코드가 읽히지 않습니다. "매크로로 만들 수 있다"와 "매크로로 만들어야 한다"는 다릅니다.

이번 강의에서는 `macro_rules!` 의 문법과 위생을 먼저 익히고, 절차적 매크로가 어떤 구조로 동작하는지 읽는 수준까지 갑니다. 직접 절차적 매크로를 배포하는 방법보다, **라이브러리의 매크로를 이해하고 필요할 때 안전하게 쓰는 능력**에 초점을 맞춥니다.

## 핵심 개념 1: 매크로가 필요한 순간

매크로는 컴파일 타임에 토큰을 다른 토큰으로 바꿉니다. 함수 호출은 런타임에 값을 전달하지만, 매크로는 **코드 자체를 인자로 받습니다**.

| 도구 | 받는 것 | 실행 시점 | 적합한 경우 |
|---|---|---|---|
| 함수 | 값 | 런타임 | 일반 로직, 재사용 |
| 제네릭 함수 | 값(타입 매개변수) | 런타임(단형화) | 타입에 무관한 알고리즘 |
| `macro_rules!` | 토큰 | 컴파일 타임 | 가변 인자, 반복 코드 생성, DSL |
| 절차적 매크로 | 토큰 스트림 | 컴파일 타임 | derive, 속성, 복잡한 코드 생성 |

다음 상황은 매크로가 자연스럽습니다.

- **인자 개수가 가변**: `println!`, `vec!`, `sum_all!`
- **구조가 같은 코드의 반복**: 여러 타입에 같은 `impl` 생성
- **호출 지점 정보가 필요**: `assert_eq!` 는 파일·줄·왼쪽/오른쪽 값을 메시지에 넣습니다. 함수는 호출자의 줄 번호를 알 수 없습니다.
- **문법 자체를 설계**: `sqlx::query!` 는 SQL 문자열을 컴파일 타임에 검사합니다.

반대로 다음은 매크로가 과합니다.

- 한두 번 쓰는 코드
- 제네릭·트레이트로 해결 가능한 추상화
- 디버깅과 IDE 지원이 중요한 복잡한 로직
- 오류 메시지가 사용자에게 그대로 보이는 API

> [!TIP]
> "함수로 쓸 수 있으면 함수로, 제네릭으로 쓸 수 있으면 제네릭으로"가 기본입니다. 매크로는 마지막 수단입니다. 매크로를 쓰기 전에 트레이트 객체·클로저·`impl Trait` 로 같은 목표를 달성할 수 있는지 확인합니다.

## 핵심 개념 2: macro_rules! 의 구조

선언적 매크로는 `macro_rules!` 로 정의합니다. 각 줄은 **매처(matcher)** 와 **트랜스크라이버(transcriber)** 로 이루어집니다.

```rust
macro_rules! square {
    ($x:expr) => {
        ($x) * ($x)
    };
}
```

- `$x:expr` — `expr` 조각으로 하나를 받아 `$x` 라는 이름을 붙입니다.
- `=>` 뒤의 블록 — 매칭된 토큰으로 바꿀 코드입니다.
- 여러 arm 을 위에서 아래로 시도하고, 처음 맞는 것을 사용합니다.

조각 지정자는 받을 수 있는 토큰 종류를 정합니다.

| 지정자 | 받는 것 | 예 |
|---|---|---|
| `expr` | 표현식 | `1 + 2`, `foo()` |
| `ident` | 식별자 | `name`, `OrderStatus` |
| `ty` | 타입 | `Vec<String>` |
| `pat` | 패턴 | `Some(x)` |
| `path` | 경로 | `std::io::Result` |
| `tt` | 토큰 트리 하나 | `{ ... }`, `foo` |
| `literal` | 리터럴 | `42`, `"hi"` |
| `block` | 블록 | `{ let x = 1; }` |
| `item` | 항목 | `fn f() {}` |
| `stmt` | 문장 | `let x = 1;` |
| `meta` | 속성 내용 | `derive(Debug)` |
| `vis` | 가시성 | `pub(crate)` |
| `lifetime` | 라이프타임 | `'a` |

`tt` 는 "아무 토큰 하나"입니다. 문법을 잘 모르는 부분을 통째로 넘길 때 유용합니다. `expr` 은 파서가 표현식으로 해석하므로, 뒤에 올 수 있는 토큰에 제약이 있습니다. 예를 들어 `$x:expr` 뒤에 `+` 를 바로 둘 수 없고, `=>`·`,`·`;` 같은 구분자가 와야 합니다. 이 **follow-set 제한** 때문에 매크로를 설계할 때 arm 순서와 구분자를 신중히 정합니다.

매크로는 식·문장·항목 위치 어디에나 쓸 수 있습니다. 식 위치에서는 블록으로 감싸 여러 문장을 실행하고 값을 돌려줄 수 있습니다.

```rust
macro_rules! max_of {
    ($a:expr, $b:expr) => {{
        let a = $a;
        let b = $b;
        if a > b { a } else { b }
    }};
}
```

이중 중괄호 `{{ ... }}` 는 매크로의 블록과 반환 블록을 구분합니다. 매크로가 여러 문장을 펼치면서 식으로 평가되어야 할 때 자주 씁니다. 인자를 지역 변수에 먼저 담으면 부작용이 있는 식을 두 번 평가하지 않습니다.

## 핵심 개념 3: 반복과 코드 생성

`$( ... )*`, `$( ... )+`, `$( ... ),*` 는 반복입니다. `*` 는 0회 이상, `+` 는 1회 이상, 구분자를 붙이면 그 구분자로 나눕니다.

```rust
macro_rules! sum_all {
    () => { 0 };
    ($($value:expr),+ $(,)?) => {{
        let mut total = 0;
        $( total += $value; )+
        total
    }};
}
```

`$(,)?` 는 "쉼표가 있을 수도 있고 없을 수도 있다"는 뜻으로, 마지막 쉼표를 허용합니다. 호출하는 쪽에서 `sum_all!(1, 2, 3,)` 처럼 쓸 수 있어 편리합니다.

반복은 코드 생성에도 쓰입니다.

```rust
macro_rules! define_status {
    ($name:ident { $($variant:ident => $label:literal),+ $(,)? }) => {
        #[derive(Debug, Clone, Copy, PartialEq, Eq)]
        enum $name {
            $($variant),+
        }

        impl $name {
            fn label(self) -> &'static str {
                match self {
                    $(Self::$variant => $label),+
                }
            }

            fn all() -> Vec<Self> {
                vec![$(Self::$variant),+]
            }
        }
    };
}

define_status!(OrderStatus {
    Pending => "결제 대기",
    Paid => "결제 완료",
    Shipped => "배송 중",
});
```

하나의 선언에서 enum, `label`, `all` 이 함께 만들어집니다. 변형을 추가하면 세 곳을 동시에 고칠 필요가 없습니다. 대신 펼쳐진 코드가 커지고, 매크로 정의를 읽지 않으면 `label` 이 어디서 왔는지 알기 어렵습니다.

```mermaid
flowchart LR
    A["소스 토큰<br/>define_status!(...)"] --> B["매처와 대조"]
    B --> C["변수에 토큰 캡처"]
    C --> D["트랜스크라이버<br/>반복 펼침"]
    D --> E["새 토큰"]
    E --> F["파서·타입 검사"]
    F --> G["기계어"]
```

매크로는 **파싱 전에** 토큰 수준에서 동작합니다. 그래서 타입 정보를 알 수 없고, 타입 검사는 펼친 뒤에 이루어집니다. 매크로 오류가 "expected expression" 처럼 나오는 이유입니다.

## 핵심 개념 4: 위생과 스코프

매크로 위생(hygiene)은 매크로 내부에서 정의한 이름이 호출자의 이름과 충돌하지 않게 하는 성질입니다.

```rust
macro_rules! with_temp {
    ($body:expr) => {{
        let value = 100;
        $body
    }};
}

let value = 7;
assert_eq!(with_temp!(value), 7);
assert_eq!(value, 7);
```

매크로 안의 `value` 와 호출자의 `value` 는 서로 다른 문법적 문맥을 가집니다. 그래서 매크로가 `value` 를 100으로 바꿔도 호출자의 식은 원래 `value` 를 봅니다. `macro_rules!` 의 위생은 지역 변수·레이블에는 강하지만, **항목 이름(함수·타입·모듈)에는 약합니다**. 매크로가 `fn helper()` 를 생성하면 호출자 스코프에 그대로 보입니다.

`$crate` 는 매크로가 정의된 크레이트를 가리킵니다.

```rust
#[macro_export]
macro_rules! make_vec {
    ($($value:expr),* $(,)?) => {
        $crate::__private_vec![$($value),*]
    };
}

#[doc(hidden)]
#[macro_export]
macro_rules! __private_vec {
    ($($value:expr),* $(,)?) => {
        vec![$($value),*]
    };
}
```

다른 크레이트에서 `make_vec!` 을 쓰면 `vec!` 이 그 크레이트의 스코프에 없을 수 있습니다. `$crate::` 를 붙이면 정의 크레이트 기준으로 경로를 찾습니다. 보조 매크로는 `#[doc(hidden)]` 으로 문서에서 숨기고, 공개 API 로 취급하지 않습니다.

`#[macro_export]` 는 매크로를 크레이트 루트로 내보냅니다. 모듈 안에 정의해도 루트 경로(`my_crate::make_vec!`)로 접근합니다. `pub use` 로 모듈 경로를 만들 수도 있지만, 매크로 내보내기는 별도 규칙을 따릅니다.

스코프는 **텍스트 순서**를 따릅니다. `macro_rules!` 는 정의된 뒤부터 사용할 수 있습니다. 함수 안에 정의한 매크로는 그 함수 안에서만 보입니다. 이 점이 모듈 항목과 다릅니다.

> [!WARNING]
> 매크로가 `return`·`?`·`break` 를 포함하면 호출자의 제어 흐름을 바꿉니다. 라이브러리 매크로에서 `return` 을 숨기면 사용자가 예상하지 못한 곳에서 함수가 끝납니다. 제어 흐름을 바꾸는 매크로는 이름과 문서에 분명히 적습니다.

## 핵심 개념 5: 절차적 매크로의 구조

절차적 매크로(proc macro)는 토큰 스트림을 받아 토큰 스트림을 돌려주는 Rust 함수입니다. 세 종류가 있습니다.

| 종류 | 붙는 곳 | 역할 |
|---|---|---|
| derive | `#[derive(MyTrait)]` | 타입 정의를 읽고 트레이트 구현을 추가 |
| attribute | `#[my_attr]` | 항목을 읽고 **대체**하거나 추가 코드 생성 |
| function-like | `my_macro!(...)` | 함수 호출처럼 토큰을 받아 코드 생성 |

절차적 매크로는 **별도 크레이트**여야 하며 `Cargo.toml` 에 `proc-macro = true` 를 둡니다.

```toml
[lib]
proc-macro = true

[dependencies]
syn = { version = "2", features = ["full"] }
quote = "1"
proc-macro2 = "1"
```

`syn` 은 토큰 스트림을 구조화된 AST 로 파싱하고, `quote` 는 Rust 코드를 토큰으로 만듭니다. derive 매크로의 골격은 다음과 같습니다.

```rust
use proc_macro::TokenStream;
use quote::quote;
use syn::{DeriveInput, parse_macro_input};

#[proc_macro_derive(Describe)]
pub fn describe(input: TokenStream) -> TokenStream {
    let input = parse_macro_input!(input as DeriveInput);
    let name = input.ident;

    let expanded = quote! {
        impl Describe for #name {
            fn describe(&self) -> String {
                stringify!(#name).to_string()
            }
        }
    };

    expanded.into()
}
```

derive 매크로는 원본 항목을 **대체하지 않고 추가 코드를 붙입니다**. 그래서 구조체 정의는 그대로 남고 `impl` 만 생깁니다. 반면 attribute 매크로는 항목을 받아 새 항목으로 바꿀 수 있습니다. 함수형 매크로는 `macro_rules!` 처럼 호출되지만, 임의의 Rust 코드로 토큰을 분석할 수 있어 더 강력합니다.

절차적 매크로는 `macro_rules!` 보다 위생이 약합니다. 생성한 식별자가 호출자 스코프와 충돌할 수 있으므로, 내부 이름에 접두사를 붙이거나 `Span::mixed_site()` 를 사용합니다. 또한 `syn` 파싱 실패는 `compile_error!` 로 바꿔 사용자에게 친절한 메시지를 줍니다.

```rust
let name = input.ident;
let message = format!("{name} 은(는) 구조체여야 합니다");
return syn::Error::new_spanned(input, message).to_compile_error().into();
```

`syn::Error::new_spanned` 는 오류 위치를 원본 토큰에 맞춰 IDE 에서 해당 줄을 가리키게 합니다. 매크로 품질은 대부분 **오류 메시지 품질**에서 갈립니다.

## 핵심 개념 6: 매크로 디버깅과 읽기

매크로가 펼쳐진 코드를 보려면 `cargo expand` 를 씁니다. 야간 도구가 필요할 수 있지만, 매크로 오류를 이해하는 가장 빠른 방법입니다. `rustc -Zunpretty=expanded` 는 야간 컴파일러 기능입니다.

```bash
cargo expand
cargo expand path::to::module
```

`trace_macros!` 는 매크로 호출을 추적하지만 불안정 기능입니다. 안정 환경에서는 `cargo expand` 나 최소 재현 코드가 실용적입니다.

매크로 오류를 읽는 요령은 다음과 같습니다.

- 오류 위치가 매크로 정의를 가리키면, **호출 지점의 토큰**이 매처와 맞지 않는 경우가 많습니다. arm 을 추가하거나 구분자를 확인합니다.
- "no rules expected token" 은 매처가 해당 토큰을 받지 못했다는 뜻입니다. `tt` 로 넓히거나 arm 을 추가합니다.
- "expected expression, found ..." 는 트랜스크라이버가 만든 코드의 문법이 깨진 경우입니다. `cargo expand` 로 펼친 결과를 봅니다.
- 타입 오류가 매크로 내부에서 나면, 펼친 코드에서 실제 타입을 확인합니다.

매크로를 읽을 때는 **입력 문법과 출력 코드**를 분리해 봅니다. `json!` 은 입력이 JSON 비슷한 토큰이고 출력이 `serde_json::Value` 를 만드는 코드입니다. `tokio::select!` 는 여러 future 를 동시에 폴링하는 상태 기계를 생성합니다. 내부 구현을 모두 이해할 필요는 없지만, 어떤 코드가 생성되는지 알면 성능과 취소 안전성을 판단할 수 있습니다.

```mermaid
flowchart TD
    A["매크로 호출"] --> B{"어떤 종류인가?"}
    B -->|"macro_rules!"| C["토큰 매칭<br/>반복 펼침"]
    B -->|"derive"| D["syn 으로 타입 파싱<br/>impl 추가"]
    B -->|"attribute"| E["항목 대체<br/>코드 주입"]
    B -->|"function-like"| F["임의 토큰 분석<br/>코드 생성"]
    C --> G["cargo expand 로 확인"]
    D --> G
    E --> G
    F --> G
```

## 핵심 개념 7: 매크로를 쓰지 말아야 할 때

매크로는 강력하지만 유지보수 비용이 큽니다. 다음 신호가 보이면 다른 도구를 먼저 검토합니다.

- **한두 번만 반복된다.** 함수로 충분합니다.
- **타입으로 표현할 수 있다.** 뉴타입·제네릭·트레이트가 더 안전하고 오류 메시지가 좋습니다.
- **IDE 지원이 중요하다.** 매크로가 만든 항목은 자동 완성·정의 이동이 약합니다. `rust-analyzer` 가 잘 지원하지 못하는 패턴을 피합니다.
- **컴파일 시간이 민감하다.** 매크로 펼침과 절차적 매크로 파싱은 컴파일 시간을 늘립니다. 큰 derive 매크로는 증분 빌드에도 영향을 줍니다.
- **오류 메시지가 사용자에게 노출된다.** 매크로 내부 오류는 사용자에게 의미 없는 토큰을 보여 줍니다. `syn::Error` 로 위치를 잡고 설명을 붙입니다.

반대로 매크로가 적합한 경우는 **문법이 곧 API**일 때입니다. `assert_eq!`, `json!`, `select!`, `query!` 는 함수로는 같은 사용성을 제공할 수 없습니다. 이런 매크로는 문서와 예제가 풍부하고, 입력 문법이 안정적이며, 오류 메시지에 공을 들입니다.

▶ 오른쪽 IDE의 `examples/01_macro_rules_basics.rs` 를 실행해 보세요. 식·반복·HashMap 리터럴·토큰 전달 매크로를 확인합니다.

▶ `examples/02_repetition_codegen.rs` 에서는 반복으로 enum 과 impl 을 생성하고, 매크로가 만든 타입을 사용합니다.

▶ `examples/03_hygiene_scope.rs` 에서는 위생, `$crate`, 텍스트 스코프를 확인합니다.

## 실무에서는

- **매크로는 작게, 이름은 분명하게.** `make_map!` 처럼 동작이 이름에 드러나게 짓습니다. `do_it!` 같은 이름은 검색과 이해를 방해합니다.
- **오류 메시지에 호출 지점 정보를 넣습니다.** `assert_eq!` 처럼 파일·줄·값을 담으면 디버깅 시간이 줄어듭니다. `file!()`, `line!()`, `column!()` 을 활용합니다.
- **매크로 입력을 문서화합니다.** 어떤 토큰을 받고 어떤 코드를 생성하는지 예제로 보여 줍니다. `cargo test --doc` 로 문서 예제를 검증합니다.
- **절차적 매크로는 별도 크레이트로 분리합니다.** 컴파일 시간과 의존성 격리를 위해 `mycrate-macros` 같은 이름을 씁니다. 메인 크레이트는 매크로를 재수출합니다.
- **`trybuild` 로 컴파일 오류를 테스트합니다.** 매크로가 잘못된 입력에 어떤 메시지를 내는지 스냅샷으로 고정합니다. 이 샌드박스에는 없지만, 매크로 라이브러리에서는 사실상 표준입니다.
- **`macro_rules!` 로 충분한지 먼저 봅니다.** 절차적 매크로는 강력하지만 의존성과 빌드 비용이 큽니다. 토큰 매칭으로 해결되면 선언적 매크로가 낫습니다.
- **매크로가 만든 코드의 크기를 의식합니다.** 큰 반복은 바이너리와 컴파일 시간을 늘립니다. 제네릭 함수로 대체할 수 있는 부분은 함수로 뺍니다.

## 정리

- 매크로는 컴파일 타임에 토큰을 코드로 바꿉니다. 가변 인자·반복 코드·DSL·호출 지점 정보가 필요할 때 적합합니다.
- `macro_rules!` 는 매처와 트랜스크라이버로 이루어지고, `expr`·`ident`·`tt` 같은 조각 지정자로 입력을 받습니다.
- `$(...)*` 반복으로 여러 항목을 처리하고, enum·impl 같은 항목을 생성할 수 있습니다.
- 위생은 지역 이름 충돌을 막지만 항목 이름에는 약합니다. `$crate` 로 정의 크레이트 경로를 고정합니다.
- 절차적 매크로는 derive·attribute·함수형으로 나뉘고, 별도 `proc-macro` 크레이트에서 `syn`·`quote` 로 구현합니다.
- 매크로 오류는 `cargo expand` 로 펼친 코드를 보며 읽고, `syn::Error` 로 호출 지점에 맞춘 메시지를 만듭니다.
- 함수·제네릭·트레이트로 해결할 수 있으면 매크로를 쓰지 않습니다. 매크로는 마지막 수단입니다.

## 다음 강의 예고

다음 강의 [워크스페이스와 릴리스](/courses/rust/07-ecosystem/08-workspaces-release) 에서는 여러 크레이트를 하나의 저장소에서 관리하는 워크스페이스, feature 플래그, 릴리스 프로파일, 크로스 컴파일, CI, crates.io 게시까지 배포의 전체 흐름을 다룹니다. 이번 강의에서 만든 매크로 크레이트도 워크스페이스의 한 구성원으로 배치하는 법을 배웁니다.

## 더 읽을거리

- [The Rust Programming Language — 19. Macros](https://doc.rust-lang.org/book/ch19-06-macros.html)
- [The Rust Reference — Macros by example](https://doc.rust-lang.org/reference/macros-by-example.html)
- [The Rust Reference — Procedural macros](https://doc.rust-lang.org/reference/procedural-macros.html)
- [syn — Documentation](https://docs.rs/syn/latest/syn/)
- [quote — Documentation](https://docs.rs/quote/latest/quote/)
- [The Little Book of Rust Macros](https://veykril.github.io/tlborm/)
