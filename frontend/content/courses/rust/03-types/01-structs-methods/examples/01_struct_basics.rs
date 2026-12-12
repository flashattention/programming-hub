// 구조체의 기본: 이름 있는 필드, 갱신 문법, 필드 이동, 뉴타입, 유닛 구조체
// 실행하면 구조체가 메모리에서 어떻게 쓰이는지와 값이 언제 이동하는지 확인할 수 있습니다.

#[derive(Debug, Clone, PartialEq)]
struct Address {
    city: String,
    zip: String,
}

#[derive(Debug, Clone)]
struct Customer {
    id: u64,
    name: String,
    address: Address,
    vip: bool,
}

// 튜플 구조체(뉴타입): 필드 이름 대신 위치로 접근합니다.
// 내부 타입은 u64 지만 OrderId 와 CustomerId 는 서로 다른 타입입니다.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct OrderId(u64);

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct CustomerId(u64);

#[derive(Debug, Clone, Copy)]
struct Meters(f64);

// 유닛 구조체: 데이터 없이 타입 자체가 표식입니다. 크기는 0바이트입니다.
#[derive(Debug)]
struct AuditMark;

fn main() {
    // 1) 구조체 생성과 필드 초기화 축약
    let address = Address { city: String::from("서울"), zip: String::from("04524") };
    let name = String::from("김서연");
    let customer = Customer {
        id: 1001,
        name, // name: name 과 같으므로 줄여 씁니다.
        address: address.clone(),
        vip: false,
    };
    println!("1) 고객: {customer:?}");

    // 2) 구조체 갱신 문법. customer.clone() 의 남은 필드를 이동해 채웁니다.
    let vip = Customer { id: 1002, vip: true, ..customer.clone() };
    println!("2) VIP: {} / {}", vip.name, vip.address.city);

    // 3) 필드 단위 변경. 바인딩이 mut 여야 합니다.
    let mut editable = customer.clone();
    editable.address.city = String::from("부산");
    editable.vip = true;
    println!("3) 변경 후 주소: {:?}", editable.address);

    // 4) 뉴타입: 같은 u64 라도 서로 다른 타입입니다.
    let order = OrderId(9001);
    let customer_id = CustomerId(9001);
    println!("4) 주문 {:?}, 고객 {:?} — 같은 숫자, 다른 타입", order, customer_id);
    println!("   OrderId 크기 {}B (u64 와 같음)", std::mem::size_of::<OrderId>());

    // 5) 튜플 구조체 구조 분해
    let Meters(distance) = Meters(12.5);
    println!("5) 배송 거리 {distance}m, Meters 크기 {}B", std::mem::size_of::<Meters>());

    // 6) 유닛 구조체의 크기는 0입니다.
    let _mark = AuditMark;
    println!("6) AuditMark 크기 {}B", std::mem::size_of::<AuditMark>());

    // 7) 필드 일부만 이동할 수 있습니다. 이동한 필드는 새 값을 넣기 전까지 비어 있습니다.
    let mut moved = customer.clone();
    let city = moved.address.city; // String 이동
    moved.address.city = String::from("대구"); // 새 값 대입
    println!("7) 꺼낸 도시 {city}, 새 도시 {}", moved.address.city);

    println!("원본은 그대로: {} / {}", customer.name, customer.address.city);
}
