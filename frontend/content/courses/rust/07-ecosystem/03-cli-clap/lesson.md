---
title: "CLI 만들기 — clap"
summary: "clap derive 로 위치 인자·옵션·서브커맨드를 정의하고, value_parser 와 ValueEnum 으로 입력을 검증하며, 종료 코드와 표준 입출력을 지키는 CLI 를 만듭니다. try_parse_from 으로 인자 파싱을 테스트하는 법까지 익힙니다."
duration: 60
level: 중급
tags: [rust, clap, cli, argparse, exit-code, testing]
requiresKey: false
objectives:
  - "clap derive 로 위치 인자·옵션·플래그를 정의하고 기본값을 지정할 수 있다"
  - "Subcommand enum 으로 서브커맨드 CLI 를 구성하고 global 옵션을 배치할 수 있다"
  - "value_parser·ValueEnum·conflicts_with 로 잘못된 입력을 사용자에게 설명할 수 있다"
  - "종료 코드 0·1·2 의 의미를 구분하고 오류를 표준 오류로 보낼 수 있다"
  - "try_parse_from 과 CommandFactory 로 CLI 정의와 파싱을 테스트할 수 있다"
---

## 왜 필요한가요?

CLI 는 사람이 직접 쓰는 인터페이스입니다. 서버 API 와 달리 사용자는 문서를 옆에 두지 않고 `--help` 를 치거나, 오타를 내거나, 파이프로 다른 도구에 연결합니다. 인자 파싱을 직접 만들면 이 세 가지에서 반드시 문제가 생깁니다.

```rust
let args: Vec<String> = std::env::args().collect();
let input = &args[1]; // 인자가 없으면 패닉
if args.contains(&String::from("--verbose")) { /* ... */ }
```

첫째, `args[1]` 은 인자가 없을 때 패닉합니다. 둘째, `--output=report.txt` 와 `--output report.txt` 를 모두 지원하려면 직접 분기해야 합니다. 셋째, `--help` 를 예쁘게 출력하고 종료 코드 0으로 끝내는 일은 생각보다 손이 많이 갑니다. 넷째, `--verbose` 와 `--quiet` 를 동시에 줬을 때 어떻게 할지 결정해야 합니다.

clap 은 이 문제를 선언적으로 해결합니다. 구조체 필드에 `#[arg(...)]` 를 붙이면 파서, 도움말, 오류 메시지, 셸 자동 완성까지 생성됩니다. derive API 는 타입을 그대로 CLI 스키마로 사용하므로, 필드 타입이 `u32` 면 숫자 검증이 자동으로 붙고, enum 이면 허용 값 목록이 도움말에 나옵니다.

이번 강의에서는 작은 재고 관리 도구를 예로 들어 **입력을 정의하고, 검증하고, 실패했을 때 사용자에게 친절하게 알리는** 방법을 배웁니다. 마지막에는 CLI 자체를 테스트하는 법까지 다룹니다. CLI 는 배포 후 고치기 어렵기 때문에, 인자 이름과 종료 코드를 처음부터 신중히 정하는 것이 중요합니다.

## 핵심 개념 1: clap 의 구성 요소

clap 4 의 derive API 는 네 가지 주요 타입으로 구성됩니다.

| 타입 | 역할 | 붙이는 곳 |
|---|---|---|
| `Parser` | 최상위 CLI 정의, `parse`·`try_parse_from` 제공 | 구조체 |
| `Subcommand` | 서브커맨드 enum | enum |
| `Args` | 재사용 가능한 인자 묶음 | 구조체 |
| `ValueEnum` | 허용 값이 정해진 enum | enum |

가장 단순한 형태는 다음과 같습니다.

```rust
use clap::Parser;
use std::path::PathBuf;

/// 재고 파일을 읽어 요약을 출력하는 도구
#[derive(Debug, Parser)]
#[command(name = "stock", version = "0.2.0", about = "창고 재고 관리")]
struct Cli {
    /// 입력 CSV 파일
    input: PathBuf,

    /// 출력 파일 (없으면 표준 출력)
    #[arg(short, long)]
    output: Option<PathBuf>,

    /// 상위 N개만 출력
    #[arg(short, long, default_value_t = 10)]
    limit: u32,

    /// 자세한 로그 (-v, -vv)
    #[arg(short, long, action = clap::ArgAction::Count)]
    verbose: u8,
}
```

