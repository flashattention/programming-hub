---
title: "테스트와 문서"
summary: "단위 테스트·통합 테스트·문서 테스트가 각각 무엇을 검증하는지 구분하고, 표 기반 테스트와 경계값·프로퍼티 테스트로 입력 공간을 넓게 덮는 법을 배웁니다. rustdoc 주석을 실행 가능한 문서로 유지하는 습관까지 익힙니다."
duration: 55
level: 중급
tags: [rust, testing, cargo-test, rustdoc, proptest, assertions]
requiresKey: false
objectives:
  - "#[test] 함수와 #[cfg(test)] 모듈로 단위 테스트를 작성하고 cargo test 로 실행할 수 있다"
  - "assert!·assert_eq!·should_panic·Result 반환 테스트를 상황에 맞게 선택할 수 있다"
  - "표 기반 테스트로 경계값과 여러 입력을 한 번에 검증할 수 있다"
  - "단위 테스트와 통합 테스트, 문서 테스트의 검증 범위 차이를 설명할 수 있다"
  - "rustdoc 주석과 예제 코드를 문서와 코드가 어긋나지 않게 유지할 수 있다"
---

## 왜 필요한가요?

주문 금액을 계산하는 함수가 있다고 합시다. 할인율을 적용하고, 원 단위로 절사하고, 0원 아래로 내려가지 않게 합니다. 코드를 읽으면 맞는 것 같습니다. 그런데 실제로는 세 가지 함정이 숨어 있을 수 있습니다.

첫째, 경계값입니다. 10% 할인은 `10_000` 에서 `9_000` 이지만 `3_333` 에서는 `2_999.7` 이 되어 절사 방식에 따라 결과가 달라집니다. 둘째, 잘못된 입력입니다. 수량이 0이거나 음수, 쉼표가 빠진 CSV, 숫자 대신 문자가 들어옵니다. 셋째, 리팩터링입니다. 계산 함수를 이터레이터로 바꾸거나 반올림 정책을 바꾸면 기존 동작이 조용히 깨집니다.

테스트는 이 세 가지를 사람의 기억이 아니라 **실행 가능한 코드**로 붙잡아 둡니다. Rust 는 언어와 도구가 테스트를 1급으로 다룹니다. `cargo test` 한 번이면 단위 테스트, 통합 테스트, 문서 안의 예제까지 컴파일하고 실행합니다. 테스트 코드가 본문 코드와 같은 크레이트에 있으므로 `pub` 을 열지 않고도 내부 함수를 검증할 수 있습니다.

문서도 같은 문제를 풉니다. 라이브러리를 쓰는 사람은 소스가 아니라 문서를 먼저 읽습니다. 그런데 문서의 예제가 오래되면 컴파일조차 되지 않는 코드를 복사하게 됩니다. Rust 의 문서 테스트는 `///` 주석 안의 코드 블록을 실제로 컴파일해 실행합니다. 문서가 거짓말을 하면 테스트가 실패합니다. 이번 강의에서는 테스트를 **작성하는 기술**과 **유지하는 기술**을 함께 다룹니다.

## 핵심 개념 1: 테스트의 세 층 — 단위·통합·문서

Rust 프로젝트의 테스트는 위치와 목적에 따라 세 가지로 나뉩니다.

| 종류 | 위치 | 검증 대상 | 접근 범위 |
|---|---|---|---|
| 단위 테스트 | 같은 파일의 `#[cfg(test)] mod tests` | 함수·메서드·모듈 내부 | 비공개 항목 포함 |
| 통합 테스트 | `tests/` 디렉터리의 각 파일 | 공개 API, 크레이트 전체 동작 | `pub` 항목만 |
| 문서 테스트 | `///`·`//!` 주석의 코드 블록 | 문서 예제의 정확성 | 문서에 적힌 그대로 |

단위 테스트는 빠르고 원인을 좁히기 쉽습니다. 대신 구현 세부에 붙기 쉽습니다. 통합 테스트는 사용자가 실제로 쓰는 경로를 검증하지만, 실패했을 때 어느 모듈이 문제인지 찾는 데 시간이 걸립니다. 문서 테스트는 "문서대로 따라 했더니 동작한다"는 계약을 지킵니다.

