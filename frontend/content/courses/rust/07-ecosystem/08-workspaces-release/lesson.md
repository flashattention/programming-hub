---
title: "워크스페이스와 릴리스"
summary: "여러 크레이트를 하나의 저장소에서 관리하는 Cargo 워크스페이스의 구조와 버전·의존성 상속, feature 플래그의 가산성, 릴리스 프로파일의 크기·속도·빌드 시간 절충을 배웁니다. 크로스 컴파일, CI 검사, crates.io 게시까지 배포 흐름을 정리합니다."
duration: 65
level: 고급
tags: [rust, cargo, workspace, features, release, cross-compilation, ci, crates-io]
requiresKey: false
objectives:
  - "워크스페이스 루트와 멤버 매니페스트를 구성하고 버전·의존성을 상속할 수 있다"
  - "feature 플래그를 가산적으로 설계하고 feature 조합을 테스트할 수 있다"
  - "릴리스 프로파일의 lto·codegen-units·panic·strip 설정을 목적에 맞게 조정할 수 있다"
  - "크로스 컴파일 대상과 링커·정적 링크 선택의 차이를 설명할 수 있다"
  - "CI 검사와 cargo publish 순서를 구성해 crates.io 에 안전하게 게시할 수 있다"
---

## 왜 필요한가요?

프로젝트가 커지면 크레이트 하나로 모든 것을 담기 어렵습니다. CLI 바이너리, 핵심 도메인 라이브러리, 매크로 크레이트, 테스트 헬퍼가 서로 다른 의존성을 가지면서 같은 저장소에 있어야 합니다. 각각 별도 저장소로 나누면 버전을 맞추고 PR 을 여러 번 올리는 비용이 생깁니다.

**워크스페이스(workspace)** 는 여러 크레이트를 하나의 Cargo 프로젝트로 묶습니다. 의존성 해석과 `target/` 디렉터리를 공유하고, 공통 버전·라이선스·의존성을 상속합니다. 한 번의 `cargo test --workspace` 로 전체를 검증하고, 변경된 크레이트만 다시 빌드합니다.

배포 단계에서는 다른 문제가 나옵니다. 개발 빌드는 빠르지만 느리고 크고, 릴리스 빌드는 빠르지만 컴파일이 오래 걸립니다. `lto` 와 `codegen-units` 를 어떻게 조합할지, `panic = "abort"` 로 바이너리를 줄일지, 정적 링크로 배포할지 결정해야 합니다. feature 플래그를 잘못 설계하면 사용자가 원하지 않는 의존성을 끌어오고, 조합에 따라 컴파일이 깨집니다.

마지막으로 crates.io 게시는 되돌리기 어렵습니다. 한 번 올린 버전은 삭제할 수 없고 yank 만 가능합니다. 메타데이터, 라이선스, README, feature 조합, MSRV 를 게시 전에 점검해야 합니다. 이번 강의는 **저장소 구조 → 빌드 설정 → 배포** 순서로 실무의 릴리스 경로를 따라갑니다.

## 핵심 개념 1: 워크스페이스 구조

워크스페이스 루트에는 `Cargo.toml` 이 있고, 보통 코드는 `crates/` 아래에 둡니다.

```text
shop/
  Cargo.toml            ← 워크스페이스 루트 (virtual manifest)
  Cargo.lock            ← 전체 의존성 잠금
  crates/
    core/Cargo.toml     ← 도메인 라이브러리
    api/Cargo.toml      ← axum 서비스
    cli/Cargo.toml      ← clap CLI
    macros/Cargo.toml   ← proc-macro
  .github/workflows/ci.yml
```

루트 매니페스트는 `[package]` 없이 `[workspace]` 만 가질 수 있습니다. 이를 **가상 매니페스트(virtual manifest)** 라고 합니다.

```toml
[workspace]
members = ["crates/core", "crates/api", "crates/cli", "crates/macros"]
resolver = "3"

[workspace.package]
version = "0.4.0"
edition = "2024"
rust-version = "1.85"
license = "MIT OR Apache-2.0"
repository = "https://github.com/example/shop"

[workspace.dependencies]
serde = { version = "1", features = ["derive"] }
serde_json = "1"
tokio = { version = "1", features = ["full"] }
tracing = "0.1"
```