`fn main() -> Result<(), Box<dyn std::error::Error>>` 에서 `let cli = Cli::parse();` 를 부르면 표준 인자를 읽습니다. `parse` 는 오류가 나면 직접 프로세스를 종료합니다. 테스트나 라이브러리 안에서는 `try_parse_from` 을 써서 `Result` 로 받습니다.

`#[command(version = "0.2.0")]` 처럼 버전을 직접 적을 수도 있고, Cargo 프로젝트에서는 `version` 만 써서 `CARGO_PKG_VERSION` 을 가져올 수도 있습니다. 이 샌드박스는 cargo 없이 rustc 로 컴파일하므로 버전을 명시합니다.

`default_value_t` 는 값의 `Display` 를 사용하고, `default_value` 는 문자열을 그대로 씁니다. `Option<T>` 필드는 값이 없으면 `None` 이 됩니다. `bool` 필드는 기본적으로 플래그(`--dry-run`)가 되고, `ArgAction::Count` 는 `-vv` 처럼 반복 횟수를 셉니다.

## 핵심 개념 2: 위치 인자, 옵션, 플래그

CLI 인자는 세 종류로 나뉩니다.

- **위치 인자(positional)**: 이름 없이 순서로 받습니다. `stock orders.csv`
- **옵션(option)**: `--output report.txt` 처럼 값을 받습니다.
- **플래그(flag)**: `--dry-run` 처럼 값 없이 참·거짓을 바꿉니다.

```rust
#[derive(Debug, Parser)]
struct Cli {
    /// 필수 위치 인자
    sku: String,

    /// 선택 위치 인자
    warehouse: Option<String>,

    /// 값을 받는 옵션
    #[arg(short, long, default_value_t = 1)]
    quantity: u32,

    /// 참·거짓 플래그
    #[arg(long)]
    force: bool,

    /// 반복 가능한 옵션
    #[arg(long = "tag")]
    tags: Vec<String>,
}
```

`Vec<T>` 필드는 옵션을 여러 번 받습니다. `--tag urgent --tag gift` 는 `vec!["urgent", "gift"]` 가 됩니다. 쉼표로 구분하고 싶으면 `value_delimiter = ','` 를 붙입니다.

이름 규칙은 다음과 같습니다. 필드 `output_path` 는 기본적으로 `--output-path` 가 됩니다. `#[arg(long = "output")]` 으로 바꿀 수 있습니다. 짧은 이름은 `short` 로 자동 지정되지만, 충돌하면 직접 `short = 'o'` 처럼 적습니다.

> [!TIP]
> 위치 인자는 최소화하는 편이 좋습니다. 위치 인자가 두 개를 넘으면 사용자는 순서를 외워야 하고, 옵션을 추가할 때 하위 호환이 깨지기 쉽습니다. 꼭 필요한 대상 하나만 위치로 받고 나머지는 옵션으로 두세요.

## 핵심 개념 3: 서브커맨드와 global 옵션

여러 동작을 가진 도구는 서브커맨드로 나눕니다. `git commit`, `cargo test` 처럼 동사가 앞에 오는 구조입니다.

```rust
use clap::{Parser, Subcommand};

#[derive(Debug, Parser)]
#[command(name = "stock", version = "0.2.0")]
struct Cli {
    /// 모든 서브커맨드에 적용되는 로그 수준
    #[arg(long, global = true, default_value = "info")]
    log_level: String,

    /// 실제로 저장하지 않고 결과만 확인
    #[arg(long, global = true)]
    dry_run: bool,

    #[command(subcommand)]
    command: Command,
}

#[derive(Debug, Subcommand)]
enum Command {
    Add {
        sku: String,
        #[arg(short, long, default_value_t = 1)]
        quantity: u32,
    },
    List {
        #[arg(long)]
        json: bool,
    },
    Remove {
        sku: String,
        #[arg(long)]
        force: bool,
    },
}
```

