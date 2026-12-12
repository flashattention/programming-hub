---
title: "모듈과 크레이트"
summary: "파일이 커질 때 코드를 나누는 기준과 mod·use·pub 의 규칙을 배웁니다. 크레이트 루트와 파일 구조, 가시성(pub(crate)·pub(super)), 재내보내기, Cargo.toml 의 의존성·feature 까지 익혀 라이브러리 경계를 실제 구조로 옮깁니다."
duration: 60
level: 중급
tags: [rust, modules, crates, cargo, visibility, features]
requiresKey: false
objectives:
  - "mod 로 모듈 트리를 만들고 crate·super·self 경로로 항목을 참조할 수 있다"
  - "파일 기반 모듈 구조(src/lib.rs, src/foo.rs)를 읽고 새 모듈을 올바른 위치에 추가할 수 있다"
  - "pub·pub(crate)·pub(super)와 비공개 기본값의 차이를 설명하고 공개 API를 설계할 수 있다"
  - "pub use 로 공개 경계를 정리하는 파사드 패턴을 적용할 수 있다"
  - "Cargo.toml 의 dependencies·dev-dependencies·features 를 구분하고 feature 를 추가할 수 있다"
---

## 왜 필요한가요?

처음에는 `main.rs` 한 파일로 시작합니다. 300줄까지는 괜찮습니다. 2,000줄이 되면 함수 이름이 겹치고, "이 함수는 어디서든 호출해도 되는가"를 알 수 없게 됩니다. 누군가 편의를 위해 전역 상태를 만들고, 다른 모듈이 그 내부 구현에 의존하기 시작하면 작은 변경이 연쇄적으로 퍼집니다.

모듈은 이 문제를 **이름 공간**과 **가시성 경계**로 해결합니다. `catalog::find` 와 `checkout::find` 는 이름이 같아도 서로 다른 함수입니다. 모듈 밖에서는 `pub` 로 공개한 것만 보입니다. 그래서 "공개 API"와 "내부 구현"을 물리적으로 나눌 수 있습니다.

Rust 의 모듈 시스템은 다른 언어와 몇 가지 점에서 다릅니다.

- **파일이 곧 모듈은 아닙니다.** `mod foo;` 라고 선언해야 `foo.rs` 가 컴파일 대상이 됩니다. 선언하지 않은 파일은 무시됩니다.
- **가시성은 기본이 비공개입니다.** 같은 모듈 안에서만 보이고, 부모·자식·형제 모듈에는 보이지 않습니다.
- **크레이트(crate)는 컴파일 단위입니다.** 하나의 크레이트는 라이브러리(`lib.rs`)이거나 실행 파일(`main.rs`)입니다. 패키지(package)는 `Cargo.toml` 하나로 묶인 크레이트들의 집합입니다.

이번 강의에서는 작은 상점 코드를 모듈로 나누고, 공개 경계를 정리한 뒤, `Cargo.toml` 로 의존성과 feature 를 관리하는 방법까지 봅니다.

## 핵심 개념 1: 크레이트와 모듈 트리

크레이트의 시작점을 **크레이트 루트(crate root)** 라고 합니다. 라이브러리는 `src/lib.rs`, 실행 파일은 `src/main.rs` 가 루트입니다. 루트에서 `mod` 로 자식 모듈을 선언합니다.

```rust
// src/lib.rs
pub mod catalog;
pub mod checkout;

mod internal; // 비공개 모듈: 크레이트 밖에서 접근 불가
```

```text
src/
  lib.rs          ← 크레이트 루트
  catalog.rs      ← mod catalog;
  checkout.rs     ← mod checkout;
  internal.rs     ← mod internal;
```

`mod catalog;` 는 컴파일러에게 "`catalog` 모듈을 찾아라"고 알려 줍니다. 컴파일러는 같은 디렉터리의 `catalog.rs` 또는 `catalog/mod.rs` 를 찾습니다. 2018 에디션 이후로는 `catalog.rs` 방식이 권장됩니다.

모듈은 중첩될 수 있습니다.

```rust
// src/catalog.rs
pub mod stock {
    pub fn available(sku: &str) -> bool {
        sku.starts_with("A-")
    }
}

pub fn find(sku: &str) -> Option<String> {
    if stock::available(sku) { Some(sku.to_string()) } else { None }
}
```