멤버는 `crates/*` 같은 글롭으로도 지정할 수 있습니다. 다만 글롭은 새 디렉터리를 자동 포함하므로, 의도치 않은 크레이트가 빌드에 들어가지 않도록 CI 에서 `cargo metadata` 로 목록을 확인하는 편이 좋습니다.

각 멤버는 루트 설정을 상속합니다.

```toml
[package]
name = "shop-api"
version.workspace = true
edition.workspace = true
rust-version.workspace = true
license.workspace = true

[dependencies]
shop-core = { path = "../core" }
serde = { workspace = true }
tokio = { workspace = true }
```

`version.workspace = true` 는 루트의 `[workspace.package]` 값을 가져옵니다. 버전을 한곳에서 올리면 모든 크레이트가 함께 올라가므로, 함께 배포하는 프로젝트에 적합합니다. 크레이트마다 독립적인 버전을 쓴다면 상속하지 않고 각자 지정합니다.

`[workspace.dependencies]` 는 버전을 한곳에 모읍니다. 멤버는 `workspace = true` 로 가져오고, 필요한 feature 만 추가할 수 있습니다.

```toml
serde = { workspace = true, features = ["rc"] }
```

이때 실제로는 workspace 에 정의된 feature 와 멤버의 feature 가 **합쳐집니다**. workspace 에 `derive` 가 있으면 모든 사용처에 적용됩니다.

`resolver` 는 워크스페이스 전체에 하나만 적용됩니다. edition 2024 패키지는 resolver 3이 기본이고, 가상 워크스페이스에서는 멤버 edition 이 resolver 를 정하지 않으므로 루트에 `resolver = "3"` 을 명시하는 것이 좋습니다. resolver 3은 `rust-version` 을 고려해 의존성 버전을 고릅니다. MSRV 를 지키고 싶다면 중요합니다.

```mermaid
flowchart TD
    R["workspace Cargo.toml<br/>members · resolver · workspace.dependencies"] --> C["shop-core<br/>lib"]
    R --> A["shop-api<br/>bin"]
    R --> L["shop-cli<br/>bin"]
    R --> M["shop-macros<br/>proc-macro"]
    A --> C
    L --> C
    C -.-> S["serde · tokio"]
```

`default-members` 를 지정하면 `cargo build` 가 기본으로 빌드할 크레이트를 제한할 수 있습니다. 배포 대상이 아닌 내부 도구가 많은 저장소에서 빌드 시간을 줄입니다.

```toml
[workspace]
members = ["crates/*"]
default-members = ["crates/api", "crates/cli"]
```

## 핵심 개념 2: feature 플래그 설계

feature 는 조건부 컴파일과 선택적 의존성을 켭니다.

```toml
[features]
default = ["json"]
json = ["dep:serde_json"]
metrics = ["dep:prometheus"]
tls = ["dep:rustls", "dep:tokio-rustls"]

[dependencies]
serde_json = { version = "1", optional = true }
prometheus = { version = "0.14", optional = true }
rustls = { version = "0.23", optional = true }
tokio-rustls = { version = "0.26", optional = true }
```

`dep:` 문법은 선택적 의존성을 feature 이름으로 노출하지 않고 내부에서만 켭니다. `dep:serde_json` 이 없으면 `serde_json` 이라는 암묵적 feature 가 생겨 이름이 충돌할 수 있습니다.

feature 설계의 첫 원칙은 **가산성(additivity)** 입니다. 어떤 feature 조합을 켜도 동작이 깨지지 않고, 기능이 추가되는 방향이어야 합니다. 예를 들어 `tls` 와 `plain` 을 동시에 켰을 때 컴파일 오류가 나는 설계는 피합니다. 배타적 선택은 런타임 설정이나 별도 타입으로 표현합니다.

```rust
#[cfg(feature = "json")]
pub fn to_json<T: serde::Serialize>(value: &T) -> Result<String, serde_json::Error> {
    serde_json::to_string(value)
}
```

feature 조합은 **2의 n승**으로 늘어납니다. 모든 조합을 다 테스트하기는 어렵지만, 최소한 다음은 확인합니다.

- `--no-default-features`
- `--all-features`
- 주요 feature 하나씩
- 문서·예제·벤치마크 대상

```bash
cargo test --workspace --all-features
cargo check --workspace --no-default-features
cargo test -p shop-core --features json
```