```mermaid
flowchart TD
    A["cargo test"] --> B["단위 테스트<br/>src 안 #[cfg(test)]"]
    A --> C["통합 테스트<br/>tests/*.rs"]
    A --> D["문서 테스트<br/>/// 코드 블록"]
    B --> E["빠름 · 내부 접근"]
    C --> F["공개 API · 실제 사용"]
    D --> G["문서와 코드 동기화"]
```

`#[cfg(test)]` 는 "테스트 빌드일 때만 컴파일한다"는 뜻입니다. 그래서 테스트 모듈과 테스트용 헬퍼는 일반 바이너리에서 제외되어 크기와 컴파일 시간에 영향을 주지 않습니다. `#[cfg(test)]` 를 붙이지 않은 `mod tests` 는 배포 바이너리에도 들어가므로 주의합니다.

> [!NOTE]
> `cargo test` 는 기본적으로 테스트를 병렬 실행합니다. 테스트끼리 같은 파일이나 전역 상태를 공유하면 순서에 따라 결과가 달라질 수 있습니다. `--test-threads=1` 은 디버깅용이고, 근본 해결은 테스트마다 독립된 임시 자원을 쓰는 것입니다.

## 핵심 개념 2: 첫 테스트와 단언 매크로

테스트 함수는 `#[test]` 속성을 붙인 인자 없는 함수입니다. 반환 타입은 `()` 또는 `Result<(), E>` 입니다.

```rust
pub fn apply_percent(cents: u32, percent: u8) -> u32 {
    let percent = percent.min(90) as u32;
    cents * (100 - percent) / 100
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn applies_ten_percent() {
        assert_eq!(apply_percent(10_000, 10), 9_000);
    }

    #[test]
    fn caps_at_ninety_percent() {
        assert_eq!(apply_percent(1_000, 200), 100);
    }
}
```

`use super::*;` 는 부모 모듈의 항목을 가져옵니다. 비공개 함수도 같은 크레이트의 자식 모듈에서 접근할 수 있으므로 테스트가 내부 구현을 직접 검증할 수 있습니다.

단언 매크로는 목적이 다릅니다.

| 매크로 | 쓰는 곳 | 실패 시 보여 주는 것 |
|---|---|---|
| `assert!(cond)` | 참·거짓 조건 | 조건식과 메시지 |
| `assert_eq!(a, b)` | 값이 같아야 함 | 두 값과 `Debug` 출력 |
| `assert_ne!(a, b)` | 값이 달라야 함 | 두 값과 `Debug` 출력 |
| `panic!("...")` | 직접 실패 | 메시지 |
| `#[should_panic]` | 패닉이 정상 동작 | 패닉 발생 여부 |

`assert_eq!` 는 `PartialEq` 와 `Debug` 를 요구합니다. 커스텀 타입이 둘 다 derive 되어 있지 않으면 테스트가 컴파일되지 않습니다. 테스트를 위해 `Debug` 를 붙이는 것은 흔하고 좋은 이유입니다.

실패 메시지는 **다음 사람을 위한 것**입니다. `assert_eq!(result, 9_000)` 만으로는 어떤 입력이 문제였는지 알기 어렵습니다. 표 기반 테스트에서는 케이스 이름을 메시지에 넣습니다.

```rust
assert_eq!(
    apply_percent(cents, percent),
    expected,
    "케이스 실패: {label} (cents={cents}, percent={percent})"
);
```

`#[should_panic(expected = "parts")]` 는 패닉이 나야 통과하고, 메시지에 `parts` 가 포함되어야 합니다. `expected` 를 생략하면 아무 패닉이나 통과하므로, 다른 버그로 인한 패닉을 놓칠 수 있습니다. 패닉을 정상 제어 흐름으로 쓰는 API 는 최소화하고, 입력 검증은 `Result` 로 돌려주는 편이 좋습니다.

## 핵심 개념 3: Result 를 반환하는 테스트와 표 기반 테스트