이때 경로는 `crate::catalog::stock::available` 입니다. 모듈 트리는 디렉터리 트리와 비슷하지만, 파일 시스템과 일대일로 대응하지 않아도 됩니다. 한 파일 안에 여러 `mod` 블록을 둘 수 있고, `#[path = "..."]` 로 위치를 바꿀 수도 있습니다. 중요한 것은 **선언 관계**입니다.

```mermaid
flowchart TD
    R["crate root<br/>src/lib.rs"] --> C["pub mod catalog"]
    R --> K["pub mod checkout"]
    R --> I["mod internal (비공개)"]
    C --> S["pub mod stock"]
    C --> CF["pub fn find"]
    K --> KT["pub fn total"]
    S --> SA["pub fn available"]
    K -. "super::catalog 사용" .-> C
```

패키지와 크레이트의 관계도 정리해 둡시다.

| 용어 | 뜻 | 예 |
|---|---|---|
| 패키지(package) | `Cargo.toml` 하나로 묶인 단위 | `my-shop` |
| 크레이트(crate) | 컴파일 단위. 라이브러리 또는 바이너리 | `my_shop`(lib), `my-shop`(bin) |
| 모듈(module) | 크레이트 안의 이름 공간 | `catalog`, `checkout` |
| 워크스페이스(workspace) | 여러 패키지를 함께 빌드하는 단위 | `members = ["api", "core"]` |

한 패키지에 `src/lib.rs` 와 `src/main.rs` 가 모두 있으면, 라이브러리 크레이트와 바이너리 크레이트가 함께 만들어집니다. 바이너리는 `use my_shop::...` 으로 라이브러리를 사용합니다. 테스트에서 라이브러리를 재사용하기 좋은 구조입니다.

## 핵심 개념 2: use 와 경로

경로는 세 가지로 시작할 수 있습니다.

- `crate::`: 현재 크레이트의 루트부터
- `super::`: 부모 모듈부터
- `self::`: 현재 모듈부터

```rust
// src/checkout.rs
use crate::catalog::{self, Product};
use super::internal::audit;

pub fn total(product: &Product, qty: u32) -> u32 {
    audit("checkout");
    catalog::price(product) * qty
}
```

`use` 는 이름을 현재 범위로 가져오는 선언입니다. 파일을 복사하는 것이 아니라 **별칭을 만드는 것**입니다. `use crate::catalog::Product;` 뒤에 `Product` 라고 쓰면 `crate::catalog::Product` 를 가리킵니다.

중괄호로 여러 항목을 묶고, `as` 로 이름을 바꿀 수 있습니다.

```rust
use std::collections::{BTreeMap, HashMap};
use std::fmt::Result as FmtResult;
use crate::catalog::Product as CatalogProduct;
```

`self` 를 중괄호 안에 쓰면 모듈 자체를 가져옵니다.

```rust
use crate::catalog::{self, Product};
// catalog::find(...), Product 둘 다 사용 가능
```

`*` 글롭(glob) 가져오기는 편리하지만, 어떤 이름이 들어오는지 보이지 않아 충돌과 가독성 문제를 만듭니다. 테스트의 `use super::*;` 처럼 범위가 좁을 때만 쓰세요.

> [!NOTE]
> `use` 는 가시성을 바꾸지 않습니다. 비공개 항목을 `use` 로 가져와도 사용할 수 없습니다. 반대로 `pub use` 는 "가져온 항목을 이 모듈의 공개 API 로 다시 내보낸다"는 뜻입니다.

## 핵심 개념 3: 가시성 — 기본은 비공개

Rust 의 모든 항목은 기본이 비공개입니다. 같은 모듈과 그 자식 모듈에서만 보입니다.

```rust
mod catalog {
    fn normalize(sku: &str) -> String {
        sku.trim().to_ascii_uppercase()
    }

    pub fn find(sku: &str) -> Option<String> {
        let sku = normalize(sku);
        Some(sku)
    }
}

// catalog::normalize("a"); // E0603: function `normalize` is private
```

`pub` 을 붙이면 부모와 외부에서 보입니다. 그런데 "크레이트 밖에는 공개하지 않고, 크레이트 안에서만 쓰고 싶다"면 `pub(crate)` 를 씁니다.

| 가시성 | 보이는 범위 | 주 용도 |
|---|---|---|
| (없음) | 현재 모듈과 자식 | 내부 구현 |
| `pub(super)` | 부모 모듈 | 형제 모듈과의 협력 |
| `pub(crate)` | 현재 크레이트 전체 | 내부 공용 유틸 |
| `pub` | 크레이트 밖까지 | 공개 API |
| `pub(in path)` | 지정한 조상 모듈 | 세밀한 제어(드묾) |