`cargo hack` 은 feature 조합을 자동으로 순회합니다. CI 시간이 허용한다면 `cargo hack check --feature-powerset` 같은 도구를 검토합니다. 이 샌드박스에는 없으므로 개념으로만 알아 둡니다.

> [!WARNING]
> feature 는 **전역적으로 합쳐집니다.** 같은 크레이트가 여러 의존성 경로로 들어오면 feature 합집합이 적용됩니다. 한 사용처가 `default-features = false` 로 껐다 해도 다른 사용처가 켜면 다시 켜집니다. "이 feature 는 절대 켜지면 안 된다"는 가정은 깨질 수 있습니다.

## 핵심 개념 3: 릴리스 프로파일

Cargo 프로파일은 최적화·디버그 정보·패닉 전략을 정합니다. 기본값을 알아야 조정할 수 있습니다.

| 설정 | `dev` 기본 | `release` 기본 | 의미 |
|---|---|---|---|
| `opt-level` | 0 | 3 | 최적화 수준(0~3, `s`, `z`) |
| `debug` | true | false | 디버그 정보 |
| `lto` | false | false | 크로스 크레이트 최적화 |
| `codegen-units` | 256 | 16 | 병렬 코드 생성 단위 |
| `panic` | unwind | unwind | 패닉 시 스택 해제 여부 |
| `strip` | none | none | 심볼 제거 |
| `overflow-checks` | true | false | 정수 오버플로 검사 |
| `incremental` | true | false | 증분 컴파일 |

프로덕션용으로 자주 쓰는 설정은 다음과 같습니다.

```toml
[profile.release]
lto = "thin"
codegen-units = 1
panic = "abort"
strip = "symbols"
```

- `lto = "thin"` 은 fat LTO 에 가까운 최적화를 더 짧은 빌드 시간에 제공합니다. `true`(fat)는 가장 공격적이지만 링크가 오래 걸립니다.
- `codegen-units = 1` 은 LLVM 이 더 넓은 범위를 최적화하게 하지만 컴파일이 느려집니다.
- `panic = "abort"` 는 unwind 테이블을 없애 바이너리를 줄입니다. 대신 `catch_unwind` 가 동작하지 않고, 패닉 시 프로세스가 즉시 종료됩니다.
- `strip = "symbols"` 는 심볼을 제거해 크기를 줄입니다. 프로파일링에는 `debug = true` 와 `strip = false` 가 필요합니다.

빌드 시간이 문제라면 **개발 프로파일에서 의존성만 최적화**하는 방법이 있습니다.

```toml
[profile.dev.package."*"]
opt-level = 2
```

내 코드는 빠르게 컴파일하고, 무거운 의존성은 최적화된 상태로 실행해 개발 중 성능을 확보합니다.

프로파일링용 커스텀 프로파일도 유용합니다.

```toml
[profile.profiling]
inherits = "release"
debug = true
strip = false
lto = "thin"
```

`cargo build --profile profiling` 으로 빌드하면 flamegraph 에 함수 이름이 남습니다. 배포용 릴리스와 프로파일링용을 분리하면 재현성이 좋아집니다.

> [!NOTE]
> `panic = "abort"` 는 서버에서 흔히 쓰지만, 라이브러리 크레이트에는 권하지 않습니다. 라이브러리의 panic 전략은 최종 바이너리가 결정해야 하며, 라이브러리가 abort 를 강제하면 사용자의 `catch_unwind` 가 깨집니다.

## 핵심 개념 4: 크로스 컴파일

크로스 컴파일은 한 호스트에서 다른 대상(target)용 바이너리를 만드는 것입니다. 대상은 **타깃 트리플**로 지정합니다.

```bash
rustup target add x86_64-unknown-linux-musl
cargo build --release --target x86_64-unknown-linux-musl
```

| 타깃 | 특징 | 쓰는 곳 |
|---|---|---|
| `x86_64-unknown-linux-gnu` | glibc 동적 링크 | 일반 Linux 서버 |
| `x86_64-unknown-linux-musl` | musl 정적 링크 | 컨테이너·최소 이미지 |
| `aarch64-unknown-linux-gnu` | ARM64 Linux | Graviton·라즈베리파이 |
| `x86_64-pc-windows-msvc` | Windows MSVC | Windows 배포 |
| `aarch64-apple-darwin` | Apple Silicon | macOS |

