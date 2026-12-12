// 서브커맨드와 공통 옵션(global)을 구성하는 예제입니다.
//
// `stock add ...`, `stock list ...` 처럼 동사가 앞에 오는 CLI 는
// Subcommand enum 으로 표현합니다.

use clap::{Parser, Subcommand};

#[derive(Debug, Parser)]
#[command(name = "stock", version = "0.1.0", about = "창고 재고 관리")]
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
    /// 재고를 추가합니다
    Add {
        /// 상품 코드
        sku: String,
        /// 수량
        #[arg(short, long, default_value_t = 1)]
        quantity: u32,
    },
    /// 재고 목록을 출력합니다
    List {
        /// JSON 으로 출력
        #[arg(long)]
        json: bool,
        /// 창고 코드로 필터
        #[arg(long)]
        warehouse: Option<String>,
    },
    /// 재고를 제거합니다
    Remove {
        sku: String,
        /// 확인 없이 제거
        #[arg(long)]
        force: bool,
    },
}

fn main() {
    let cli = Cli::try_parse_from([
        "stock",
        "--log-level",
        "debug",
        "add",
        "KB-01",
        "--quantity",
        "3",
    ])
    .expect("서브커맨드 파싱");

    assert_eq!(cli.log_level, "debug");
    assert!(!cli.dry_run);
    match cli.command {
        Command::Add { sku, quantity } => {
            assert_eq!(sku, "KB-01");
            assert_eq!(quantity, 3);
        }
        other => panic!("Add 여야 합니다: {other:?}"),
    }

    // global 옵션은 서브커맨드 뒤에도 올 수 있습니다.
    let after = Cli::try_parse_from(["stock", "list", "--json", "--log-level", "warn"])
        .expect("global 위치");
    assert_eq!(after.log_level, "warn");
    assert!(matches!(after.command, Command::List { json: true, .. }));

    let remove = Cli::try_parse_from(["stock", "remove", "MS-02", "--force"]).expect("remove");
    assert!(matches!(remove.command, Command::Remove { force: true, .. }));

    // 없는 서브커맨드는 오류입니다.
    assert!(Cli::try_parse_from(["stock", "rename", "A"]).is_err());

    println!("✅ 서브커맨드 파싱 확인 완료");
}
