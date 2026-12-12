---
title: "캡스톤 1: 로그 분석 CLI"
summary: "파싱·이터레이터·에러 처리·serde·rayon 을 하나로 묶어 로그 분석 CLI 를 완성합니다. CLI 계약과 종료 코드, 스트리밍 처리, 병렬 집계, 테스트 가능한 구조를 실무 수준으로 설계합니다."
duration: 70
level: 고급
tags: [rust, cli, clap, capstone, rayon, serde, logging, exit-code]
requiresKey: false
objectives:
  - "clap derive 로 서브커맨드·옵션·검증 규칙을 갖춘 CLI 계약을 설계할 수 있다"
  - "표준 입력과 파일을 스트리밍으로 읽어 메모리 사용을 일정하게 유지하는 파서를 작성할 수 있다"
  - "anyhow·thiserror 로 오류 맥락을 보존하고 종료 코드 규약을 지킬 수 있다"
  - "사람이 읽는 출력과 JSON 출력을 같은 집계 결과에서 생성할 수 있다"
  - "rayon 으로 집계를 병렬화하고 순차 결과와 동일함을 테스트로 보장할 수 있다"
---

## 왜 필요한가요?

지금까지 배운 문법과 라이브러리는 대부분 작은 예제 안에 있었습니다. 실무에서는 이 조각들이 하나의 프로그램으로 합쳐져야 합니다. 로그 분석 CLI 는 그 연습에 알맞은 주제입니다. 입력은 크고 지저분하며, 출력은 사람과 기계 모두가 읽어야 하고, 실패했을 때 운영자가 원인을 알 수 있어야 합니다.

CLI 는 배포가 간단합니다. 바이너리 하나를 복사하면 되고, 컨테이너·CI·크론 작업 어디에나 붙일 수 있습니다. 그래서 "로그에서 오류율과 p95 지연을 뽑아 JSON 으로 출력하는 도구"는 사내 도구로 자주 만들어집니다. 이 강의에서는 `logctl` 이라는 이름으로 다음 기능을 완성합니다.

- 파일 또는 표준 입력에서 로그를 읽습니다.
- `summary`, `errors` 서브커맨드로 요약과 오류 목록을 냅니다.
- `--format json` 으로 기계가 읽는 출력을 냅니다.
- 잘못된 줄은 건너뛰되, 몇 줄을 건너뛰었는지 보고합니다.
- 큰 파일에서도 메모리를 폭발시키지 않습니다.

이 과정에서 clap, anyhow, serde, rayon 을 다시 사용하지만, 이번에는 "라이브러리를 어떻게 조합하는가"가 초점입니다.

## 핵심 개념 1: CLI 계약 설계

CLI 도 API 입니다. 사용자가 어떤 인자를 넣고, 무엇을 받고, 실패 시 어떤 종료 코드를 받는지가 계약입니다. clap derive 로 선언하면 도움말과 검증이 함께 만들어집니다.

```rust
use clap::{Parser, Subcommand};

#[derive(Parser)]
#[command(name = "logctl", version, about = "로그 파일을 요약합니다")]
struct Cli {
    #[arg(short, long, default_value = "-")]
    input: String,

    #[arg(long, value_enum, default_value_t = Format::Human)]
    format: Format,

    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    Summary {
        #[arg(long, default_value_t = 3, value_parser = clap::value_parser!(u8).range(1..=50))]
        top: u8,
    },
    Errors {
        #[arg(long)]
        service: Option<String>,
    },
}
```

설계할 때 정할 것들이 있습니다.

- **입력 기본값**: `-` 를 표준 입력으로 해석하는 관례를 따르면 파이프와 잘 맞습니다.
- **서브커맨드**: 동작이 여러 개라면 서브커맨드로 나눕니다. 플래그 조합으로 모드를 표현하면 검증이 복잡해집니다.
- **검증 범위**: `--top` 은 1~50 처럼 `value_parser` 로 제한합니다. 잘못된 값은 프로그램 로직에 도달하기 전에 사용법 오류로 끝납니다.
- **출력 분리**: 데이터는 stdout, 로그·진행 메시지·오류는 stderr 로 보냅니다. 그래야 파이프로 JSON 만 받을 수 있습니다.
- **종료 코드**: 성공 0, 실행 중 오류 1, 사용법 오류 2 가 관례입니다. clap 은 사용법 오류에 2 를 사용합니다.

