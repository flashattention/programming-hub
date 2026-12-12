// 정수 오버플로(overflow)와 이를 다루는 메서드들
// 실행 환경은 디버그 빌드라서 오버플로가 나면 패닉(panic)으로 프로그램이 멈춥니다.
// 그래서 이 예제는 패닉 대신 "의도를 드러내는" 메서드들을 보여 줍니다.

use std::hint::black_box;

fn main() {
    let stock: u8 = 250; // u8 은 0..=255
    let incoming: u8 = black_box(10); // black_box: 컴파일러가 값을 미리 계산하지 못하게 막음

    // checked_*: 넘치면 None, 아니면 Some(값)
    println!("checked_add    : {:?}", stock.checked_add(incoming));
    println!("checked_add(5) : {:?}", stock.checked_add(5));

    // saturating_*: 최댓값/최솟값에서 멈춤 (재고가 음수가 될 수 없는 상황 등)
    println!("saturating_add : {}", stock.saturating_add(incoming));
    let left: u32 = 3;
    println!("3 - 5 (sat)    : {}", left.saturating_sub(5));

    // wrapping_*: 일부러 한 바퀴 도는 계산 (해시, 체크섬, 링 버퍼 인덱스 등)
    println!("wrapping_add   : {}", stock.wrapping_add(incoming)); // 260 - 256 = 4

    // overflowing_*: (결과, 넘쳤는지) 튜플
    println!("overflowing_add: {:?}", stock.overflowing_add(incoming));

    // 큰 타입으로 바꿔 계산하는 것이 가장 흔한 해결책입니다.
    let total = stock as u32 + incoming as u32;
    println!("u32 로 계산     : {total}");

    // as 변환의 함정: 큰 타입 → 작은 타입은 조용히 잘립니다(패닉 없음).
    let big: i32 = 300;
    println!("300 as u8      : {}", big as u8); // 44
    println!("-1 as u8       : {}", -1i32 as u8); // 255
    println!("3.99 as i32    : {}", 3.99f64 as i32); // 3 (버림)

    // 안전한 변환은 try_from 으로: 실패하면 Err
    println!("u8::try_from(300): {:?}", u8::try_from(big).is_err());

    // 실수는 오버플로 대신 무한대/NaN 이 됩니다. 돈 계산에 f64 를 쓰지 않는 이유 중 하나.
    println!("0.1 + 0.2      : {}", 0.1 + 0.2);
    println!("f64 1e308*10   : {}", 1e308_f64 * black_box(10.0));

    // 튜플과 배열
    let order = ("ORD-7", 3_u32, 15_000_u32); // 서로 다른 타입을 묶음
    let (id, qty, price) = order; // 구조 분해(destructuring)
    println!("{id}: {qty}개 x {price}원, 첫 필드 = {}", order.0);
    let daily_sales = [120, 98, 143, 110, 87, 160, 132]; // [i32; 7] 같은 타입·고정 길이
    println!("월요일 {} / 일요일 {} / 길이 {}", daily_sales[0], daily_sales[6], daily_sales.len());
    let zeros = [0u8; 4]; // [값; 개수]
    println!("{:?}", zeros);
}
