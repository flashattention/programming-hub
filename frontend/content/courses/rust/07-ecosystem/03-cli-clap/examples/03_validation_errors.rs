// 값 검증, ValueEnum, 충돌 옵션, 도움말·버전의 종료 코드를 확인합니다.
//
// clap 은 사용자가 잘못된 인자를 주면 프로세스를 종료하지 않고 Error 를 돌려줍니다.
// `try_parse_from` 으로 그 Error 를 검사하면 CLI 동작을 테스트할 수 있습니다.

use clap::error::ErrorKind;
use clap::{CommandFactory, Parser, ValueEnum};

#[derive(Debug, Clone, Copy, PartialEq, Eq, ValueEnum)]
enum Mode {
    Fast,
    Safe,
}

/// 1~65535 사이의 포트만 허용합니다.
fn parse_port(raw: &str) -> Result<u16, String> {
    let port: u16 = raw.parse().map_err(|_| format!("포트는 숫자여야 합니다: {raw}"))?;
    if port == 0 {
        return Err(String::from("포트 0은 사용할 수 없습니다"));
    }
    Ok(port)
}

#[derive(Debug, Parser)]
#[command(name = "serve", version = "0.1.0", about = "로컬 미리보기 서버")]
struct Cli {
    /// 수신 포트
    #[arg(long, value_parser = parse_port, default_value = "8080")]
    port: u16,

    /// 실행 모드
    #[arg(long, value_enum, default_value_t = Mode::Fast)]
    mode: Mode,

    /// 자세한 로그
    #[arg(long, conflicts_with = "quiet")]
    verbose: bool,

    /// 로그 최소화 (--verbose 와 함께 쓸 수 없음)
    #[arg(long)]
    quiet: bool,
}

fn main() {
    // 정의 자체의 일관성을 검사합니다. 개발 중 실수를 빌드 초기에 잡습니다.
    Cli::command().debug_assert();

    let cli = Cli::try_parse_from(["serve", "--port", "3000", "--mode", "safe", "--verbose"])
        .expect("정상 인자");
    assert_eq!(cli.port, 3_000);
    assert_eq!(cli.mode, Mode::Safe);
    assert!(cli.verbose);

    let default = Cli::try_parse_from(["serve"]).expect("기본값");
    assert_eq!(default.port, 8_080);
    assert_eq!(default.mode, Mode::Fast);

    // 범위를 벗어난 값은 ValueValidation 오류입니다.
    let bad_port = Cli::try_parse_from(["serve", "--port", "0"]).unwrap_err();
    assert_eq!(bad_port.kind(), ErrorKind::ValueValidation);

    // 허용되지 않은 enum 값은 InvalidValue 입니다.
    let bad_mode = Cli::try_parse_from(["serve", "--mode", "turbo"]).unwrap_err();
    assert_eq!(bad_mode.kind(), ErrorKind::InvalidValue);

    // 서로 충돌하는 옵션
    let conflict = Cli::try_parse_from(["serve", "--verbose", "--quiet"]).unwrap_err();
    assert_eq!(conflict.kind(), ErrorKind::ArgumentConflict);
    assert_eq!(conflict.exit_code(), 2);

    // --help 와 --version 은 "오류"지만 종료 코드는 0입니다.
    let help = Cli::try_parse_from(["serve", "--help"]).unwrap_err();
    assert_eq!(help.kind(), ErrorKind::DisplayHelp);
    assert_eq!(help.exit_code(), 0);
    assert!(help.to_string().contains("--port"), "도움말에 옵션이 보여야 합니다");

    let version = Cli::try_parse_from(["serve", "--version"]).unwrap_err();
    assert_eq!(version.kind(), ErrorKind::DisplayVersion);
    assert_eq!(version.exit_code(), 0);

    println!("✅ 검증과 종료 코드 확인 완료");
}