`Cli::parse()` 는 `--help` 나 잘못된 인자를 만나면 직접 프로세스를 종료합니다. 라이브러리 코드나 테스트에서는 `parse_from`·`try_parse_from` 을 써서 종료를 피합니다.

```rust
let cli = Cli::parse_from(["logctl", "--format", "json", "summary", "--top", "5"]);
let error = Cli::try_parse_from(["logctl", "summary", "--top", "999"]).unwrap_err();
assert_eq!(error.exit_code(), 2);
```

## 핵심 개념 2: 스트리밍 파싱

로그 파일은 수 GB 가 될 수 있습니다. `read_to_string` 으로 전부 메모리에 올리면 OOM 이 납니다. `BufRead::lines` 로 한 줄씩 읽고, 필요한 집계만 유지합니다.

```rust
use std::io::{self, BufRead};

fn process<R: BufRead>(reader: R) -> io::Result<Summary> {
    let mut summary = Summary::default();
    for line in reader.lines() {
        let line = line?;
        if let Some(entry) = parse_line(&line) {
            summary.add(entry);
        } else {
            summary.skipped += 1;
        }
    }
    Ok(summary)
}
```

이 구조의 메모리 사용량은 집계 결과의 크기에만 비례합니다. 서비스별 오류 수를 `BTreeMap` 에 담으면 서비스 수만큼만 메모리를 씁니다. p95 를 구하려면 지연 값을 모두 보관해야 하므로, 이때는 메모리 사용량이 줄 수에 비례합니다. 대용량이라면 히스토그램(고정 구간 버킷)으로 근사하는 방법을 검토합니다.

파서는 **관대하되 투명** 해야 합니다. 잘못된 줄 하나 때문에 전체 작업을 실패시키지 않되, 몇 줄을 건너뛰었는지 반드시 보고합니다. 조용히 무시하면 "왜 오류가 0건인가"를 오해하게 됩니다.

```rust
fn parse_line(line: &str) -> Option<Entry<'_>> {
    let mut parts = line.split_whitespace();
    let _timestamp = parts.next()?;
    let level = match parts.next()? {
        "INFO" => Level::Info,
        "WARN" => Level::Warn,
        "ERROR" => Level::Error,
        _ => return None,
    };
    let service = parts.next()?;
    let duration_ms = parts.next()?.parse().ok()?;
    parts.next()?; // 메시지가 없으면 잘린 줄로 간주
    Some(Entry { level, service, duration_ms })
}
```

`?` 연산자는 `Option` 문맥에서 `None` 을 조기에 반환합니다. 파싱 실패 지점마다 `match` 를 쓰지 않아도 되어 읽기 쉬워집니다. 반환하는 `Entry` 가 입력 줄의 `&str` 을 빌리므로, 줄을 저장하지 않고 바로 집계하면 복사가 없습니다.

> [!WARNING]
> `lines()` 는 줄 끝의 `\n` 을 제거하지만 `\r\n` 의 `\r` 은 남길 수 있습니다. 윈도우에서 만든 로그를 읽는다면 `trim_end_matches('\r')` 를 적용하세요. 또 잘못된 UTF-8 은 `io::Error` 가 되므로, 바이너리 로그에는 `read_until(b'\n')` 과 손실 허용 변환을 검토합니다.

## 핵심 개념 3: 오류 처리와 종료 코드

CLI 의 오류는 세 층으로 나눕니다.

1. **사용법 오류**: 인자 누락, 범위 초과, 알 수 없는 플래그. clap 이 처리하고 종료 코드 2.
2. **실행 오류**: 파일 없음, 권한, 파싱 불가능한 설정. `anyhow` 로 맥락을 붙이고 종료 코드 1.
3. **부분 실패**: 일부 줄만 잘못됨. 작업은 계속하고 요약에 건너뛴 수를 보고.