테스트 안에서 `?` 를 쓰고 싶다면 반환 타입을 `Result<(), E>` 로 둡니다.

```rust
#[test]
fn parses_quantity() -> Result<(), String> {
    let quantity: u32 = "12".parse().map_err(|e| format!("수량 파싱 실패: {e}"))?;
    assert_eq!(quantity, 12);
    Ok(())
}
```

`Ok(())` 로 끝나면 통과, `Err` 면 실패합니다. `?` 로 조기 반환할 수 있어 준비 코드가 길어질 때 편합니다. 다만 `Err` 의 타입이 `Debug` 를 구현해야 실패 메시지가 보기 좋습니다.

같은 로직을 여러 입력으로 확인할 때는 **표 기반 테스트(table-driven test)** 가 효율적입니다.

```rust
let cases = [
    ("1g 도 1kg 으로 올림", 1u32, 3_500u32),
    ("정확히 1kg", 1_000, 3_500),
    ("1kg 초과는 2kg", 1_001, 4_000),
];
for (label, grams, expected) in cases {
    assert_eq!(calculate(grams), expected, "케이스 실패: {label}");
}
```

배열의 타입을 맞추기 위해 숫자 리터럴에 `u32` 를 붙이는 경우가 많습니다. 케이스가 많아지면 `Vec` 을 쓰거나 별도 함수로 분리해도 됩니다. 중요한 것은 **실패했을 때 어떤 입력인지 즉시 알 수 있게** 만드는 것입니다.

경계값은 특히 중요합니다. 0, 1, 최댓값, 최댓값 - 1, 빈 문자열, 공백만 있는 문자열, 중복 키, 유니코드 경계(예: 한글·이모지)를 넣어 봅니다. "정상 입력 두 개"만 테스트하는 것은 테스트가 아니라 데모입니다.

> [!TIP]
> 테스트 이름은 `test1`, `works` 대신 `rejects_zero_quantity`, `caps_discount_at_ninety_percent` 처럼 **깨졌을 때 무엇이 깨졌는지** 말하게 짓습니다. `cargo test rejects` 로 관련 테스트만 골라 실행할 수도 있습니다.

## 핵심 개념 4: 통합 테스트와 테스트 픽스처

통합 테스트는 `tests/` 디렉터리에 둡니다. 각 파일이 별도의 크레이트로 컴파일되므로 라이브러리의 공개 API 만 사용할 수 있습니다.

```text
my-shop/
  Cargo.toml
  src/lib.rs
  src/pricing.rs
  tests/invoice_flow.rs
  tests/cli_smoke.rs
```

`tests/invoice_flow.rs` 는 `use my_shop::...;` 로 시작합니다. 공개 API 로 주문 생성 → 할인 적용 → 합계 계산 흐름을 검증합니다. 여러 테스트 파일이 같은 헬퍼를 필요로 하면 `tests/common/mod.rs` 에 두고 각 파일에서 `mod common;` 으로 가져옵니다. `tests/common.rs` 로 두면 그 자체가 테스트 크레이트가 되어 "0 tests" 로 실행되므로 `mod.rs` 패턴을 씁니다.

픽스처는 테스트마다 새로 만듭니다. 데이터베이스는 `:memory:` 를 쓰고, 파일은 임시 디렉터리에 만들고, 환경 변수는 테스트 안에서 설정하고 되돌립니다. 전역 상태를 공유하면 테스트 순서에 의존하게 됩니다.

```rust
fn sample_lines() -> Vec<InvoiceLine> {
    vec![
        InvoiceLine::new("KB-01", 2, 39_000),
        InvoiceLine::new("MS-02", 1, 15_000),
    ]
}

#[test]
fn invoice_total_sums_lines() {
    assert_eq!(invoice_total(&sample_lines()), 93_000);
}
```

`sample_lines()` 를 여러 테스트에서 호출해도 각 테스트는 자기 `Vec` 을 받습니다. 공유 `static mut` 이나 `lazy_static` 로 만든 가변 픽스처는 피합니다.

## 핵심 개념 5: 프로퍼티 테스트와 문서 테스트