musl 타깃은 대부분 정적 링크되어 `scratch` 이미지에도 넣을 수 있습니다. 다만 DNS 해석·로케일·OpenSSL 같은 C 라이브러리 의존성이 있으면 추가 설정이 필요합니다. 순수 Rust TLS(rustls)를 쓰면 이런 의존성을 줄일 수 있습니다.

크로스 컴파일에서 링커가 문제를 일으키는 경우가 많습니다. `aarch64` 용으로 빌드하려면 `aarch64-linux-gnu-gcc` 같은 크로스 링커가 필요합니다. `cross` 나 `cargo-zigbuild` 는 컨테이너·zig 툴체인으로 이 설정을 대신해 줍니다.

```toml
# .cargo/config.toml 개념 예시
[target.aarch64-unknown-linux-gnu]
linker = "aarch64-linux-gnu-gcc"
```

코드에서는 `cfg` 로 플랫폼 차이를 처리합니다.

```rust
#[cfg(target_os = "linux")]
fn default_data_dir() -> std::path::PathBuf {
    std::path::PathBuf::from("/var/lib/shop")
}

#[cfg(target_os = "macos")]
fn default_data_dir() -> std::path::PathBuf {
    std::path::PathBuf::from("/usr/local/var/shop")
}
```

CI 에서는 대상별로 빌드 작업을 나눕니다. 모든 대상을 한 번에 빌드하면 시간이 오래 걸리므로, 릴리스 태그에서만 전체 대상을 빌드하고 PR 에서는 호스트 대상만 검사하는 식으로 나눕니다.

## 핵심 개념 5: CI 파이프라인

Rust CI 의 기본 순서는 다음과 같습니다.

```mermaid
flowchart LR
    A["fmt --check"] --> B["clippy -D warnings"]
    B --> C["test --workspace"]
    C --> D["feature 조합 check"]
    D --> E["MSRV job"]
    E --> F["audit · deny"]
    F --> G["build --release"]
    G --> H["package · publish"]
```

각 단계의 목적은 다음과 같습니다.

| 단계 | 명령 | 잡는 문제 |
|---|---|---|
| 포맷 | `cargo fmt --all -- --check` | 스타일 diff |
| 린트 | `cargo clippy --workspace --all-targets -- -D warnings` | 흔한 버그·비효율 |
| 테스트 | `cargo test --workspace --all-targets` | 기능 회귀 |
| feature | `cargo check --no-default-features`, `--all-features` | 조건부 컴파일 깨짐 |
| MSRV | 오래된 툴체인으로 `cargo check` | 최소 버전 약속 위반 |
| 보안 | `cargo audit`, `cargo deny check` | 취약 의존성·라이선스 |
| 문서 | `cargo doc --no-deps` | 문서 링크·경고 |

`--all-targets` 는 라이브러리·바이너리뿐 아니라 테스트·예제·벤치마크까지 컴파일합니다. 깨진 예제를 놓치지 않는 데 중요합니다.

MSRV(Minimum Supported Rust Version)는 `rust-version` 에 적고, CI 에서 그 버전으로 빌드해 약속을 검증합니다.

```toml
[package]
rust-version = "1.85"
```

`cargo +1.85.0 check --workspace` 같은 작업을 별도로 둡니다. resolver 3은 MSRV 를 고려해 의존성을 고르지만, 모든 의존성이 `rust-version` 을 선언하지는 않으므로 CI 검증이 여전히 필요합니다.

캐시는 `~/.cargo/registry`, `~/.cargo/git`, `target/` 을 대상으로 합니다. `Swatinem/rust-cache` 같은 액션이 흔히 쓰입니다. 캐시 키에 `Cargo.lock` 과 툴체인 버전을 넣어 잘못된 재사용을 막습니다.

바이너리를 배포하는 프로젝트는 `Cargo.lock` 을 커밋합니다. 라이브러리는 보통 커밋하지 않지만, 재현 가능한 CI 를 위해 커밋하는 팀도 많습니다. 어느 쪽이든 **정책을 정하고 일관되게** 적용합니다.

## 핵심 개념 6: crates.io 게시

게시 전에 매니페스트 메타데이터를 채웁니다.

```toml
[package]
name = "shop-core"
version = "0.4.0"
edition = "2024"
rust-version = "1.85"
description = "재고와 주문 도메인 모델"
license = "MIT OR Apache-2.0"
repository = "https://github.com/example/shop"
documentation = "https://docs.rs/shop-core"
readme = "README.md"
keywords = ["inventory", "orders"]
categories = ["database"]

[package.metadata.docs.rs]
all-features = true
```

