// 표 기반 테스트(table-driven test)와 경계값 검증입니다.
//
// 같은 로직을 여러 입력으로 확인할 때는 케이스를 배열에 모아 두면
// 새 케이스를 추가하기 쉽고, 실패했을 때 어떤 입력이 문제인지 바로 보입니다.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ShippingFee {
    pub base: u32,
    pub per_kg: u32,
}

impl ShippingFee {
    /// 무게(그램)와 지역 할증(원)으로 배송비를 계산합니다.
    /// 1kg 미만은 1kg 으로 올림하고, 도서산간 할증은 별도로 더합니다.
    pub fn calculate(&self, grams: u32, remote_surcharge: u32) -> u32 {
        assert!(grams > 0, "무게는 0보다 커야 합니다");
        let kg = grams.div_ceil(1_000);
        self.base + self.per_kg * kg + remote_surcharge
    }
}

/// 부동소수 비교는 오차 범위를 명시합니다.
pub fn approx_eq(a: f64, b: f64) -> bool {
    (a - b).abs() < 1e-9
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fee_cases() {
        let fee = ShippingFee { base: 3_000, per_kg: 500 };
        let cases = [
            // (설명, 그램, 할증, 기대값)
            ("1g 도 1kg 으로 올림", 1, 0, 3_500),
            ("정확히 1kg", 1_000, 0, 3_500),
            ("1kg 초과는 2kg", 1_001, 0, 4_000),
            ("도서산간 할증", 2_500, 3_000, 7_500),
        ];
        for (label, grams, surcharge, expected) in cases {
            assert_eq!(
                fee.calculate(grams, surcharge),
                expected,
                "케이스 실패: {label} (grams={grams}, surcharge={surcharge})"
            );
        }
    }

    #[test]
    fn average_is_close_enough() {
        let avg = (1.0 + 2.0 + 3.0) / 3.0;
        assert!(approx_eq(avg, 2.0), "평균은 2.0 이어야 합니다: {avg}");
    }

    #[test]
    fn zero_weight_is_rejected() {
        let fee = ShippingFee { base: 3_000, per_kg: 500 };
        let result = std::panic::catch_unwind(|| fee.calculate(0, 0));
        assert!(result.is_err(), "무게 0 은 패닉으로 거부해야 합니다");
    }
}