예시 몇 개로는 입력 공간을 다 덮을 수 없습니다. **프로퍼티 테스트(property test)** 는 "어떤 입력이든 성립해야 하는 성질"을 적고, 라이브러리가 무작위 입력을 만들어 반례를 찾습니다. Rust 에서는 `proptest` 크레이트를 씁니다.

```rust
use proptest::prelude::*;

proptest! {
    #[test]
    fn total_is_never_less_than_subtotal(cents in 0u32..1_000_000, percent in 0u8..=90) {
        let discounted = apply_percent(cents, percent);
        prop_assert!(discounted <= cents);
    }
}
```

프로퍼티는 "0원 이상", "합계는 각 항목의 합", "직렬화 후 역직렬화하면 원래 값" 처럼 **불변식**으로 표현합니다. 실패하면 `proptest` 가 반례와 축소된 최소 입력을 보여 줍니다. 재현을 위해 시드를 고정할 수 있습니다.

문서 테스트는 `///` 주석 안의 코드 블록을 실행합니다. `cargo test --doc` 로 문서 테스트만 돌릴 수 있습니다.

````rust
/// 주문 금액에서 쿠폰을 적용한 결제 금액을 계산합니다.
///
/// ```
/// use my_shop::final_amount;
/// assert_eq!(final_amount(10_000, 2_500), 7_500);
/// assert_eq!(final_amount(1_000, 5_000), 0);
/// ```
pub fn final_amount(subtotal: u32, coupon: u32) -> u32 {
    subtotal.saturating_sub(coupon)
}
````

문서 코드 블록에는 숨김 줄을 둘 수 있습니다. `# use my_shop::...;` 처럼 `#` 로 시작하는 줄은 문서에는 보이지 않고 테스트에서만 컴파일됩니다. `no_run`, `ignore`, `should_panic`, `compile_fail` 같은 속성도 붙일 수 있습니다. `compile_fail` 은 "이 코드는 컴파일되면 안 된다"를 문서로 남길 때 유용합니다.

문서 자체의 품질도 도구가 돕습니다. `cargo doc --open` 으로 HTML 문서를 만들고, `#![warn(missing_docs)]` 로 공개 항목의 문서 누락을 경고하게 할 수 있습니다. `cargo doc --document-private-items` 는 비공개 항목까지 보여 줍니다.

▶ 오른쪽 IDE의 `examples/01_unit_tests.rs` 를 실행해 보세요. `#[test]`, `should_panic`, `Result` 반환 테스트가 한 파일에 들어 있습니다.

▶ `examples/02_table_driven.rs` 에서는 경계값을 표로 모아 검증하고, `catch_unwind` 로 패닉 조건을 확인합니다.

▶ `examples/03_doc_comments.rs` 에서는 rustdoc 주석과 그 예제를 테스트에서 어떻게 동기화하는지 봅니다.

## 핵심 개념 6: 테스트를 유지하는 규칙

테스트는 한 번 쓰고 버리는 코드가 아닙니다. 기능이 바뀌면 함께 바뀌어야 하고, 너무 구현에 붙으면 리팩터링을 방해합니다.

- **공개 동작을 검증합니다.** 비공개 헬퍼의 호출 횟수보다 결과를 검증합니다. 결과가 같다면 구현을 바꿀 자유를 남깁니다.
- **한 테스트에 한 가지 이유만 담습니다.** 단언이 여러 개여도 같은 시나리오의 연속이면 괜찮지만, 서로 다른 관심사를 한 테스트에 섞으면 실패 원인이 흐려집니다.
- **시간·난수·네트워크에 의존하지 않습니다.** 시간이 필요하면 시계를 주입하고, 난수는 시드를 고정합니다. 네트워크는 로컬 서버나 mock 으로 대체합니다.
- **실패 메시지에 입력을 남깁니다.** 표 기반 테스트의 `label`, 반복문의 인덱스, 파싱 실패의 원본 문자열을 넣습니다.
- **느린 테스트는 분리합니다.** 기본 `cargo test` 는 빠르게 유지하고, 통합·부하 테스트는 별도 명령이나 `#[ignore]` 로 둡니다.