`license` 는 SPDX 식별자여야 하고, `license-file` 과 함께 쓰지 않습니다. `description` 은 crates.io 검색에 노출되므로 한 문장으로 목적을 설명합니다. `keywords` 는 최대 5개, `categories` 는 crates.io 목록에서 고릅니다.

게시 전에 패키지 내용을 확인합니다.

```bash
cargo package --list
cargo package --allow-dirty
cargo publish --dry-run --allow-dirty
```

`cargo package` 는 `.crate` 파일을 만들어 실제로 게시될 파일 목록을 보여 줍니다. `target/`·비밀 파일·큰 테스트 데이터가 들어가지 않는지 확인합니다. `.gitignore` 와 별개로 `include`/`exclude` 로 제어할 수 있습니다.

게시 순서는 의존성 순서를 따릅니다. `shop-core` 를 먼저 올리고, 그 버전이 crates.io 에 반영된 뒤 `shop-api` 를 올립니다. path 의존성은 게시 시 버전 요구사항으로 바뀌므로, `shop-core = { path = "../core", version = "0.4.0" }` 처럼 **path 와 version 을 함께** 적습니다. version 이 없으면 게시가 거부됩니다.

```bash
cargo publish -p shop-core
cargo publish -p shop-api
```

한 번 게시한 버전은 삭제할 수 없습니다. 실수로 올렸다면 `cargo yank --version 0.4.0` 으로 새 프로젝트의 선택을 막고, 수정 버전을 올립니다. yank 는 이미 잠긴 `Cargo.lock` 의 사용을 막지 않습니다.

인증은 `cargo login` 으로 토큰을 저장하거나, CI 에서 `CARGO_REGISTRY_TOKEN` 환경 변수를 씁니다. 토큰은 저장소 비밀값으로 두고 로그에 출력하지 않습니다. crates.io 는 토큰 범위를 제한하고 정기적으로 교체하도록 권장합니다.

> [!CAUTION]
> 게시는 되돌릴 수 없습니다. `--dry-run` 없이 바로 올리지 말고, 버전·feature·README·라이선스를 확인합니다. 잘못된 버전을 yank 해도 다운로드 수와 태그는 남습니다.

## 핵심 개념 7: 릴리스 절차

실무 릴리스는 다음 순서로 진행합니다.

1. **변경 사항을 모읍니다.** CHANGELOG 에 Added·Changed·Fixed·Removed 를 정리합니다.
2. **버전을 정합니다.** SemVer 규칙에 따라 major/minor/patch 를 올립니다. 0.x 는 minor 가 호환성 경계입니다.
3. **의존성을 갱신합니다.** `cargo update` 후 테스트합니다. `Cargo.lock` diff 를 리뷰합니다.
4. **검사를 돌립니다.** fmt·clippy·test·feature 조합·MSRV·audit 를 모두 통과해야 합니다.
5. **릴리스 빌드를 만듭니다.** `cargo build --release --locked --target ...` 로 재현 가능하게 빌드합니다.
6. **태그와 아티팩트를 남깁니다.** `v0.4.0` 태그, 체크섬, 서명, SBOM 을 보관합니다.
7. **게시합니다.** 내부 크레이트부터 `cargo publish --locked` 로 올립니다.
8. **배포 후 확인합니다.** docs.rs 빌드, 설치 스모크 테스트, 롤백 계획을 확인합니다.

`--locked` 는 `Cargo.lock` 을 변경하지 않고 빌드하도록 강제합니다. CI 와 릴리스에서 의존성이 몰래 바뀌는 것을 막습니다.

```bash
cargo build --release --locked
cargo test --workspace --locked
cargo publish --locked -p shop-core
```

docs.rs 는 게시된 크레이트의 문서를 자동 빌드합니다. `[package.metadata.docs.rs]` 의 `all-features`, `rustdoc-args` 로 설정을 조정합니다. 문서 빌드가 실패하면 사용자는 문서를 볼 수 없으므로, 게시 후 docs.rs 상태를 확인합니다.

▶ 오른쪽 IDE의 `examples/01_semver.rs` 를 실행해 보세요. caret 요구사항과 0.x 버전의 호환 범위를 직접 계산합니다.

