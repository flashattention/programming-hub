---
title: "에러 처리"
summary: "? 연산자가 From 으로 에러를 변환하는 원리를 이해하고, 도메인 에러 enum 과 thiserror 로 라이브러리 경계를 설계합니다. 애플리케이션 경계에서는 anyhow 의 context 로 맥락을 쌓고, panic 과 Result 를 가르는 정책을 세웁니다."
duration: 60
level: 중급
tags: [rust, error-handling, thiserror, anyhow, question-mark, panic]
requiresKey: false
objectives:
  - "? 연산자가 From::from 으로 에러 타입을 변환하는 과정을 설명하고 직접 구현할 수 있다"
  - "도메인 에러 enum 에 Display·Error 를 구현하고 호출자에게 구조화된 정보를 제공할 수 있다"
  - "thiserror 로 라이브러리 에러를, anyhow 로 애플리케이션 맥락을 다루는 경계를 구분할 수 있다"
  - "context·with_context 로 실패 지점의 맥락을 보존하는 코드를 작성할 수 있다"
  - "복구 가능한 실패와 프로그래머의 실수(panic)를 구분해 정책을 정할 수 있다"
---

## 왜 필요한가요?

에러 처리는 "에러가 났을 때 어떻게 할까"보다 **"에러를 누가, 어떤 정보로, 어디까지 전달할까"** 의 문제입니다. 초보 코드는 보통 이렇게 시작합니다.

```rust
fn load_config() -> Result<Config, String> {
    let text = std::fs::read_to_string("config.toml")
        .map_err(|e| format!("읽기 실패: {e}"))?;
    // ...
}
```

문자열 에러는 간단하지만 곧 한계가 옵니다. 호출자가 "설정이 없다"와 "포트가 잘못됐다"를 구분하려면 문자열을 `contains` 로 검사해야 하고, 메시지 문구를 바꾸면 로직이 깨집니다. 라이브러리 사용자는 내부 구현의 문구에 의존하게 됩니다.

또 하나의 흔한 문제는 `?` 를 쓰다가 만나는 컴파일 오류입니다.

```text
error[E0277]: the `?` operator can only be used in a function that returns `Result` or `Option`
  --> src/main.rs:4:20
   |
 4 |     let port: u16 = raw.parse()?;
   |                    ^^^^^^^^^^^^^ cannot use the `?` operator in a function that returns `ConfigError`
   |
   = help: the trait `From<ParseIntError>` is not implemented for `ConfigError`
```

`?` 는 단순히 "에러면 반환"이 아니라, **에러를 `From` 으로 변환해서 반환**합니다. 이 원리를 이해하면 에러 타입을 설계하는 일이 훨씬 쉬워집니다.

이번 강의는 세 층으로 진행합니다. (1) 표준 라이브러리만으로 도메인 에러를 만드는 법, (2) `thiserror` 로 반복을 줄이는 법, (3) `anyhow` 로 애플리케이션 맥락을 쌓는 법입니다. 마지막으로 `panic` 을 어디까지 허용할지 정합니다.

## 핵심 개념 1: ? 연산자와 From 변환

`?` 는 다음 코드의 축약입니다.

```rust
let port = match raw.parse::<u16>() {
    Ok(value) => value,
    Err(error) => return Err(ConfigError::from(error)),
};
```

핵심은 `ConfigError::from(error)` 입니다. `?` 는 함수의 반환 에러 타입이 `From<원래 에러>` 를 구현하고 있을 때만 동작합니다. 그래서 `ParseIntError` 를 `ConfigError` 로 바꾸는 `From` 구현이 필요합니다.

```rust
#[derive(Debug)]
enum ConfigError {
    Missing(String),
    InvalidPort(String),
    Number(std::num::ParseIntError),
}

impl From<std::num::ParseIntError> for ConfigError {
    fn from(error: std::num::ParseIntError) -> Self {
        ConfigError::Number(error)
    }
}
```

`From` 을 구현하면 `?` 한 글자로 변환이 끝납니다. `map_err` 를 매 호출마다 붙이는 것보다 읽기 쉽고, 변환 규칙이 한곳에 모입니다.

여러 에러 타입이 하나의 도메인 에러로 모이는 구조를 그림으로 보면 다음과 같습니다.