```rust
use anyhow::{Context, Result};

fn run(cli: Cli) -> Result<()> {
    let reader: Box<dyn BufRead> = if cli.input == "-" {
        Box::new(io::stdin().lock())
    } else {
        let file = File::open(&cli.input)
            .with_context(|| format!("{} 파일을 열 수 없습니다", cli.input))?;
        Box::new(BufReader::new(file))
    };

    let summary = process(reader).context("로그를 읽는 중 오류")?;
    render(&summary, cli.format)?;
    Ok(())
}

fn main() -> ExitCode {
    let cli = Cli::parse();
    match run(cli) {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("logctl: {error:#}");
            ExitCode::FAILURE
        }
    }
}
```

`{error:#}` 는 `anyhow` 의 원인 체인을 한 줄에 이어 출력합니다. `eprintln!` 을 쓰는 이유는 stdout 을 데이터 전용으로 유지하기 위해서입니다.

라이브러리 코드에는 `thiserror` 로 구체적인 오류 타입을 정의하고, 바이너리 최상위에서 `anyhow` 로 합치는 조합이 일반적입니다. 호출자가 오류 종류를 구분해야 한다면 `thiserror`, 운영자가 원인만 알면 된다면 `anyhow` 입니다.

> [!NOTE]
> 파이프의 소비자가 먼저 종료되면 stdout 쓰기가 `BrokenPipe` 오류를 냅니다. `head` 와 함께 쓸 때 흔합니다. 이 오류는 실패가 아니므로 조용히 종료 코드 0 으로 끝내는 처리가 사용자 경험에 좋습니다.

## 핵심 개념 4: 출력 형식과 스키마

같은 집계 결과에서 사람용과 기계용 출력을 만듭니다. 사람용은 표와 요약, 기계용은 JSON 입니다.

```rust
#[derive(serde::Serialize)]
struct SummaryJson<'a> {
    total: usize,
    info: usize,
    warn: usize,
    error: usize,
    error_rate: f64,
    p95_ms: u32,
    top_error_service: Option<&'a str>,
}

fn render_json(summary: &SummaryJson<'_>) -> serde_json::Result<String> {
    serde_json::to_string_pretty(summary)
}
```

JSON 스키마는 한 번 공개하면 바꾸기 어렵습니다. 필드 이름을 안정적으로 유지하고, 새 필드는 추가만 합니다. 숫자는 정수/실수를 명확히 하고, 없을 수 있는 값은 `null` 로 표현할지 필드를 생략할지 정합니다. `serde` 의 `skip_serializing_if` 를 쓰면 선택 필드를 생략할 수 있습니다.

사람용 출력은 `std::fmt::Write` 로 조립하면 할당을 줄일 수 있습니다.

```rust
let mut out = String::with_capacity(256);
writeln!(&mut out, "총 {total}줄, 오류 {error}줄 ({rate:.1}%)")?;
writeln!(&mut out, "p95 {p95}ms, 최대 {max}ms")?;
```

표를 예쁘게 만들고 싶다면 열 너비를 계산해 정렬합니다. 색상은 터미널일 때만 켭니다(`std::io::IsTerminal`). 색상 코드가 파일에 섞이면 후처리 도구가 깨집니다.

```mermaid
flowchart LR
    A["CLI 인자<br/>(clap)"] --> B["입력 선택<br/>stdin / file"]
    B --> C["줄 단위 파싱"]
    C -->|유효| D["집계<br/>레벨·지연·서비스"]
    C -->|무효| E["건너뛴 수"]
    D --> F{"--format"}
    E --> F
    F -->|human| G["표·요약"]
    F -->|json| H["serde_json"]
    G --> I["stdout"]
    H --> I
    D -.-> J["stderr<br/>경고·오류"]
```

## 핵심 개념 5: rayon 으로 병렬 집계

줄 파싱과 집계는 서로 독립적이므로 데이터 병렬화가 잘 됩니다. rayon 의 `par_iter().fold().reduce()` 로 청크별 지역 집계를 만들고 합칩니다.

