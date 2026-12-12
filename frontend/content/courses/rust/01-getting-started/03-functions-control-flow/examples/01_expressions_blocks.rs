// 표현식 지향(expression-oriented) 문법: if, 블록, 함수 반환값
// 배송비 계산 규칙을 여러 방식으로 써 봅니다.

// 매개변수에는 타입을 반드시 적고, 반환 타입은 -> 뒤에 씁니다.
// 마지막 표현식(세미콜론 없음)이 함수의 반환값입니다.
fn shipping_fee(order_total: u32, is_member: bool) -> u32 {
    if is_member || order_total >= 50_000 {
        0
    } else {
        3_000
    }
}

// 중간에 빠져나갈 때는 return 을 씁니다(조기 반환, early return).
fn validate_quantity(qty: u32) -> u32 {
    if qty == 0 {
        return 1; // 0 개 주문은 1 개로 보정
    }
    if qty > 99 {
        return 99;
    }
    qty
}

// 반환값이 없는 함수의 반환 타입은 () (유닛)이며 보통 생략합니다.
fn log_order(id: u32, total: u32) {
    println!("[order] #{id} total={total}");
}

fn main() {
    // if 는 값을 만드는 표현식이라 let 오른쪽에 바로 쓸 수 있습니다(삼항 연산자 대신).
    let total = 42_000;
    let fee = if total >= 50_000 { 0 } else { 3_000 };
    println!("배송비: {fee}");
    println!("함수로 계산: {}, 회원: {}", shipping_fee(total, false), shipping_fee(total, true));

    // 블록 { } 도 표현식입니다. 마지막 줄의 값이 블록의 값이 됩니다.
    let grade = {
        let points = total / 1_000; // 블록 안에서만 쓰는 임시 변수
        if points >= 100 {
            "GOLD"
        } else if points >= 30 {
            "SILVER"
        } else {
            "BASIC"
        }
    };
    println!("등급: {grade}");

    println!("수량 보정: {} {} {}", validate_quantity(0), validate_quantity(5), validate_quantity(500));

    // 반환값이 없는 함수를 변수에 받으면 () 가 들어 있습니다.
    let nothing = log_order(1042, 42_000);
    println!("log_order 의 반환값: {:?}", nothing);
}