```mermaid
flowchart LR
    A["io::Error"] -->|"From"| D["ConfigError::Io"]
    B["ParseIntError"] -->|"From"| E["ConfigError::Number"]
    C["toml::de::Error"] -->|"From"| F["ConfigError::Toml"]
    D --> G["? 로 전파"]
    E --> G
    F --> G
    G --> H["호출자: 변형으로 분기"]
```

`?` 를 쓸 수 있는 조건은 두 가지입니다.

1. 함수가 `Result<T, E>` 를 반환한다.
2. `E: From<발생한 에러 타입>` 이다. (또는 에러 타입이 같다)

`Option` 을 반환하는 함수에서는 `Option` 에 `?` 를 쓸 수 있습니다. `Result` 와 `Option` 을 섞으려면 `ok_or` 로 변환해야 합니다.

`main` 도 `Result` 를 반환할 수 있습니다.

```rust
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let config = load_config()?;
    println!("{config:?}");
    Ok(())
}
```

`Box<dyn Error>` 는 "모든 에러를 담을 수 있는 상자"입니다. 작은 프로그램에서는 편리하지만, 호출자가 변형으로 분기할 수 없습니다. 라이브러리 공개 API 에서는 구체적인 에러 타입을 반환하세요.

## 핵심 개념 2: 도메인 에러 타입 만들기

좋은 에러 타입은 **호출자가 분기할 수 있는 정보**와 **사용자에게 보여 줄 메시지**를 함께 제공합니다.

```rust
use std::fmt;

#[derive(Debug)]
enum OrderError {
    EmptyCart,
    UnknownSku(String),
    OutOfStock { sku: String, requested: u32, available: u32 },
}

impl fmt::Display for OrderError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            OrderError::EmptyCart => write!(f, "장바구니가 비어 있습니다"),
            OrderError::UnknownSku(sku) => write!(f, "알 수 없는 상품입니다: {sku}"),
            OrderError::OutOfStock { sku, requested, available } => write!(
                f,
                "재고가 부족합니다: {sku} (요청 {requested}, 재고 {available})"
            ),
        }
    }
}

impl std::error::Error for OrderError {}
```

`Display` 는 사람이 읽는 메시지, `Debug` 는 개발자용 표현입니다. `Error` 트레이트는 `Display + Debug` 를 요구하고, `source()` 로 원인 체인을 제공할 수 있습니다.

```rust
#[derive(Debug)]
struct ConfigError {
    key: String,
    source: std::num::ParseIntError,
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{} 설정이 올바르지 않습니다", self.key)
    }
}

impl std::error::Error for ConfigError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        Some(&self.source)
    }
}
```

`source()` 를 구현하면 `anyhow` 나 로그 라이브러리가 원인 체인을 따라가며 출력할 수 있습니다. "무엇이 실패했는가"(바깥)와 "왜 실패했는가"(안쪽)를 분리하는 구조입니다.

에러 enum 을 만들 때의 원칙은 다음과 같습니다.

| 원칙 | 나쁜 예 | 좋은 예 |
|---|---|---|
| 호출자가 분기 가능 | `String` 하나 | 변형별 enum |
| 맥락 포함 | `NotFound` | `NotFound { sku }` |
| 원인 보존 | `"파싱 실패"` | `source: ParseIntError` |
| 내부 구현 은닉 | `sqlx::Error` 그대로 노출 | `StorageError::Unavailable` |
| 사용자 메시지 분리 | `Debug` 출력을 사용자에게 | `Display` 구현 |

특히 라이브러리 경계에서 내부 라이브러리의 에러를 그대로 노출하면, 버전을 올릴 때 공개 API 가 깨집니다. 도메인 에러로 감싸고, 필요하면 `source()` 로 원인만 보존하세요.

## 핵심 개념 3: thiserror 로 반복 줄이기

`Display`, `Error`, `From` 구현은 반복적입니다. `thiserror` 는 이 반복을 derive 매크로로 줄여 줍니다.

```rust
use thiserror::Error;

#[derive(Debug, Error)]
enum OrderError {
    #[error("장바구니가 비어 있습니다")]
    EmptyCart,

    #[error("알 수 없는 상품입니다: {0}")]
    UnknownSku(String),

    #[error("재고가 부족합니다: {sku} (요청 {requested}, 재고 {available})")]
    OutOfStock { sku: String, requested: u32, available: u32 },

    #[error("저장소 오류")]
    Storage(#[from] StorageError),
}

#[derive(Debug, Error)]
#[error("저장소를 사용할 수 없습니다")]
struct StorageError;
```