`#[ignore]` 는 기본 실행에서 제외됩니다. `cargo test -- --ignored` 로 실행합니다. "환경이 갖춰졌을 때만" 도는 테스트에 적합하지만, 영원히 실행되지 않는 테스트가 되지 않도록 CI 에서 한 번은 돌립니다.

## 실무에서는

- **버그를 고칠 때 먼저 재현 테스트를 씁니다.** 실패하는 테스트를 만들고, 고친 뒤 테스트가 통과하는 것을 확인합니다. 같은 버그가 다시 들어오면 테스트가 막습니다.
- **테스트는 문서보다 먼저 최신이 됩니다.** API 사용 예를 문서 테스트로 옮기면 컴파일되는 예제가 유지됩니다. README 의 코드는 `#![doc = include_str!("../README.md")]` 로 문서에 포함할 수 있습니다.
- **CI 에서 `cargo test --all-targets` 를 돌립니다.** 예제(`examples/`)와 벤치마크까지 컴파일 대상에 넣어 깨진 예제를 잡습니다. `cargo clippy -- -D warnings` 를 함께 두면 스타일 문제도 빌드 실패로 만듭니다.
- **커버리지 숫자에 집착하지 않습니다.** `cargo llvm-cov` 같은 도구로 빈 곳을 찾되, 100% 커버리지가 좋은 테스트를 뜻하지는 않습니다. 중요한 분기와 오류 경로를 우선합니다.
- **문서 테스트는 공개 API 에 집중합니다.** 모든 내부 함수에 문서 예제를 붙이면 유지 비용이 커집니다. 사용자가 복사해 갈 가능성이 높은 예제만 문서 테스트로 둡니다.
- **스냅샷 테스트는 신중히 씁니다.** `insta` 같은 도구는 출력 전체를 비교하므로 편리하지만, 의도한 변경인지 매번 확인해야 합니다. 무심코 스냅샷을 승인하면 버그가 기준이 됩니다.

## 정리

- 단위 테스트는 같은 파일의 `#[cfg(test)] mod tests` 에 두고 비공개 항목까지 검증합니다. 통합 테스트는 `tests/` 에서 공개 API 를, 문서 테스트는 `///` 예제를 검증합니다.
- `assert_eq!` 는 값 비교, `assert!` 는 조건, `#[should_panic(expected = "...")]` 는 패닉 조건, `Result<(), E>` 반환은 `?` 를 쓰는 테스트에 적합합니다.
- 표 기반 테스트로 경계값과 여러 입력을 한 번에 확인하고, 실패 메시지에 입력을 남깁니다.
- `proptest` 는 불변식을 무작위 입력으로 검증해 예시 테스트가 놓친 반례를 찾습니다.
- 문서 테스트는 문서의 코드를 실제로 컴파일해 문서와 코드의 불일치를 빌드 실패로 바꿉니다.
- 테스트는 결과와 공개 동작을 검증하고, 시간·난수·전역 상태 의존을 피하며, 버그 재현 테스트를 먼저 작성합니다.

## 다음 강의 예고

테스트로 동작을 고정했다면, 다음 강의 [serde](/courses/rust/07-ecosystem/02-serde) 에서는 구조체를 JSON·TOML 같은 형식으로 바꾸는 직렬화를 다룹니다. `Serialize`·`Deserialize` derive, 필드 이름 변경, enum 표현 방식, 알 수 없는 필드를 거부하는 방법까지 실무에서 바로 쓰는 규칙을 배웁니다.

## 더 읽을거리

- [The Rust Programming Language — 11. Writing Automated Tests](https://doc.rust-lang.org/book/ch11-00-testing.html)
- [The rustc book — Documentation tests](https://doc.rust-lang.org/rustdoc/write-documentation/documentation-tests.html)
- [The Cargo book — cargo test](https://doc.rust-lang.org/cargo/commands/cargo-test.html)
- [proptest — Introduction](https://docs.rs/proptest/latest/proptest/)
- [Rust API Guidelines — Documentation](https://rust-lang.github.io/api-guidelines/documentation.html)