```rust
let totals = lines
    .par_iter()
    .fold(Totals::default, |mut acc, line| {
        if let Some((is_error, duration)) = parse(line) {
            acc.add_line(is_error, duration);
        }
        acc
    })
    .reduce(Totals::default, Totals::merge);
```

`fold` 의 초기값은 청크마다 새로 만들어지고, `reduce` 가 결합합니다. 결합 연산은 **결합 법칙과 교환 법칙**을 만족해야 합니다. 덧셈과 최댓값은 그렇고, "마지막 값"이나 순서에 의존하는 연산은 그렇지 않습니다.

병렬화가 항상 이득은 아닙니다. 입력이 작으면 스레드 풀 준비와 병합 비용이 더 큽니다. 실측 예시에서는 50,000줄에서 순차 56ms, 병렬 10ms 정도였지만, 100줄 수준에서는 순차가 충분히 빠릅니다. **임계값을 두고 작은 입력은 순차로 처리**하는 것이 실용적입니다.

또한 결과의 순서를 보장해야 한다면 병렬 수집 후 정렬해야 합니다. 집계 값은 순서와 무관하지만, "오류 상위 N개" 목록은 동률 처리 규칙을 정해야 재현 가능한 출력이 됩니다.

▶ 오른쪽 IDE의 `examples/01_log_pipeline.rs` 를 실행해 보세요. 파싱 실패를 세면서 레벨·지연·서비스별 오류를 집계합니다.

▶ `examples/02_clap_cli.rs` 에서는 서브커맨드, 범위 검증, 종료 코드 2 를 확인합니다.

▶ `examples/03_rayon_aggregate.rs` 에서는 50,000줄 집계를 순차와 병렬로 비교하고 결과가 같은지 검증합니다.

## 핵심 개념 6: 릴리스와 배포

CLI 는 바이너리 하나로 배포되는 경우가 많지만, 그 바이너리가 모든 환경에서 동작하려면 빌드 대상을 정해야 합니다.

```bash
# 현재 플랫폼용 릴리스 빌드
cargo build --release

# 정적 링크로 배포하면 glibc 버전 차이를 피할 수 있습니다.
rustup target add x86_64-unknown-linux-musl
cargo build --release --target x86_64-unknown-linux-musl
```

`--release` 는 최적화와 함께 디버그 어서션을 끕니다. 운영 바이너리에서는 `debug = true` 를 함께 켜 심볼을 남기거나, 별도 심볼 파일을 보관해 장애 분석에 대비합니다. 바이너리 크기가 중요하면 `strip`, LTO, `panic = "abort"` 를 검토하되, 이번 강의의 성능 측정 원칙처럼 하나씩 바꾸고 확인합니다.

배포 파이프라인에는 다음을 넣습니다.

- **CI 매트릭스**: Linux·macOS·Windows, 필요하면 musl·ARM 타깃.
- **버전 고정**: `rust-toolchain.toml` 과 `Cargo.lock` 을 커밋해 재현 가능한 빌드를 만듭니다.
- **체크섬·서명**: 다운로드 파일의 무결성을 검증합니다.
- **도움말·완성 스크립트**: clap 이 만든 `--help` 를 문서로 쓰고, 필요하면 셸 완성 스크립트를 생성합니다.
- **종료 코드 문서화**: 자동화가 의존하는 0·1·2 의 의미를 README 에 적습니다.

> [!TIP]
> "내 컴퓨터에서 빌드된다"와 "운영 서버에서 실행된다"는 다릅니다. 컨테이너의 최소 이미지에는 셸·CA 인증서·로케일이 없을 수 있습니다. 실제 배포 이미지에서 스모크 테스트를 실행하세요.

## 실무에서는