- `#[error("...")]` 는 `Display` 구현을 만듭니다. `{0}` 은 튜플 필드, `{sku}` 는 이름 있는 필드를 가리킵니다.
- `#[from]` 은 `From<StorageError> for OrderError` 를 만들어 `?` 로 자동 변환되게 합니다.
- `#[source]` 는 `source()` 체인에 연결합니다. `#[from]` 은 보통 `source` 도 함께 지정합니다.
- `#[error(transparent)]` 는 안쪽 에러의 `Display` 를 그대로 씁니다. 얇은 래퍼에 유용합니다.

`thiserror` 는 **라이브러리**에 적합합니다. 구체적인 에러 타입을 공개하고, 호출자가 변형으로 분기할 수 있게 합니다. 반면 애플리케이션의 최상위에서는 에러 종류가 수십 개로 늘어나기 때문에, 모든 변형을 나열하는 enum 이 부담이 됩니다. 이때 `anyhow` 를 씁니다.

> [!NOTE]
> `thiserror` 와 `anyhow` 는 함께 쓸 수 있습니다. 라이브러리 계층은 `thiserror` 로 구체 타입을 만들고, `main` 이나 핸들러 계층에서 `anyhow::Result` 로 받아 맥락을 붙이는 구성이 흔합니다.

## 핵심 개념 4: anyhow 로 애플리케이션 맥락 쌓기

`anyhow::Result<T>` 는 `Result<T, anyhow::Error>` 의 별칭입니다. `anyhow::Error` 는 모든 에러를 담고, `context()` 로 맥락을 덧붙입니다.

```rust
use anyhow::{Context, Result, bail};

fn load_order(path: &str) -> Result<Order> {
    let text = std::fs::read_to_string(path)
        .with_context(|| format!("주문 파일을 읽을 수 없습니다: {path}"))?;

    let order: Order = serde_json::from_str(&text)
        .context("주문 JSON 형식이 올바르지 않습니다")?;

    if order.items.is_empty() {
        bail!("주문에 항목이 없습니다: {}", order.id);
    }
    Ok(order)
}
```

- `.context("...")` 는 정적인 메시지를, `.with_context(|| ...)` 는 값을 포함한 메시지를 붙입니다.
- `bail!` 은 `return Err(anyhow!("..."))` 의 축약입니다.
- `anyhow!` 매크로로 즉석 에러를 만들 수 있습니다.

`anyhow::Error` 를 출력할 때 `{:#}` 를 쓰면 원인 체인을 한 줄로, `{:?}` 를 쓰면 여러 줄로 보여 줍니다.

```rust
match load_order("orders.json") {
    Ok(order) => println!("{order:?}"),
    Err(error) => {
        eprintln!("실패: {error:#}");
        for cause in error.chain().skip(1) {
            eprintln!("  원인: {cause}");
        }
    }
}
```

`anyhow` 의 장점은 **맥락이 쌓인다**는 것입니다. "파일을 읽을 수 없습니다 → No such file"처럼 바깥에서 한 일과 안쪽 원인이 함께 남습니다. 단점은 호출자가 변형으로 분기하기 어렵다는 점입니다. `downcast_ref::<OrderError>()` 로 구체 타입을 꺼낼 수는 있지만, 그런 분기가 많아지면 `thiserror` 로 돌아가는 편이 낫습니다.

| 기준 | thiserror | anyhow |
|---|---|---|
| 주 사용처 | 라이브러리, 도메인 계층 | 애플리케이션, main, 핸들러 |
| 에러 타입 | 구체 enum/struct | 타입 지워진 `anyhow::Error` |
| 호출자 분기 | 변형으로 쉽게 | downcast 필요 |
| 맥락 추가 | 직접 필드 추가 | `context` 로 쉽게 |
| 공개 API | 적합 | 부적합(타입이 숨음) |

## 핵심 개념 5: panic 정책

Rust 의 실패는 두 종류입니다.

- **복구 가능한 실패**: 파일 없음, 입력 형식 오류, 네트워크 시간 초과 → `Result`
- **복구 불가능한 버그**: 인덱스 범위 밖, 불변식 위반, 도달 불가능한 상태 → `panic!`

`panic!` 은 스택을 되감고(unwind) 프로그램을 종료합니다. 라이브러리에서 `panic!` 을 쓰면 사용자가 프로세스 전체를 잃을 수 있으므로, 라이브러리는 되도록 `Result` 를 반환해야 합니다. `main` 이나 테스트, 프로토타입에서는 `panic!` 이 허용됩니다.