`#[command(subcommand)]` 를 붙인 필드가 서브커맨드를 받습니다. `global = true` 는 그 옵션을 서브커맨드에도 전파합니다. 그래서 `stock --log-level debug add KB-01` 과 `stock add KB-01 --log-level debug` 가 모두 동작합니다. 전역 옵션은 사용자가 어느 위치에 써도 되므로 편리하지만, 너무 많으면 도움말이 복잡해집니다.

```mermaid
flowchart TD
    A["stock"] --> B["전역 옵션<br/>--log-level, --dry-run"]
    A --> C["add"]
    A --> D["list"]
    A --> E["remove"]
    C --> C1["sku (필수)<br/>-q/--quantity"]
    D --> D1["--json<br/>--warehouse"]
    E --> E1["sku (필수)<br/>--force"]
```

서브커맨드마다 공통 인자를 재사용하려면 `Args` 를 derive 한 구조체를 `#[command(flatten)]` 으로 넣습니다.

```rust
#[derive(Debug, clap::Args)]
struct Common {
    #[arg(long, global = true)]
    verbose: bool,
}

#[derive(Debug, Parser)]
struct Cli {
    #[command(flatten)]
    common: Common,
    #[command(subcommand)]
    command: Command,
}
```

`flatten` 은 clap 의 인자 합치기이며, serde 의 flatten 과 이름만 같습니다.

## 핵심 개념 4: 입력 검증 — value_parser, ValueEnum, 충돌

CLI 는 신뢰할 수 없는 입력을 받습니다. 타입만으로 부족한 규칙은 `value_parser` 로 추가합니다.

```rust
fn parse_port(raw: &str) -> Result<u16, String> {
    let port: u16 = raw.parse().map_err(|_| format!("포트는 숫자여야 합니다: {raw}"))?;
    if port == 0 {
        return Err(String::from("포트 0은 사용할 수 없습니다"));
    }
    Ok(port)
}

#[arg(long, value_parser = parse_port, default_value = "8080")]
port: u16,
```

파서는 `Result<T, E>` 를 돌려주는 함수면 됩니다. `E` 가 `Display` 를 구현하면 clap 이 오류 메시지에 넣습니다. 숫자 범위는 내장 파서로 간단히 표현할 수 있습니다.

```rust
#[arg(short, long, default_value_t = 1,
      value_parser = clap::value_parser!(u32).range(1..=999))]
quantity: u32,
```

허용 값이 정해진 선택지는 `ValueEnum` 이 적합합니다.

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq, clap::ValueEnum)]
enum Format {
    Text,
    Json,
}

#[arg(long, value_enum, default_value_t = Format::Text)]
format: Format,
```

기본적으로 변형 이름이 kebab-case 로 노출됩니다(`Text` → `text`). `#[value(name = "json")]` 으로 바꿀 수 있습니다. `ValueEnum` 은 `--help` 에 가능한 값 목록을 자동으로 보여 주므로, 문자열을 받고 나중에 `match` 하는 것보다 사용자 친화적입니다.

옵션 간 관계도 선언할 수 있습니다.

| 속성 | 의미 | 예 |
|---|---|---|
| `conflicts_with = "quiet"` | 함께 쓸 수 없음 | `--verbose` 와 `--quiet` |
| `requires = "output"` | 다른 옵션이 필요 | `--append` 는 `--output` 필요 |
| `required_unless_present = "all"` | 조건부 필수 | `--id` 또는 `--all` |
| `required = true` | 필수 옵션 | `--token` |
| `value_parser` | 값 검증 | 포트 범위, 경로 형식 |

충돌 검사는 런타임 검증이지만, clap 이 오류 메시지와 종료 코드를 일관되게 만들어 줍니다. 직접 `if verbose && quiet { ... }` 를 쓰는 것보다 도움말과 오류가 일관됩니다.

## 핵심 개념 5: 종료 코드, 표준 출력·오류, 도움말

CLI 의 종료 코드는 스크립트와 CI 가 읽는 계약입니다. 관례는 다음과 같습니다.

| 코드 | 의미 | 예 |
|---|---|---|
| 0 | 성공, 또는 사용자가 요청한 도움말·버전 | `--help`, `--version` |
| 1 | 실행 중 실패 | 파일 없음, 네트워크 오류, 검증 실패 |
| 2 | 사용법 오류 | 알 수 없는 옵션, 필수 인자 누락, 값 형식 오류 |

