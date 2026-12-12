// 이동(move)은 무엇을 복사하고 무엇을 복사하지 않는가?
// 힙 데이터의 주소(as_ptr)를 찍어 보면, 이동 전후로 주소가 그대로라는 것을 확인할 수 있습니다.

// 구조체(struct)는 여러 값을 이름 붙은 필드로 묶는 타입입니다. 자세한 문법은 3모듈에서 배웁니다.
#[derive(Debug)]
struct Order {
    id: u32,
    customer: String,
    items: Vec<String>,
}

// 주문을 "소비"하는 함수: 소유권을 받아 가고 돌려주지 않습니다.
fn archive(order: Order) {
    println!("  archive(): 주문 #{} 보관 — customer 힙 주소 {:p}", order.id, order.customer.as_ptr());
} // order 가 여기서 해제됩니다(drop).

// 소유권을 받아 고친 뒤 돌려주는 함수
fn add_item(mut order: Order, item: String) -> Order {
    order.items.push(item); // item 의 소유권이 order.items 안으로 이동
    order
}

fn main() {
    // 1) Vec 이동: 스택의 (ptr, len, cap) 24바이트만 복사되고 힙 버퍼는 그대로입니다.
    let queue = vec![String::from("order-1"), String::from("order-2"), String::from("order-3")];
    let heap_before = queue.as_ptr();
    let moved = queue; // 이동. queue 는 이제 사용할 수 없습니다.
    println!("1) Vec 이동 전후 힙 주소가 같은가? {}", heap_before == moved.as_ptr());
    println!("   원소가 3개든 300만 개든 이동 비용은 {}바이트 복사", size_of::<Vec<String>>());

    // 2) 구조체 이동: 필드마다 (ptr, len, cap) 만 복사됩니다.
    let order = Order {
        id: 1042,
        customer: String::from("kim@example.com"),
        items: vec![String::from("키보드")],
    };
    println!("2) Order 의 스택 크기: {}바이트 (u32 + String + Vec, 정렬 포함)", size_of::<Order>());
    let customer_ptr = order.customer.as_ptr();

    // 3) 함수에 넘겼다가 돌려받기: 힙 주소가 끝까지 같습니다 = 힙 복사 0회.
    let item = String::from("마우스");
    let item_ptr = item.as_ptr();
    let order = add_item(order, item);
    println!("3) add_item 후 customer 힙 주소 동일? {}", order.customer.as_ptr() == customer_ptr);
    println!("   push 된 item 의 힙 주소 동일? {}", order.items[1].as_ptr() == item_ptr);

    // 4) 부분 이동(partial move): 필드 하나만 꺼내 갈 수 있습니다.
    //    이후 order 전체는 쓸 수 없지만, 아직 이동하지 않은 필드는 쓸 수 있습니다.
    let customer = order.customer;
    println!("4) 꺼낸 customer = {customer}, 남은 필드 id = {}, items = {:?}", order.id, order.items);
    // println!("{order:?}"); // 주석을 풀면 E0382: borrow of partially moved value

    // 5) 소비하는 함수: 넘긴 뒤에는 원래 변수를 쓸 수 없습니다.
    let done = Order { id: 7, customer: String::from("lee@example.com"), items: vec![] };
    println!("5) main 에서 본 customer 힙 주소 {:p}", done.customer.as_ptr());
    archive(done);
    println!("   archive 안에서도 같은 주소 → 이동은 힙을 건드리지 않습니다");
}