```rust
fn average(values: &[u32]) -> f64 {
    assert!(!values.is_empty(), "average: values 가 비어 있으면 안 됩니다");
    values.iter().map(|v| *v as f64).sum::<f64>() / values.len() as f64
}
```

`assert!` 는 프로그래머의 계약을 문서화합니다. 호출자가 빈 슬라이스를 넘기는 것은 "정상적인 실패"가 아니라 버그이므로 panic 이 맞습니다. 반대로 사용자 입력을 파싱하는 함수에서 `assert!` 를 쓰면 서비스가 죽습니다.

`unwrap`/`expect` 도 panic 입니다. `expect` 는 왜 이 상태가 불가능한지 적어 두는 용도로 씁니다.

```rust
let config = std::fs::read_to_string("config.toml")
    .expect("기본 설정 파일은 배포물에 반드시 포함됩니다");
```

이 코드는 "파일이 없으면 배포가 잘못된 것"이라는 전제를 담습니다. 전제가 깨지면 panic 메시지가 원인을 알려 줍니다. 하지만 사용자가 설정 파일을 지울 수 있는 프로그램이라면 이 전제는 틀렸고, `Result` 로 바꿔야 합니다.

`debug_assert!` 는 디버그 빌드에서만 검사합니다. 비용이 큰 불변식 검사를 릴리스에서 제거할 때 씁니다. `panic = "abort"` 프로파일에서는 panic 이 즉시 프로세스를 종료하며 unwinding 이 없습니다. 임베디드나 바이너리 크기가 중요한 곳에서 쓰입니다.

panic 을 경계에서 잡을 수도 있습니다.

```rust
use std::panic::{catch_unwind, AssertUnwindSafe};

let result = catch_unwind(AssertUnwindSafe(|| {
    // 서드파티 코드가 panic 할 수 있는 경계
    risky_plugin_call()
}));

match result {
    Ok(value) => println!("결과: {value}"),
    Err(_) => eprintln!("플러그인이 panic 했지만 서버는 계속 실행합니다"),
}
```

`catch_unwind` 는 만능이 아닙니다. panic 으로 중단된 코드가 남긴 상태는 일관적이지 않을 수 있고, `panic = "abort"` 에서는 잡을 수 없습니다. 플러그인·요청 처리 경계처럼 "한 단위의 실패를 격리"하는 곳에 제한적으로 씁니다.

> [!WARNING]
> `Drop` 구현에서 panic 하면 unwind 중 다시 panic 이 일어나 프로세스가 즉시 종료(abort)됩니다. 정리 코드에서는 panic 을 피하고, 실패는 로그로 남기세요.

## 핵심 개념 6: 경계마다 에러를 번역하기

에러 처리는 계층마다 역할이 다릅니다.

```mermaid
flowchart TD
    A["저장소 계층<br/>rusqlite::Error"] -->|"도메인 에러로 번역"| B["OrderError::Storage"]
    B -->|"서비스 계층"| C["주문 유스케이스"]
    C -->|"맥락 추가"| D["anyhow::Error"]
    D --> E["HTTP 핸들러<br/>상태 코드 + 로그"]
    E --> F["사용자 메시지"]
```

- **저장소 계층**은 DB 에러를 도메인 에러로 번역합니다. 호출자가 SQL 세부를 알 필요는 없습니다.
- **서비스 계층**은 도메인 규칙 위반을 도메인 에러로 표현합니다.
- **핸들러 계층**은 에러를 HTTP 상태 코드와 사용자 메시지로 매핑합니다. 내부 메시지를 그대로 노출하면 보안 정보가 새어 나갈 수 있습니다.

```rust
fn status_for(error: &OrderError) -> u16 {
    match error {
        OrderError::EmptyCart => 400,
        OrderError::UnknownSku(_) => 404,
        OrderError::OutOfStock { .. } => 409,
        OrderError::Storage(_) => 500,
    }
}
```

이렇게 하면 "재고 부족은 409, 알 수 없는 상품은 404"라는 정책이 한곳에 모입니다. 문자열 에러로는 이런 매핑이 불가능합니다.

에러를 설계할 때 마지막으로 물을 질문은 "호출자가 이 에러를 보고 무엇을 할 수 있는가?"입니다. 재시도할 수 있는가? 사용자에게 어떤 메시지를 보여 줄 것인가? 로그에 어떤 맥락이 필요한가? 이 질문에 답이 없으면 에러 변형을 더 나누거나, 반대로 단순화해야 합니다.

