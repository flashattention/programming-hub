// 정답: 재고 관리 CLI 의 인자 정의를 완성하세요.
//
// 목표는 다음과 같은 명령줄을 받는 도구입니다.
//
//   stock add KB-01
//   stock add KB-01 -q 3
//   stock --log-level debug --dry-run add KB-01
//   stock report
//   stock report --format json
//
// 아래 TODO 를 채우면 자가 채점이 통과합니다.
//
// 1. --log-level 은 어느 위치에서든(서브커맨드 앞/뒤) 받을 수 있어야 합니다.
// 2. Add 의 -q/--quantity 는 1 이상 999 이하만 허용합니다.
//    (clap::value_parser!(u32).range(1..=999) 를 사용하세요.)
// 3. describe 는 파싱된 명령을 다음 형식의 한 줄로 만듭니다.
//    - Add:    "add <sku> x<quantity> log=<log_level> dry_run=<true|false>"
//    - Report: "report format=<text|json> log=<log_level> dry_run=<true|false>"
// 4. parse_cli 는 주어진 인자를 Cli 로 파싱해 돌려줍니다(이미 구현되어 있습니다).
//
// 채점 구역은 바꾸지 마세요.

use clap::{Parser, Subcommand, ValueEnum};

#[derive(Debug, Parser, PartialEq)]
#[command(name = "stock", version = "0.2.0", about = "창고 재고 관리")]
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

#[derive(Debug, Subcommand, PartialEq)]
enum Command {
    /// 재고를 추가합니다
    Add {
        /// 상품 코드
        sku: String,
        /// 수량 (1~999)
        #[arg(short, long, default_value_t = 1, value_parser = clap::value_parser!(u32).range(1..=999))]
        quantity: u32,
    },
    /// 재고 목록을 보고합니다
    Report {
        /// 출력 형식
        #[arg(long, value_enum, default_value_t = Format::Text)]
        format: Format,
    },
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, ValueEnum)]
enum Format {
    Text,
    Json,
}

fn parse_cli(args: &[&str]) -> Result<Cli, clap::Error> {
    Cli::try_parse_from(args)
}

fn describe(cli: &Cli) -> String {
    match &cli.command {
        Command::Add { sku, quantity } => format!(
            "add {sku} x{quantity} log={} dry_run={}",
            cli.log_level, cli.dry_run
        ),
        Command::Report { format } => {
            let label = match format {
                Format::Text => "text",
                Format::Json => "json",
            };
            format!(
                "report format={label} log={} dry_run={}",
                cli.log_level, cli.dry_run
            )
        }
    }
}

fn main() {
    // ---- 자가 채점
    let base = parse_cli(&["stock", "add", "KB-01"]).expect("기본 add");
    assert_eq!(base.log_level, "info", "기본 로그 수준은 info");
    assert!(!base.dry_run, "기본 dry_run 은 false");
    assert_eq!(
        base.command,
        Command::Add { sku: String::from("KB-01"), quantity: 1 },
        "기본 수량은 1"
    );
    assert_eq!(describe(&base), "add KB-01 x1 log=info dry_run=false", "Add 요약 형식");

    let global = parse_cli(&["stock", "--log-level", "debug", "--dry-run", "add", "KB-01", "-q", "3"])
        .expect("global 옵션과 수량");
    assert_eq!(global.log_level, "debug");
    assert!(global.dry_run);
    assert!(matches!(global.command, Command::Add { quantity: 3, .. }));
    assert_eq!(describe(&global), "add KB-01 x3 log=debug dry_run=true", "global 반영");

    // global 옵션은 서브커맨드 뒤에도 올 수 있어야 합니다.
    let after = parse_cli(&["stock", "add", "MS-02", "--log-level", "warn"])
        .expect("서브커맨드 뒤 global");
    assert_eq!(after.log_level, "warn", "global 옵션은 뒤에서도 동작해야 합니다");

    assert!(parse_cli(&["stock", "add", "A-1", "-q", "999"]).is_ok(), "999 는 허용");
    assert!(parse_cli(&["stock", "add", "A-1", "-q", "0"]).is_err(), "0 은 거부");
    assert!(parse_cli(&["stock", "add", "A-1", "-q", "1000"]).is_err(), "1000 은 거부");
    assert!(parse_cli(&["stock", "add"]).is_err(), "sku 는 필수");

    let report = parse_cli(&["stock", "report"]).expect("기본 report");
    assert_eq!(
        report.command,
        Command::Report { format: Format::Text },
        "기본 형식은 text"
    );
    assert_eq!(describe(&report), "report format=text log=info dry_run=false", "Report 요약 형식");

    let json = parse_cli(&["stock", "report", "--format", "json"]).expect("json report");
    assert_eq!(json.command, Command::Report { format: Format::Json });
    assert_eq!(describe(&json), "report format=json log=info dry_run=false", "json 요약");

    let unknown = parse_cli(&["stock", "rename", "A"]).unwrap_err();
    assert_eq!(unknown.exit_code(), 2, "알 수 없는 서브커맨드는 종료 코드 2");

    let help = parse_cli(&["stock", "--help"]).unwrap_err();
    assert_eq!(help.exit_code(), 0, "--help 의 종료 코드는 0");

    println!("✅ 모든 테스트 통과!");
}