`pub(super)` 는 부모 모듈까지만 공개합니다. 자식 모듈끼리 공유하고 싶지만 크레이트 밖에는 숨기고 싶을 때 유용합니다.

```rust
mod shop {
    pub mod catalog {
        pub(super) fn normalize(sku: &str) -> String {
            sku.trim().to_ascii_uppercase()
        }
    }

    pub mod checkout {
        pub fn find(sku: &str) -> String {
            super::catalog::normalize(sku) // 부모를 거쳐 접근
        }
    }
}
```

구조체의 필드는 각각 가시성을 가집니다. 구조체 자체가 `pub` 이어도 필드는 기본 비공개입니다.

```rust
pub struct Product {
    pub sku: String,   // 외부에서 읽고 쓸 수 있음
    price: u32,        // 이 모듈 밖에서는 접근 불가
}

impl Product {
    pub fn new(sku: &str, price: u32) -> Self {
        Self { sku: sku.to_string(), price }
    }

    pub fn price(&self) -> u32 {
        self.price
    }
}
```

필드를 비공개로 두면 생성자와 메서드를 통해서만 값을 바꿀 수 있습니다. 이것이 앞 강의에서 본 불변식 보호의 실제 구현입니다. 열거형의 변형은 enum 의 가시성을 따르므로, `pub enum` 이면 변형도 모두 공개됩니다.

`pub use` 는 재내보내기(re-export)입니다. 내부 구조를 감추고 공개 API 를 한곳에 모을 수 있습니다.

```rust
// src/lib.rs
mod catalog;
mod checkout;

pub use catalog::{Product, find};
pub use checkout::total;
```

사용자는 `my_shop::Product` 와 `my_shop::find` 를 쓰고, 내부 파일 구조는 알 필요가 없습니다. 나중에 `catalog` 를 `inventory` 로 바꿔도 공개 경로가 유지됩니다.

## 핵심 개념 4: Cargo.toml — 의존성과 feature

`Cargo.toml` 은 패키지의 메타데이터와 의존성을 선언합니다.

```toml
[package]
name = "my-shop"
version = "0.1.0"
edition = "2024"

[dependencies]
serde = { version = "1", features = ["derive"] }
thiserror = "2"

[dev-dependencies]
proptest = "1"

[features]
default = ["json"]
json = ["dep:serde_json"]
```

| 구분 | 설명 |
|---|---|
| `[dependencies]` | 라이브러리와 바이너리 모두에 필요한 의존성 |
| `[dev-dependencies]` | 테스트·벤치마크·예제에서만 필요한 의존성 |
| `[build-dependencies]` | 빌드 스크립트에서만 필요한 의존성 |
| `[features]` | 조건부로 켜는 기능 묶음 |
| `default` | 기본으로 켜지는 feature 목록 |

의존성 버전은 **유의적 버전(semver)** 규칙을 따릅니다. `"1.2"` 는 `>=1.2.0, <2.0.0` 을 뜻합니다. `Cargo.lock` 은 실제로 설치된 정확한 버전을 고정합니다. 라이브러리 크레이트는 보통 `Cargo.lock` 을 저장소에 커밋하지 않고, 바이너리 크레이트는 커밋해 재현 가능한 빌드를 만듭니다.

feature 는 **추가적(additive)** 이어야 합니다. 한 의존성이 기능을 켜면, 같은 크레이트를 쓰는 다른 의존성도 그 기능을 함께 얻습니다. 그래서 feature 를 끄는 방식으로 동작을 바꾸면 예측이 어려워집니다. "기본은 최소, 기능은 추가"를 원칙으로 하세요.

```toml
[features]
default = []
postgres = ["dep:sqlx-postgres"]
```

```rust
#[cfg(feature = "postgres")]
pub fn connect_postgres(url: &str) -> Result<Connection, Error> {
    // ...
}
```

`#[cfg(feature = "...")]` 는 컴파일 시점에 코드를 포함하거나 제외합니다. 플랫폼별 코드에는 `#[cfg(target_os = "linux")]`, 테스트에는 `#[cfg(test)]` 를 씁니다.

`[workspace]` 는 여러 패키지를 한 번에 빌드합니다.

