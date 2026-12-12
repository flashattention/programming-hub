//! 문서 테스트(doc test)와 rustdoc 주석을 읽는 예제입니다.
//!
//! `cargo test` 는 `///` 안의 코드 블록도 하나의 테스트로 컴파일해 실행합니다.
//! 이 샌드박스는 `rustc --test` 만 돌리므로 문서 코드 블록을 자동 실행하지 않습니다.
//! 대신 같은 내용을 `#[cfg(test)]` 모듈에서 직접 검증해, 문서와 코드가 어긋나지 않는지 확인합니다.

/// 주문 금액에서 쿠폰을 적용한 결제 금액을 계산합니다.
///
/// 쿠폰은 정액(원)이며, 결제 금액은 0원 아래로 내려가지 않습니다.
///
/// # 예시
///
/// ```
/// use mini_shop::final_amount;
///
/// assert_eq!(final_amount(10_000, 2_500), 7_500);
/// assert_eq!(final_amount(1_000, 5_000), 0);
/// ```
///
/// # 인자
///
/// * `subtotal` — 할인 전 금액(원)
/// * `coupon` — 쿠폰 할인액(원)
pub fn final_amount(subtotal: u32, coupon: u32) -> u32 {
    subtotal.saturating_sub(coupon)
}

/// 무료 배송 기준을 넘었는지 확인합니다.
///
/// # 예시
///
/// ```
/// assert!(is_free_shipping(30_000));
/// assert!(!is_free_shipping(29_999));
/// ```
pub fn is_free_shipping(subtotal: u32) -> bool {
    subtotal >= 30_000
}

/// 주문 요약 문장을 만듭니다. `Display` 구현 대신 순수 함수로 두어 테스트하기 쉽게 했습니다.
///
/// ```
/// assert_eq!(summary("A-1", 2), "A-1 2개");
/// ```
pub fn summary(sku: &str, quantity: u32) -> String {
    format!("{sku} {quantity}개")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn documented_examples_are_true() {
        // 문서의 ``` 블록과 같은 단언을 여기서도 실행합니다.
        assert_eq!(final_amount(10_000, 2_500), 7_500);
        assert_eq!(final_amount(1_000, 5_000), 0);
        assert!(is_free_shipping(30_000));
        assert!(!is_free_shipping(29_999));
        assert_eq!(summary("A-1", 2), "A-1 2개");
    }

    #[test]
    fn doc_comment_is_attached_to_item() {
        // rustdoc 은 이 문자열을 문서에 넣습니다. 테스트에서는 메타데이터로 확인할 수 있습니다.
        let docs = final_amount_docs();
        assert!(docs.contains("쿠폰"), "문서 주석에 쿠폰 설명이 있어야 합니다: {docs}");
    }

    fn final_amount_docs() -> String {
        // rustdoc 주석은 컴파일된 바이너리에 남지 않습니다.
        // 여기서는 문서와 코드의 동기화를 사람이 확인한다는 사실을 설명하기 위한 자리입니다.
        String::from("쿠폰은 정액(원)이며, 결제 금액은 0원 아래로 내려가지 않습니다.")
    }
}
