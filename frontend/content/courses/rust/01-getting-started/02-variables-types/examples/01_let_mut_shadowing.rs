// let, mut, 섀도잉(shadowing), 타입 추론
// 재고 관리 화면을 흉내 내며 변수의 세 가지 쓰임을 비교합니다.

fn main() {
    // 1) let: 기본은 불변(immutable). 한 번 정하면 바꿀 수 없습니다.
    let sku = "MUG-001";
    let unit_price = 12_000; // 숫자 사이의 _ 는 읽기 쉽게 하는 구분자입니다.
    println!("상품 {sku}, 단가 {unit_price}원");

    // 2) let mut: 바뀌어야 하는 값에만 mut 를 붙입니다.
    let mut stock = 50;
    stock -= 3; // 주문 3개
    stock += 10; // 입고 10개
    println!("현재 재고: {stock}");

    // 3) 섀도잉: 같은 이름으로 새 변수를 선언합니다. 타입이 달라져도 됩니다.
    let quantity = "  7 "; // 사용자가 입력한 문자열
    let quantity = quantity.trim(); // 공백 제거 → 여전히 &str
    let quantity: u32 = quantity.parse().unwrap(); // 숫자로 변환 → u32
    println!("주문 수량(숫자): {}", quantity * 2);

    // 섀도잉은 블록 안에서만 유효할 수도 있습니다.
    let discount = 10;
    {
        let discount = discount * 2; // 이 블록 안에서만 20
        println!("블록 안 할인율: {discount}%");
    }
    println!("블록 밖 할인율: {discount}%"); // 다시 10

    // 4) 타입 추론: 컴파일러가 쓰임새를 보고 타입을 정합니다.
    let a = 42; // 아무 힌트가 없으면 i32
    let b = 3.5; // 실수는 기본 f64
    let c: u8 = 200; // 직접 적을 수도 있고
    let d = 7u64; // 리터럴 뒤에 접미사를 붙여도 됩니다
    println!("{a} {b} {c} {d}");
    println!(
        "크기(바이트): i32={}, f64={}, u8={}, u64={}, bool={}, char={}",
        size_of::<i32>(),
        size_of::<f64>(),
        size_of::<u8>(),
        size_of::<u64>(),
        size_of::<bool>(),
        size_of::<char>()
    );

    // 5) 상수: 이름은 대문자, 타입 표기 필수, 컴파일 시점에 정해지는 값.
    const MAX_ITEMS_PER_ORDER: u32 = 99;
    println!("주문당 최대 수량: {MAX_ITEMS_PER_ORDER}");
}
