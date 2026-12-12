// 정답: 주문·재고 계산에서 타입을 올바르게 다루기
//
// 아래 네 함수의 TODO 를 채우세요. 지금은 컴파일은 되지만 잘못된 값을 돌려주므로
// 채점에서 실패합니다. 반복문은 아직 배우지 않았으니 인덱스(arr[0])와 튜플을 쓰세요.
//
// 1. order_total(unit_prices, quantities) -> u64
//    품목 3개의 (단가 x 수량)을 모두 더한 총액. 단가·수량은 u32 이지만
//    곱하면 u32 범위(약 42억)를 넘을 수 있으니 u64 로 바꿔서(as u64) 계산하세요.
//
// 2. remaining_stock(stock, ordered) -> u32
//    재고에서 주문 수량을 뺀 값. 주문이 재고보다 많으면 0 이어야 합니다(음수 재고 없음).
//    그냥 빼면 u32 에서 오버플로 패닉이 납니다. 2강에서 본 메서드를 쓰세요.
//
// 3. split_amount(amount) -> (u64, u64)
//    금액을 (만 원 단위 몫, 나머지 원)으로 나눕니다. 예) 123_456 → (12, 3_456)
//
// 4. average_price(total, count) -> f64
//    총액(u64)을 개수(u32)로 나눈 평균을 소수점까지 구합니다. 예) (10, 4) → 2.5
//    정수끼리 나누면 소수점이 버려지니 둘 다 f64 로 바꿔서 나누세요.

fn order_total(unit_prices: [u32; 3], quantities: [u32; 3]) -> u64 {
    let first = unit_prices[0] as u64 * quantities[0] as u64;
    let second = unit_prices[1] as u64 * quantities[1] as u64;
    let third = unit_prices[2] as u64 * quantities[2] as u64;
    first + second + third
}

fn remaining_stock(stock: u32, ordered: u32) -> u32 {
    stock.saturating_sub(ordered)
}

fn split_amount(amount: u64) -> (u64, u64) {
    (amount / 10_000, amount % 10_000)
}

fn average_price(total: u64, count: u32) -> f64 {
    total as f64 / count as f64
}

fn main() {
    println!("총액: {}", order_total([4_500, 5_000, 3_800], [2, 1, 3]));
    println!("남은 재고: {}", remaining_stock(5, 8));
    println!("나누기: {:?}", split_amount(123_456));
    println!("평균: {}", average_price(10, 4));

    // ---- 자가 채점
    assert_eq!(order_total([4_500, 5_000, 3_800], [2, 1, 3]), 25_400, "order_total: 4500*2 + 5000*1 + 3800*3 = 25400 이어야 합니다");
    assert_eq!(order_total([0, 0, 0], [5, 5, 5]), 0, "order_total: 단가가 모두 0 이면 0 입니다");
    assert_eq!(
        order_total([3_000_000_000, 1, 2], [3, 0, 1]),
        9_000_000_002,
        "order_total: u32 를 넘는 금액도 정확해야 합니다 (곱하기 전에 as u64)"
    );

    assert_eq!(remaining_stock(10, 3), 7, "remaining_stock: 10 - 3 = 7");
    assert_eq!(remaining_stock(5, 8), 0, "remaining_stock: 주문이 재고보다 많으면 0 이어야 합니다");
    assert_eq!(remaining_stock(0, 0), 0, "remaining_stock: 0 - 0 = 0");

    assert_eq!(split_amount(123_456), (12, 3_456), "split_amount: (만 원 몫, 나머지) 순서의 튜플이어야 합니다");
    assert_eq!(split_amount(9_999), (0, 9_999), "split_amount: 만 원 미만이면 몫은 0 입니다");
    assert_eq!(split_amount(50_000), (5, 0), "split_amount: 나누어떨어지면 나머지는 0 입니다");

    assert_eq!(average_price(10, 4), 2.5, "average_price: 10 / 4 = 2.5 (정수 나눗셈이면 2 가 됩니다)");
    assert_eq!(average_price(25_400, 6), 25_400.0 / 6.0, "average_price: 소수점까지 계산해야 합니다");
    assert_eq!(average_price(7, 7), 1.0, "average_price: 7 / 7 = 1.0");
    println!("✅ 모든 테스트 통과!");
}
