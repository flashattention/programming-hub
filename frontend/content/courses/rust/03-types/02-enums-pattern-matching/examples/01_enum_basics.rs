// 데이터를 담는 enum 과 match: 변형마다 다른 필드를 갖는 주문 이벤트
// match 가 모든 변형을 다루도록 강제하는 효과와, 참조로 매칭해 이동을 피하는 법을 봅니다.

#[derive(Debug, Clone, PartialEq)]
enum PaymentMethod {
    Card { last4: String },
    BankTransfer { bank: String },
    Points(u32),
}

#[derive(Debug, Clone, PartialEq)]
enum OrderEvent {
    Placed { id: u64, total: u32 },
    Paid { id: u64, method: PaymentMethod },
    Shipped { id: u64, carrier: String },
    Cancelled { id: u64, reason: String },
}

// match 는 표현식이므로 arm 의 값이 함수의 반환값이 됩니다.
fn describe(event: &OrderEvent) -> String {
    match event {
        OrderEvent::Placed { id, total } => format!("주문 {id} 접수: {total}원"),
        OrderEvent::Paid { id, method } => match method {
            PaymentMethod::Card { last4 } => format!("주문 {id} 카드 결제 (끝자리 {last4})"),
            PaymentMethod::BankTransfer { bank } => format!("주문 {id} {bank} 이체"),
            PaymentMethod::Points(points) => format!("주문 {id} 포인트 {points}P 결제"),
        },
        OrderEvent::Shipped { id, carrier } => format!("주문 {id} {carrier} 배송 시작"),
        OrderEvent::Cancelled { id, reason } => format!("주문 {id} 취소: {reason}"),
    }
}

fn event_id(event: &OrderEvent) -> u64 {
    match event {
        OrderEvent::Placed { id, .. }
        | OrderEvent::Paid { id, .. }
        | OrderEvent::Shipped { id, .. }
        | OrderEvent::Cancelled { id, .. } => *id,
    }
}

fn main() {
    let events = vec![
        OrderEvent::Placed { id: 1, total: 39_000 },
        OrderEvent::Paid {
            id: 1,
            method: PaymentMethod::Card { last4: String::from("4242") },
        },
        OrderEvent::Shipped { id: 1, carrier: String::from("한빛택배") },
        OrderEvent::Cancelled { id: 2, reason: String::from("고객 요청") },
    ];

    // 1) 참조로 매칭하면 events 를 계속 쓸 수 있습니다.
    for event in &events {
        println!("1) [{}] {}", event_id(event), describe(event));
    }
    println!("   이벤트 수: {}", events.len());

    // 2) 중첩된 enum 도 한 번에 매칭할 수 있습니다.
    for event in &events {
        match event {
            OrderEvent::Paid { id, method: PaymentMethod::Points(points) } => {
                println!("2) 주문 {id}: 포인트 {points}P 사용");
            }
            OrderEvent::Paid { id, .. } => println!("2) 주문 {id}: 포인트 외 결제"),
            _ => {}
        }
    }

    // 3) Option 도 enum 이므로 match 로 꺼냅니다.
    let maybe_event: Option<&OrderEvent> = events.iter().find(|e| event_id(e) == 2);
    match maybe_event {
        Some(OrderEvent::Cancelled { reason, .. }) => println!("3) 취소 사유: {reason}"),
        Some(other) => println!("3) 다른 이벤트: {other:?}"),
        None => println!("3) 해당 주문 없음"),
    }

    // 4) 값으로 매칭하면 이벤트를 소비합니다. 아래에서 event 를 다시 쓰지 않습니다.
    let owned = OrderEvent::Shipped { id: 9, carrier: String::from("빠른배송") };
    match owned {
        OrderEvent::Shipped { carrier, .. } => println!("4) 소비된 이벤트의 운송사: {carrier}"),
        _ => println!("4) 다른 이벤트"),
    }

    // 5) if let 은 한 가지 모양만 처리합니다.
    if let OrderEvent::Placed { total, .. } = &events[0] {
        println!("5) 첫 이벤트 총액: {total}");
    }
}
