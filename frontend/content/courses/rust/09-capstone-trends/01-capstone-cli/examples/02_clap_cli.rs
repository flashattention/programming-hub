// clap derive 로 CLI 계약 만들기: 서브커맨드, 옵션 검증, 종료 코드
// 실제 바이너리에서는 Cli::parse() 를 쓰고, 테스트에서는 parse_from 을 씁니다.

use clap::{Parser, Subcommand};

#[derive(Parser, Debug)]
#[command(
    name = "logctl",
    version = "0.1.0",
    about = "로그 파일을 요약합니다"
)]
struct Cli {
    /// 분석할 로그 파일. 생략하면 표준 입력을 읽습니다.
    #[arg(short, long, default_value = "-")]
    input: String,

    /// 출력 형식
    #[arg(long, value_enum, default_value_t = Format::Human)]
    format: Format,

    #[command(subcommand)]
    command: Command,
}

#[derive(clap::ValueEnum, Clone, Debug, PartialEq, Eq)]
enum Format {
    Human,
    Json,
}

#[derive(Subcommand, Debug)]
enum Command {
    /// 전체 요약
    Summary {
        /// 상위 N개 서비스만 표시
        #[arg(long, default_value_t = 3, value_parser = clap::value_parser!(u8).range(1..=50))]
        top: u8,
    },
    /// 오류만 표시
    Errors {
        /// 특정 서비스로 필터
        #[arg(long)]
        service: Option<String>,
    },
}

fn main() {
    // 1) 정상 인자
    let cli = Cli::parse_from([
        "logctl",
        "--input",
        "orders.log",
        "--format",
        "json",
        "summary",
        "--top",
        "5",
    ]);
    println!("1) input={}, format={:?}", cli.input, cli.format);
    match cli.command {
        Command::Summary { top } => println!("   summary top={top}"),
        Command::Errors { service } => println!("   errors service={service:?}"),
    }

    // 2) 서브커맨드 생략은 오류입니다.
    let error = Cli::try_parse_from(["logctl", "--input", "x.log"]).unwrap_err();
    println!("2) 서브커맨드 누락: kind={:?}, exit={}", error.kind(), error.exit_code());

    // 3) 범위를 벗어난 값은 clap 이 잡습니다.
    let error = Cli::try_parse_from(["logctl", "summary", "--top", "999"]).unwrap_err();
    println!("3) 범위 오류: kind={:?}, exit={}", error.kind(), error.exit_code());

    // 4) 알 수 없는 플래그도 사용법 오류(종료 코드 2)입니다.
    let error = Cli::try_parse_from(["logctl", "summary", "--verbose"]).unwrap_err();
    println!("4) 알 수 없는 플래그: kind={:?}, exit={}", error.kind(), error.exit_code());

    // 5) --help 는 오류가 아니지만 parse 를 호출하면 종료 코드 0 으로 프로세스가 끝납니다.
    let help = Cli::try_parse_from(["logctl", "--help"]).unwrap_err();
    println!("5) help: kind={:?}, exit={}", help.kind(), help.exit_code());

    // 6) 필터 옵션은 선택적입니다.
    let cli = Cli::parse_from(["logctl", "errors", "--service", "payments"]);
    if let Command::Errors { service } = cli.command {
        println!("6) errors service={service:?}");
    }
}