```toml
[workspace]
members = ["core", "api", "cli"]
resolver = "3"
```

워크스페이스는 다음 모듈 뒤의 릴리스 강의에서 더 자세히 다룹니다. 지금은 "큰 프로젝트는 패키지를 나누고 워크스페이스로 묶는다" 정도만 기억하면 됩니다.

> [!WARNING]
> 샌드박스는 외부 네트워크가 없어 새 크레이트를 받을 수 없습니다. 이 강의의 실행 예제는 표준 라이브러리만 사용하고, `Cargo.toml` 예시는 구조를 보여 주기 위한 것입니다. 실제 프로젝트에서는 `cargo add`, `cargo tree`, `cargo update` 로 의존성을 관리합니다.

## 핵심 개념 5: 파일 구조와 파사드

모듈을 나누는 기준은 "파일 종류"가 아니라 **변경 이유와 공개 경계**입니다.

```text
src/
  lib.rs            ← 공개 API 파사드
  catalog.rs        ← 상품 조회·재고
  pricing.rs        ← 가격 계산 규칙
  checkout.rs       ← 주문 흐름
  internal/
    audit.rs        ← 내부 감사 로그
    ids.rs          ← ID 생성
```

`lib.rs` 는 얇게 유지합니다.

```rust
// src/lib.rs
mod catalog;
mod checkout;
mod internal;
mod pricing;

pub use catalog::{Product, find};
pub use checkout::{Receipt, checkout};
pub use pricing::discount;
```

이렇게 하면 공개 API 가 한 파일에 모여 읽기 쉬워지고, 내부 모듈을 자유롭게 재배치할 수 있습니다. 반대로 모든 것을 `pub` 으로 열면 사용자가 내부 구현에 의존하기 시작하고, 이후 리팩터링이 공개 API 변경이 됩니다.

모듈 안의 테스트는 같은 파일에 둡니다.

```rust
#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn find_normalizes_sku() {
        assert_eq!(find(" a-1 ").as_deref(), Some("A-1"));
    }
}
```

`use super::*;` 는 테스트 모듈에서 부모의 비공개 항목까지 가져옵니다. 테스트는 같은 크레이트 안에 있으므로 내부 구현을 검증할 수 있습니다. 통합 테스트는 `tests/` 디렉터리에 두고, 공개 API 만 사용합니다. 이 구분이 "공개 API 로 충분히 쓸 수 있는가"를 검증합니다.

```mermaid
flowchart LR
    U["사용자 코드"] -->|"my_shop::Product"| P["pub use 파사드"]
    P --> C["catalog 모듈"]
    P --> K["checkout 모듈"]
    C --> I["internal 모듈"]
    K --> I
    I -. "pub(crate) 만" .-> C
```

## 핵심 개념 6: 공개 API 는 계약이다

`pub` 을 붙이는 순간 그 항목은 계약이 됩니다. 이름, 시그니처, 동작, 에러 타입을 바꾸면 사용자 코드가 깨집니다. 그래서 공개 범위를 최소로 시작하세요.

- **처음에는 `pub(crate)` 로 시작하고, 필요해질 때 `pub` 으로 승격합니다.** 반대 방향은 어렵습니다.
- **공개 구조체의 필드는 신중하게.** 필드를 공개하면 사용자가 직접 조작하고, 불변식을 깨는 코드가 생깁니다. 생성자와 메서드를 공개하세요.
- **에러 타입도 공개 API 입니다.** `thiserror` 로 만든 enum 의 변형을 추가하는 것은 보통 호환되지만, 제거·이름 변경은 깨집니다. `#[non_exhaustive]` 를 붙이면 사용자가 모든 변형을 매칭하지 못하게 해서 나중에 변형을 추가할 여지를 남깁니다.
- **`#[doc(hidden)]` 은 공개 API 를 숨기지 않습니다.** 문서에서만 감출 뿐, 접근은 가능합니다. 정말 숨기려면 `pub(crate)` 를 쓰세요.
- **재내보내기로 경로를 안정화합니다.** 내부 파일 구조가 바뀌어도 `pub use` 경로를 유지하면 사용자는 영향을 받지 않습니다.

```rust
#[non_exhaustive]
pub enum ShopError {
    NotFound,
    OutOfStock,
    // 나중에 변형을 추가할 수 있음
}
```

