// clap derive 로 가장 단순한 CLI 를 정의하고 파싱합니다.
//
// 실제 바이너리에서는 `Cli::parse()` 가 표준 인자를 읽지만,
// 여기서는 테스트 가능한 `try_parse_from` 으로 고정된 인자를 넣습니다.

use clap::Parser;
use std::path::PathBuf;

/// 재고 파일을 읽어 요약을 출력하는 도구
#[derive(Debug, Parser)]
#[command(name = "stock", version = "0.1.0", about = "재고 파일 요약 도구", long_about = None)]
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

fn main() {
    let cli = Cli::try_parse_from([
        "stock",
        "orders.csv",
        "--output",
        "report.txt",
        "-l",
        "5",
        "-vv",
    ])
    .expect("정상 인자");

    assert_eq!(cli.input, PathBuf::from("orders.csv"));
    assert_eq!(cli.output, Some(PathBuf::from("report.txt")));
    assert_eq!(cli.limit, 5);
    assert_eq!(cli.verbose, 2);

    // 기본값 확인
    let default = Cli::try_parse_from(["stock", "orders.csv"]).expect("기본값");
    assert_eq!(default.limit, 10);
    assert_eq!(default.verbose, 0);
    assert!(default.output.is_none());

    // 필수 위치 인자가 없으면 오류입니다.
    let missing = Cli::try_parse_from(["stock"]);
    assert!(missing.is_err(), "입력 파일은 필수입니다");
    let err = missing.unwrap_err();
    assert_eq!(err.exit_code(), 2, "인자 오류의 종료 코드는 2");

    println!("입력: {:?}", cli.input);
    println!("상위 {}개, verbose={}", cli.limit, cli.verbose);
    println!("✅ 기본 clap 파싱 확인 완료");
}
