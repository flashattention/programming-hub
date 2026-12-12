// 단위 테스트의 기본 형태를 확인합니다.
//
// 이 파일에는 fn main 이 없고 #[cfg(test)] 모듈만 있습니다.
// 샌드박스는 `rustc --test` 로 컴파일한 뒤 테스트 하네스를 실행합니다.
// 실제 프로젝트에서는 `cargo test` 가 같은 일을 합니다.

/// 할인율을 적용한 금액(원 단위)을 돌려줍니다. 할인율은 최대 90% 입니다.
pub fn apply_percent(cents: u32, percent: u8) -> u32 {
    let percent = percent.min(90) as u32;
    cents * (100 - percent) / 100
}

/// 총액을 인원 수만큼 나눕니다. 나머지는 앞쪽 사람부터 1원씩 더 냅니다.
pub fn split_evenly(total: u32, parts: u32) -> Vec<u32> {
    assert!(parts > 0, "parts 는 1 이상이어야 합니다");
    let base = total / parts;
    let extra = total % parts;
    (0..parts)
        .map(|i| base + u32::from(i < extra))
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn percent_discount_rounds_down() {
        assert_eq!(apply_percent(10_000, 10), 9_000);
        // 3333 * 0.9 = 2999.7 이므로 원 단위 절사로 2999 가 됩니다.
        assert_eq!(apply_percent(3_333, 10), 2_999);
    }

    #[test]
    fn percent_discount_is_capped_at_90() {
        assert_eq!(apply_percent(1_000, 200), 100);
    }

    #[test]
    fn split_distributes_remainder_to_front() {
        assert_eq!(split_evenly(10_000, 3), vec![3_334, 3_333, 3_333]);
        assert_eq!(split_evenly(100, 1), vec![100]);
    }

    #[test]
    #[should_panic(expected = "parts")]
    fn split_rejects_zero_parts() {
        // 패닉이 나야 통과하는 테스트입니다. expected 문자열이 패닉 메시지에 포함되어야 합니다.
        let _ = split_evenly(100, 0);
    }

    #[test]
    fn parse_amount_reports_errors() -> Result<(), String> {
        let parsed: u32 = "1200".parse().map_err(|e| format!("숫자가 아닙니다: {e}"))?;
        assert_eq!(parsed, 1_200);
        Ok(())
    }
}