▶ 오른쪽 IDE의 `examples/01_question_mark.rs` 를 실행해 보세요. `From` 구현과 `?`, `source()` 체인, `main` 의 `Result` 반환을 볼 수 있습니다.

▶ `examples/02_thiserror_anyhow.rs` 에서는 `thiserror` 도메인 에러와 `anyhow` 맥락을 함께 사용합니다.

▶ `examples/03_panic_policy.rs` 에서는 `catch_unwind`, `expect`, `debug_assert` 의 쓰임을 확인합니다.

## 실무에서는

- **라이브러리는 구체 에러, 애플리케이션은 anyhow.** 공개 크레이트에서 `anyhow::Error` 를 반환하면 사용자가 분기할 수 없습니다. 반대로 `main` 에서 모든 도메인 에러 변형을 나열하면 유지비가 큽니다.
- **에러 메시지에 값을 넣습니다.** "설정이 잘못되었습니다"보다 "port 설정이 숫자가 아닙니다: abc"가 낫습니다. 단, 비밀번호·토큰은 메시지에 넣지 않습니다.
- **`source()` 를 살립니다.** `#[from]`/`#[source]` 를 쓰면 원인 체인이 남습니다. 로그에서 `{:#}` 나 `chain()` 을 활용하세요.
- **에러를 삼키지 않습니다.** `let _ = ...`, `.ok()` 만 쓰면 실패가 사라집니다. 정말 무시해도 되는 경우에도 `inspect_err` 로 로그를 남깁니다.
- **재시도 가능성으로 분류합니다.** 네트워크 시간 초과는 재시도, 유효성 검사 실패는 재시도 무의미, 인증 실패는 사용자 조치가 필요합니다. 이 분류가 재시도 정책과 알림 정책을 결정합니다.
- **panic 은 버그에만.** 사용자 입력 경로에서 `unwrap`/`expect`/`assert` 를 쓰지 않습니다. clippy `unwrap_used` 를 켜고, 테스트에서만 허용하는 팀도 많습니다.

## 정리

- `?` 는 `Err(e)` 를 `return Err(From::from(e))` 로 바꿉니다. 함수의 에러 타입에 `From` 구현이 있어야 합니다.
- 도메인 에러 enum 은 호출자가 분기할 수 있는 변형과 `Display`/`Error`/`source()` 를 제공합니다. 내부 라이브러리 에러를 그대로 노출하지 않습니다.
- `thiserror` 는 `#[error]`, `#[from]`, `#[source]`, `#[error(transparent)]` 로 라이브러리 에러 구현을 줄여 줍니다.
- `anyhow` 는 애플리케이션 경계에서 `context`/`with_context`/`bail!` 로 맥락을 쌓습니다. `{:#}` 와 `chain()` 으로 원인을 출력합니다.
- 복구 가능한 실패는 `Result`, 프로그래머의 실수는 `panic!` 입니다. `expect` 는 불변식을 문서화할 때만, `catch_unwind` 는 격리 경계에 제한적으로 씁니다.
- 계층마다 에러를 번역하고, 핸들러에서 상태 코드·사용자 메시지·로그를 결정합니다.

## 다음 강의 예고

다음 강의 [모듈과 크레이트](/courses/rust/03-types/05-modules-crates)에서는 지금까지 한 파일에 작성한 타입과 에러를 여러 모듈로 나눕니다. `mod`/`use`/`pub`, 파일 구조, 가시성, `Cargo.toml` 의 의존성과 feature 를 배우고, 라이브러리 경계를 실제 디렉터리 구조로 옮기는 연습을 합니다.

## 더 읽을거리

- [The Rust Programming Language — 9.2 Recoverable Errors with Result](https://doc.rust-lang.org/book/ch09-02-recoverable-errors-with-result.html)
- [The Rust Programming Language — 9.3 To panic! or Not to panic!](https://doc.rust-lang.org/book/ch09-03-to-panic-or-not-to-panic.html)
- [thiserror 문서](https://docs.rs/thiserror/latest/thiserror/)
- [anyhow 문서](https://docs.rs/anyhow/latest/anyhow/)
- [Rust Cookbook — Error Handling](https://rust-lang-nursery.github.io/rust-cookbook/error-handling.html)
