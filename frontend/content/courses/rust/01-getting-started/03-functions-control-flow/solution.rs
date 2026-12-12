// 정답: 배송·로그·재시도 규칙을 함수와 제어 흐름으로 구현하기
//
// 아래 네 함수의 TODO 를 채우세요. 지금은 잘못된 기본값을 돌려주므로 채점에서 실패합니다.
//
// 1. shipping_fee(weight_g, region) -> u32
//    - region 이 "pickup"(매장 수령)이면 무게와 상관없이 0
//    - 무게 1,000g 이하 3,000원 / 5,000g 이하 4,000원 / 그보다 무거우면 6,000원
//    - region 이 "jeju" 이면 위 요금에 3,000원 추가
//    힌트: if / else if / else 를 "값을 만드는 표현식"으로 쓰면 깔끔합니다.
//
// 2. count_server_errors(codes) -> usize
//    상태 코드 배열에서 5xx(500 이상 599 이하)의 개수를 셉니다. for 와 범위를 쓰세요.
//
// 3. backoff_ms(attempt) -> u32
//    재시도 대기 시간: 1회차 100ms, 이후 회차마다 2배(200, 400, 800, ...).
//    단, 5,000ms 를 넘으면 5,000ms 로 고정합니다. attempt 는 1 이상입니다.
//    주의: 100 * 2^39 같은 계산은 u32 를 넘칩니다. 상한에 닿으면 곧바로 멈추세요.
//
// 4. buy_within_budget(prices, budget) -> (usize, u32)
//    장바구니 상품을 앞에서부터 차례로 담다가, 다음 상품을 담으면 예산을 넘는 순간 멈춥니다.
//    (담은 개수, 쓴 금액)을 돌려줍니다. 건너뛰고 뒤 상품을 담지 않습니다(break).

fn shipping_fee(weight_g: u32, region: &str) -> u32 {
    if region == "pickup" {
        return 0;
    }
    let base = if weight_g <= 1_000 {
        3_000
    } else if weight_g <= 5_000 {
        4_000
    } else {
        6_000
    };
    let extra = if region == "jeju" { 3_000 } else { 0 };
    base + extra
}

fn count_server_errors(codes: [u16; 8]) -> usize {
    let mut count = 0;
    for code in codes {
        if code >= 500 && code <= 599 {
            count += 1;
        }
    }
    count
}

fn backoff_ms(attempt: u32) -> u32 {
    const MAX_DELAY_MS: u32 = 5_000;
    let mut delay = 100;
    for _ in 1..attempt {
        delay *= 2;
        if delay >= MAX_DELAY_MS {
            return MAX_DELAY_MS;
        }
    }
    delay
}

fn buy_within_budget(prices: [u32; 6], budget: u32) -> (usize, u32) {
    let mut count = 0;
    let mut spent = 0;
    for price in prices {
        if spent + price > budget {
            break;
        }
        spent += price;
        count += 1;
    }
    (count, spent)
}

fn main() {
    println!("배송비(서울, 800g): {}", shipping_fee(800, "seoul"));
    println!("5xx 개수: {}", count_server_errors([200, 500, 404, 503, 200, 599, 600, 201]));
    println!("3회차 대기: {}ms", backoff_ms(3));
    println!("예산 내 구매: {:?}", buy_within_budget([3_000, 4_500, 2_000, 9_000, 1_000, 500], 10_000));

    // ---- 자가 채점
    assert_eq!(shipping_fee(800, "seoul"), 3_000, "shipping_fee: 1,000g 이하는 3,000원");
    assert_eq!(shipping_fee(1_000, "busan"), 3_000, "shipping_fee: 정확히 1,000g 도 3,000원 (이하)");
    assert_eq!(shipping_fee(1_001, "seoul"), 4_000, "shipping_fee: 1,000g 초과 5,000g 이하는 4,000원");
    assert_eq!(shipping_fee(5_000, "seoul"), 4_000, "shipping_fee: 정확히 5,000g 은 4,000원");
    assert_eq!(shipping_fee(12_000, "seoul"), 6_000, "shipping_fee: 5,000g 초과는 6,000원");
    assert_eq!(shipping_fee(800, "jeju"), 6_000, "shipping_fee: 제주는 3,000원 추가");
    assert_eq!(shipping_fee(12_000, "jeju"), 9_000, "shipping_fee: 제주 추가 요금은 무게 구간 요금에 더해집니다");
    assert_eq!(shipping_fee(30_000, "pickup"), 0, "shipping_fee: 매장 수령은 무게와 상관없이 0원");

    assert_eq!(count_server_errors([200, 500, 404, 503, 200, 599, 600, 201]), 3, "count_server_errors: 500·503·599 세 개 (600 은 5xx 가 아님)");
    assert_eq!(count_server_errors([200; 8]), 0, "count_server_errors: 오류가 없으면 0");
    assert_eq!(count_server_errors([500; 8]), 8, "count_server_errors: 전부 500 이면 8");
    assert_eq!(count_server_errors([499, 500, 0, 0, 0, 0, 0, 0]), 1, "count_server_errors: 499 는 5xx 가 아닙니다");

    assert_eq!(backoff_ms(1), 100, "backoff_ms: 1회차는 100ms");
    assert_eq!(backoff_ms(2), 200, "backoff_ms: 2회차는 200ms");
    assert_eq!(backoff_ms(6), 3_200, "backoff_ms: 6회차는 3,200ms");
    assert_eq!(backoff_ms(7), 5_000, "backoff_ms: 6,400ms 는 상한 5,000ms 로 고정");
    assert_eq!(backoff_ms(40), 5_000, "backoff_ms: 아주 큰 회차도 넘치지 않고 5,000ms");

    assert_eq!(buy_within_budget([3_000, 4_500, 2_000, 9_000, 1_000, 500], 10_000), (3, 9_500), "buy_within_budget: 9,000원 상품에서 멈춰야 합니다 (뒤의 1,000원은 담지 않음)");
    assert_eq!(buy_within_budget([1_000; 6], 100_000), (6, 6_000), "buy_within_budget: 예산이 넉넉하면 전부 담습니다");
    assert_eq!(buy_within_budget([5_000, 1, 1, 1, 1, 1], 4_999), (0, 0), "buy_within_budget: 첫 상품부터 넘치면 (0, 0)");
    assert_eq!(buy_within_budget([2_000, 3_000, 5_000, 1, 1, 1], 10_000), (3, 10_000), "buy_within_budget: 예산과 정확히 같으면 담을 수 있습니다");
    println!("✅ 모든 테스트 통과!");
}
