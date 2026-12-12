// panic 정책: 복구 가능한 실패는 Result, 불변식 위반은 panic
// catch_unwind 로 격리 경계를 만들고, expect 로 불변식을 문서화합니다.

use std::panic::{AssertUnwindSafe, catch_unwind};

fn average(values: &[u32]) -> f64 {
    // 호출자가 빈 슬라이스를 넘기는 것은 버그입니다.
    assert!(!values.is_empty(), "average: values 가 비어 있으면 안 됩니다");
    values.iter().map(|v| *v as f64).sum::<f64>() / values.len() as f64
}

fn parse_qty(raw: &str) -> Result<u32, String> {
    let value: u32 = raw
        .parse()
        .map_err(|_| format!("수량이 숫자가 아닙니다: {raw}"))?;
    if value == 0 {
        return Err(String::from("수량은 1 이상이어야 합니다"));
    }
    Ok(value)
}

fn default_port() -> u16 {
    // 배포물에 항상 포함되는 상수이므로 실패는 프로그래머의 실수입니다.
    const RAW: &str = "8080";
    RAW.parse().expect("DEFAULT_PORT 는 유효한 u16 이어야 합니다")
}

fn main() {
    // 1) 정상 호출
    println!("1) 평균: {:.2}", average(&[10, 20, 30]));

    // 2) 불변식 위반은 panic. 경계에서 잡아 격리합니다.
    let result = catch_unwind(AssertUnwindSafe(|| average(&[])));
    match result {
        Ok(value) => println!("2) 예상 밖 성공: {value}"),
        Err(_) => println!("2) 빈 슬라이스는 panic 으로 격리되었습니다"),
    }

    // 3) 사용자 입력 오류는 Result
    for raw in ["3", "0", "abc"] {
        println!("3) parse_qty({raw:?}) = {:?}", parse_qty(raw));
    }

    // 4) expect 는 불변식을 문서화합니다.
    println!("4) 기본 포트: {}", default_port());

    // 5) debug_assert 는 디버그 빌드에서만 검사합니다.
    let quantity = 3;
    debug_assert!(quantity > 0, "수량은 양수여야 합니다");
    println!("5) 수량: {quantity}");

    // 6) panic 메시지를 직접 만들 수도 있습니다.
    let impossible = std::panic::catch_unwind(|| {
        panic!("도달하면 안 되는 분기입니다: state=Closed");
    });
    println!("6) 직접 panic 격리: ok={}", impossible.is_ok());
}