- **로그 형식을 먼저 고정합니다.** 자유 형식 로그는 파서가 금방 깨집니다. JSON Lines 처럼 구조화된 형식을 권장하고, 사람용 로그에는 일관된 접두사를 둡니다.
- **입력 검증을 경계에 둡니다.** 파일 크기, 줄 길이, 압축 여부를 확인합니다. 압축 로그는 `flate2` 같은 크레이트가 필요하지만 이 샌드박스에는 없으므로, 실제 프로젝트에서 별도로 추가합니다.
- **진행 상황은 stderr 로.** stdout 에 진행률을 쓰면 JSON 파이프가 깨집니다. 큰 파일에서는 일정 줄마다 stderr 에 진행률을 출력합니다.
- **시그널 처리를 고려합니다.** Ctrl+C 로 중단할 때 임시 파일·부분 출력이 남지 않도록 정리합니다. `ctrlc` 크레이트 없이도 기본 종료는 동작하지만, 정리 작업이 필요하면 별도 처리를 둡니다.
- **버전과 도움말을 제공합니다.** clap 의 `version`·`about` 은 최소 문서입니다. 서브커맨드마다 예제를 추가하면 지원 문의가 줄어듭니다.
- **테스트는 파서와 집계를 중심으로.** CLI 전체를 프로세스로 띄우는 테스트는 느리고 불안정합니다. `parse_from` 으로 인자 계약을, 순수 함수로 집계를, 골든 파일로 출력 형식을 검증합니다.
- **릴리스 바이너리를 측정합니다.** `--release` 에서 동작과 성능을 확인하고, 필요하면 LTO·`codegen-units=1` 을 적용합니다. 디버그 빌드 성능으로 판단하지 않습니다.
- **출력 스키마를 문서화합니다.** JSON 필드와 종료 코드, 건너뛴 줄의 의미를 README 에 적습니다. 운영 자동화가 여기에 의존합니다.

> [!TIP]
> "도구가 조용히 성공하는 것"보다 "무엇을 건너뛰었는지 말하는 것"이 신뢰를 만듭니다. 요약 출력에 `skipped` 를 항상 포함하고, 0 이 아니면 경고를 stderr 에 남기세요.

## 정리

- CLI 계약은 인자·서브커맨드·검증·출력 분리·종료 코드로 구성됩니다. clap derive 로 선언하고 `parse_from` 으로 테스트합니다.
- 입력은 `BufRead` 로 스트리밍 처리해 메모리를 일정하게 유지합니다. 잘못된 줄은 건너뛰되 수를 보고합니다.
- 사용법 오류는 2, 실행 오류는 1, 성공은 0 입니다. 데이터는 stdout, 진단은 stderr 로 보냅니다.
- `anyhow` 는 애플리케이션 최상위, `thiserror` 는 라이브러리 오류 타입에 어울립니다.
- 출력은 사람용과 JSON 을 같은 집계에서 생성합니다. 스키마는 추가만 하고 안정적으로 유지합니다.
- rayon 은 독립적인 집계에 잘 맞지만, 작은 입력에서는 순차가 낫습니다. 결과 동일성을 테스트합니다.
- 이 모든 조각을 순수 함수로 나누면 테스트와 최적화가 쉬워집니다.
- 릴리스 타깃과 종료 코드, 출력 스키마를 문서화하고 실제 배포 환경에서 스모크 테스트합니다.

## 다음 강의 예고

다음 강의 [캡스톤 2: 비동기 키-값 서비스](/courses/rust/09-capstone-trends/02-capstone-async-service)에서는 tokio 와 axum 으로 HTTP 키-값 저장소를 만듭니다. 공유 상태, 요청 추출자, 에러 응답, `tower::ServiceExt` 를 이용한 네트워크 없는 테스트, 영속화까지 이어서 다룹니다. 이번 CLI 에서 만든 집계 로직이 서비스의 통계 엔드포인트로 어떻게 재사용되는지도 확인합니다.

## 더 읽을거리

- [Command Line Interface Guidelines](https://clig.dev/)
- [clap — Derive tutorial](https://docs.rs/clap/latest/clap/_derive/_tutorial/index.html)
- [anyhow — Error handling for applications](https://docs.rs/anyhow/latest/anyhow/)
- [The Rust CLI Book](https://rust-cli.github.io/book/index.html)
- [serde — Serialization framework](https://serde.rs/)
- [rayon — Data parallelism](https://docs.rs/rayon/latest/rayon/)