clap 은 인자 오류에 2를, `--help`·`--version` 에 0을 돌려줍니다. 애플리케이션 오류는 직접 1로 끝냅니다.

```rust
fn main() {
    let cli = Cli::parse();

    if let Err(err) = run(cli) {
        eprintln!("오류: {err}");
        std::process::exit(1);
    }
}
```

`main` 이 `Result<(), E>` 를 돌려주면 Rust 가 `Err` 를 표시하고 1로 종료합니다. 다만 오류 메시지 형식을 직접 제어하려면 `eprintln!` 과 `exit` 가 낫습니다.

표준 입출력 규칙도 중요합니다.

- **정상 결과는 표준 출력(stdout)** 으로 보냅니다. 파이프(`stock list | jq`)로 다른 도구가 읽습니다.
- **진행 상황·경고·오류는 표준 오류(stderr)** 로 보냅니다. `--json` 출력에 로그가 섞이지 않게 합니다.
- `--help` 는 stdout, 인자 오류 메시지는 stderr 로 나갑니다. 파이프에서 `--help` 를 grep 할 수 있는 이유입니다.

```rust
let cli = Cli::parse();
match run(&cli) {
    Ok(report) => println!("{report}"),
    Err(err) => {
        eprintln!("stock: {err}");
        eprintln!("도움말: stock --help");
        std::process::exit(1);
    }
}
```

`clap::Error` 를 직접 다룰 때는 `err.exit()` 가 적절한 스트림에 출력하고 종료합니다. 테스트에서는 `err.kind()` 와 `err.exit_code()` 를 검사합니다.

```rust
let err = Cli::try_parse_from(["stock", "--port", "0"]).unwrap_err();
assert_eq!(err.kind(), clap::error::ErrorKind::ValueValidation);
assert_eq!(err.exit_code(), 2);
```

## 핵심 개념 6: CLI 테스트와 배포 습관

CLI 는 `try_parse_from` 덕분에 프로세스를 띄우지 않고도 인자 파싱을 테스트할 수 있습니다.

```rust
#[test]
fn parses_add_command() {
    let cli = Cli::try_parse_from(["stock", "add", "KB-01", "-q", "3"]).unwrap();
    assert_eq!(cli.log_level, "info");
    match cli.command {
        Command::Add { sku, quantity } => {
            assert_eq!(sku, "KB-01");
            assert_eq!(quantity, 3);
        }
        other => panic!("Add 가 아닙니다: {other:?}"),
    }
}
```

`CommandFactory::command().debug_assert()` 는 CLI 정의 자체의 일관성을 검사합니다. 짧은 이름 충돌, 잘못된 기본값, 필수 인자 중복 같은 실수를 개발 중에 잡습니다. 가능하면 테스트나 `main` 초기에 한 번 호출합니다.

```rust
use clap::CommandFactory;

#[test]
fn cli_definition_is_valid() {
    Cli::command().debug_assert();
}
```

도움말과 버전도 테스트합니다.

```rust
let help = Cli::try_parse_from(["stock", "--help"]).unwrap_err();
assert_eq!(help.kind(), clap::error::ErrorKind::DisplayHelp);
assert_eq!(help.exit_code(), 0);
assert!(help.to_string().contains("--quantity"));
```

실제 바이너리를 실행해 stdout·stderr·종료 코드를 검증하려면 `assert_cmd` 크레이트를 흔히 씁니다. 이 샌드박스에는 없으므로 개념만 알아 둡니다. `std::process::Command` 로 직접 실행해도 됩니다.

배포 전에는 다음을 확인합니다.

- `--help` 문구가 실제 동작과 맞는가? 기본값, 필수 여부, 허용 값이 최신인가?
- 오류 메시지가 **다음 행동**을 알려 주는가? "invalid value" 만으로는 부족합니다.
- 환경 변수와 설정 파일의 우선순위가 문서화되어 있는가? 보통 `CLI > 환경 변수 > 설정 파일 > 기본값` 입니다.
- 셸 자동 완성이 필요한가? `clap_complete` 로 생성할 수 있습니다.
- 색상 출력을 끌 수 있는가? `NO_COLOR` 환경 변수와 `--no-color` 를 지원하면 로그 수집에 유리합니다.