▶ `examples/02_workspace_graph.rs` 에서는 크레이트 의존 그래프를 위상 정렬해 빌드·게시 순서를 구하고 순환을 검출합니다.

▶ `examples/03_manifest_toml.rs` 에서는 워크스페이스 Cargo.toml 을 파싱해 멤버·버전·프로파일·feature 설정을 검사합니다.

## 실무에서는

- **워크스페이스 버전은 한곳에서 관리합니다.** 함께 배포하는 크레이트는 `[workspace.package]` 버전을 상속하고, 독립 배포하는 크레이트만 별도 버전을 씁니다. 버전 불일치는 게시 순서 오류로 이어집니다.
- **feature 는 가산적으로, 기본값은 최소로.** `default` 에는 가장 흔한 기능만 넣습니다. 기본값이 무거우면 사용자가 `default-features = false` 로 끄고 필요한 것만 켜야 합니다.
- **릴리스 프로파일은 목적별로 나눕니다.** 배포용(`lto="thin"`, `strip`), 프로파일링용(`debug=true`, `strip=false`), 크기 최소화용(`opt-level="z"`)을 분리합니다.
- **`panic = "abort"` 는 최종 바이너리에서만.** 라이브러리에 강제하지 않습니다. 서버에서 패닉을 프로세스 재시작으로 처리할지, 요청 단위로 격리할지 먼저 정합니다.
- **CI 에서 `--all-targets` 와 feature 조합을 돌립니다.** 예제·벤치마크가 깨지는 것을 PR 단계에서 잡습니다.
- **게시는 자동화하되 수동 승인을 둡니다.** 태그와 버전이 일치할 때만 publish 하도록 하고, 토큰은 최소 권한으로 둡니다.
- **릴리스 노트에 마이그레이션을 적습니다.** API 가 바뀌면 before/after 코드를 보여 줍니다. 사용자는 CHANGELOG 만 보고 업그레이드를 결정합니다.

## 정리

- 워크스페이스는 여러 크레이트의 의존성·빌드 캐시·버전·메타데이터를 공유합니다. 가상 매니페스트와 `[workspace.package]`·`[workspace.dependencies]` 상속을 사용합니다.
- resolver 3은 edition 2024의 기본이며 `rust-version` 을 고려해 의존성을 고릅니다. 가상 워크스페이스에서는 루트에 명시합니다.
- feature 는 가산적으로 설계하고 `dep:` 로 선택적 의존성을 감춥니다. `--no-default-features`·`--all-features` 조합을 CI 에서 확인합니다.
- 릴리스 프로파일의 `lto`·`codegen-units`·`panic`·`strip` 은 속도·크기·빌드 시간을 맞바꿉니다. 프로파일링용 프로파일을 따로 둡니다.
- 크로스 컴파일은 타깃 트리플과 링커 설정이 핵심입니다. musl 정적 링크는 배포 이미지를 단순하게 만듭니다.
- CI 는 fmt·clippy·test·feature·MSRV·audit·release build 순으로 구성하고, `--locked` 로 재현성을 지킵니다.
- crates.io 게시는 의존성 순서대로, `--dry-run` 과 `cargo package --list` 로 확인한 뒤 진행합니다. 게시된 버전은 되돌릴 수 없습니다.

## 다음 강의 예고

생태계와 배포까지 다뤘습니다. 다음 모듈 [고급 주제](/courses/rust/08-advanced/01-advanced-traits-typestate) 에서는 연관 상수·GAT·PhantomData·타입 상태 패턴으로 컴파일 타임에 불변식을 새기는 법을 배웁니다. 이번 강의에서 만든 워크스페이스 구조가 그 실습의 무대가 됩니다.

## 더 읽을거리

- [The Cargo Book — Workspaces](https://doc.rust-lang.org/cargo/reference/workspaces.html)
- [The Cargo Book — Features](https://doc.rust-lang.org/cargo/reference/features.html)
- [The Cargo Book — Profiles](https://doc.rust-lang.org/cargo/reference/profiles.html)
- [The Cargo Book — Cross-compilation](https://doc.rust-lang.org/cargo/reference/config.html#targettriple)
- [The Cargo Book — Publishing on crates.io](https://doc.rust-lang.org/cargo/reference/publishing.html)
- [The rustc book — Target triples](https://doc.rust-lang.org/rustc/platform-support.html)