`#[non_exhaustive]` 가 붙은 enum 을 다른 크레이트에서 매칭할 때는 반드시 `_` arm 이 필요합니다. 라이브러리 작성자에게는 유연성을, 사용자에게는 미래 변경에 대한 경고를 줍니다.

▶ 오른쪽 IDE의 `examples/01_modules_inline.rs` 를 실행해 보세요. 한 파일 안의 중첩 모듈, `super` 경로, `pub(crate)` 접근을 볼 수 있습니다.

▶ `examples/02_use_paths.rs` 에서는 `use` 별칭·중괄호·`pub use` 재내보내기를 연습합니다.

▶ `examples/03_visibility.rs` 에서는 비공개 필드와 생성자, `pub(super)` 의 경계를 확인합니다.

## 실무에서는

- **도메인 단위로 모듈을 나눕니다.** `models/`, `utils/` 같은 기술 분류보다 `catalog`, `checkout`, `pricing` 처럼 변경 이유가 같은 코드를 묶습니다. 한 기능을 고칠 때 한 디렉터리만 열게 됩니다.
- **`lib.rs` 는 파사드로 얇게.** 공개 API 목록이 한눈에 보이면 리뷰에서 "이걸 공개해도 되나"를 판단하기 쉽습니다.
- **`pub(crate)` 를 기본값처럼.** 크레이트 내부 유틸은 `pub(crate)`, 모듈 간 협력은 `pub(super)`, 정말 외부 계약만 `pub` 으로 둡니다.
- **feature 는 최소 기본값으로.** `default = []` 에서 시작하고, 사용자가 필요한 기능만 켜게 합니다. feature 조합이 많아지면 CI 에서 주요 조합을 빌드해 확인합니다.
- **dev-dependencies 를 활용합니다.** 테스트용 mock·proptest·tempfile 등은 `[dev-dependencies]` 에 두어 배포 바이너리에 포함되지 않게 합니다.
- **`cargo tree` 로 중복 의존성을 확인합니다.** 같은 크레이트의 여러 버전이 들어오면 컴파일 시간과 바이너리 크기가 늘어납니다. `cargo tree -d` 로 중복을 찾습니다.

## 정리

- 크레이트는 컴파일 단위이고, 크레이트 루트(`lib.rs`/`main.rs`)에서 `mod` 로 모듈 트리를 선언합니다. 선언하지 않은 파일은 컴파일되지 않습니다.
- 경로는 `crate::`, `super::`, `self::` 로 시작하며, `use` 는 별칭을 만들 뿐 가시성을 바꾸지 않습니다.
- 가시성 기본값은 비공개입니다. `pub(super)` → `pub(crate)` → `pub` 순으로 범위를 넓히고, 공개 API 는 계약으로 취급합니다.
- `pub use` 재내보내기로 `lib.rs` 를 파사드로 유지하면 내부 구조를 바꿔도 공개 경로를 지킬 수 있습니다.
- `Cargo.toml` 의 dependencies/dev-dependencies/features 를 구분하고, feature 는 추가적으로 설계합니다.
- 테스트는 같은 모듈의 `#[cfg(test)]` 와 `tests/` 통합 테스트로 나눠 공개 API 의 충분함을 검증합니다.

## 다음 강의 예고

다음 모듈 [추상화](/courses/rust/04-abstraction/01-generics)에서는 구체 타입마다 같은 코드를 반복하지 않는 제네릭을 배웁니다. `Vec<T>`, `Option<T>` 처럼 타입을 매개변수로 받는 함수와 구조체를 만들고, 트레이트 바운드로 "무엇을 할 수 있는 타입인가"를 제한하며, 단형화(monomorphization)가 성능과 바이너리 크기에 어떤 영향을 주는지 확인합니다.

## 더 읽을거리

- [The Rust Programming Language — 7.1 Packages and Crates](https://doc.rust-lang.org/book/ch07-01-packages-and-crates.html)
- [The Rust Programming Language — 7.2 Defining Modules to Control Scope and Privacy](https://doc.rust-lang.org/book/ch07-02-defining-modules-to-control-scope-and-privacy.html)
- [The Rust Programming Language — 7.3 Paths for Referring to an Item in the Module Tree](https://doc.rust-lang.org/book/ch07-03-paths-for-referring-to-an-item-in-the-module-tree.html)
- [The Cargo Book — Features](https://doc.rust-lang.org/cargo/reference/features.html)
- [Rust API Guidelines — Visibility](https://rust-lang.github.io/api-guidelines/necessities.html)