▶ 오른쪽 IDE의 `examples/01_basic_parse.rs` 를 실행해 보세요. 위치 인자, 옵션, 기본값, 반복 플래그, 필수 인자 오류를 확인합니다.

▶ `examples/02_subcommands.rs` 에서는 서브커맨드와 global 옵션의 위치를 바꿔 가며 파싱합니다.

▶ `examples/03_validation_errors.rs` 에서는 값 검증, ValueEnum, 충돌 옵션, help·version 의 종료 코드를 확인합니다.

## 실무에서는

- **명령 이름은 동사로, 옵션은 명사로 짓습니다.** `stock add`, `stock list` 는 예측 가능하지만 `stock --do-add` 는 외우기 어렵습니다. 기존 도구(git, cargo, kubectl)의 문법을 따르면 학습 비용이 줄어듭니다.
- **`--json` 은 기계용, 기본 출력은 사람용으로 분리합니다.** JSON 출력에는 로그를 섞지 않고, 색상·표 정렬을 끕니다. 스크립트에서 파싱하기 쉬운 안정적인 스키마를 유지합니다.
- **파괴적 동작에는 확인 또는 `--force` 를 둡니다.** `remove` 는 기본적으로 확인을 받고, 자동화에서는 `--force` 를 명시하게 합니다. `--dry-run` 은 미리보기를 제공합니다.
- **오류에 입력과 해결책을 함께 넣습니다.** `"파일을 열 수 없습니다: orders.csv (No such file or directory). --input 으로 경로를 지정하세요."` 처럼 맥락을 붙입니다.
- **설정 우선순위를 한곳에 모읍니다.** CLI 인자, 환경 변수, 설정 파일을 각각 읽고 마지막에 합치는 함수를 두면 테스트하기 쉽습니다. 우선순위가 코드 곳곳에 흩어지면 버그가 됩니다.
- **버전을 출력하고 `--version` 을 지원합니다.** 배포 후 사용자가 어떤 버전을 쓰는지 확인하는 첫 단서입니다. git 커밋 해시를 함께 넣으면 디버깅에 유용합니다.
- **파이프가 끊겨도 패닉하지 않게 합니다.** `head` 로 출력을 자르면 `Broken pipe` 가 날 수 있습니다. `println!` 의 패닉을 피하려면 쓰기 오류를 처리합니다.

## 정리

- clap derive 는 구조체 필드를 CLI 스키마로 바꾸고, 파서·도움말·오류·자동 완성을 생성합니다.
- 위치 인자는 최소화하고, 옵션과 플래그로 의도를 드러냅니다. `default_value_t`·`Option<T>`·`ArgAction::Count` 로 기본값과 반복을 표현합니다.
- 서브커맨드는 `Subcommand` enum 으로, 공통 옵션은 `global = true` 또는 `Args` flatten 으로 구성합니다.
- `value_parser`·`ValueEnum`·`conflicts_with` 로 입력을 검증하고, 도움말에 허용 값을 노출합니다.
- 종료 코드 0(성공·도움말), 1(실행 실패), 2(사용법 오류)를 구분하고, 결과는 stdout·오류는 stderr 로 보냅니다.
- `try_parse_from` 과 `CommandFactory::debug_assert()` 로 파싱과 정의를 테스트합니다.

## 다음 강의 예고

CLI 로 파일을 다뤘다면, 다음 강의 [웹 서비스: axum](/courses/rust/07-ecosystem/04-web-axum) 에서는 HTTP 로 요청을 받는 서비스를 만듭니다. 라우터, 추출자, 공유 상태, 에러 응답, tower 미들웨어, 그리고 `oneshot` 으로 핸들러를 테스트하는 법을 배웁니다.

## 더 읽을거리

- [clap — Derive tutorial](https://docs.rs/clap/latest/clap/_derive/_tutorial/index.html)
- [clap — Attribute reference](https://docs.rs/clap/latest/clap/_derive/index.html)
- [The Cargo book — cargo run](https://doc.rust-lang.org/cargo/commands/cargo-run.html)
- [Command Line Interface Guidelines](https://clig.dev/)
- [Rust CLI working group — Command-line apps](https://rust-cli.github.io/book/)
