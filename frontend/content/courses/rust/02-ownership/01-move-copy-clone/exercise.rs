// 실습: clone 없이 주문 배치 정리하기
//
// 아래 네 함수는 지금 "일단 컴파일되게" clone 을 남발해서 결과 값은 맞지만,
// 주문 1건마다 힙 할당이 여러 번 일어납니다. 채점은 결과 값뿐 아니라
//   - 힙 할당 횟수 (할당 계측기 allocs() 로 측정)
//   - 반환된 String 의 힙 주소가 입력과 같은지 (= 복사하지 않고 이동했는지)
// 를 검사합니다. 함수 시그니처는 바꾸지 말고, 본문에서 clone 을 없애 이동으로 바꾸세요.
//
// 1. split_paid(orders) -> (결제 완료 주문들, 미결제 주문들). 원래 순서를 유지합니다.
// 2. customers_of(orders) -> 주문들의 customer 를 순서대로 모은 Vec<String>.
// 3. add_item(order, item) -> item 을 items 끝에 추가한 주문.
// 4. merge_items(a, b) -> a 의 items 뒤에 b 의 items 를 이어 붙인 주문 (id·customer·paid 는 a 의 것).
//
// 힌트: for o in &orders 는 빌려서 도는 것이라 원소를 가져갈 수 없습니다. for o in orders 는 Vec 을 소비하며
//       원소의 소유권을 하나씩 넘겨줍니다. 매개변수는 mut 를 붙여 받을 수 있습니다.

use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicUsize, Ordering};

// ---- 할당 계측기 (수정하지 마세요) ----
struct CountingAlloc;
static ALLOCS: AtomicUsize = AtomicUsize::new(0);
unsafe impl GlobalAlloc for CountingAlloc {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        ALLOCS.fetch_add(1, Ordering::Relaxed);
        unsafe { System.alloc(layout) }
    }
    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        unsafe { System.dealloc(ptr, layout) }
    }
}
#[global_allocator]
static GLOBAL: CountingAlloc = CountingAlloc;
fn allocs() -> usize {
    ALLOCS.load(Ordering::Relaxed)
}
// ---------------------------------------

#[derive(Debug, Clone, PartialEq)]
struct Order {
    id: u32,
    customer: String,
    items: Vec<String>,
    paid: bool,
}

fn split_paid(orders: Vec<Order>) -> (Vec<Order>, Vec<Order>) {
    // TODO: clone 없이 주문을 이동시키세요
    let mut paid = Vec::new();
    let mut unpaid = Vec::new();
    for o in &orders {
        if o.paid {
            paid.push(o.clone());
        } else {
            unpaid.push(o.clone());
        }
    }
    (paid, unpaid)
}

fn customers_of(orders: Vec<Order>) -> Vec<String> {
    // TODO: customer 를 clone 하지 말고 꺼내 오세요
    let mut names = Vec::new();
    for o in &orders {
        names.push(o.customer.clone());
    }
    names
}

fn add_item(order: Order, item: String) -> Order {
    // TODO: 주문과 상품을 복사하지 말고 그대로 고쳐서 돌려주세요
    let mut updated = order.clone();
    updated.items.push(item.clone());
    updated
}

fn merge_items(a: Order, b: Order) -> Order {
    // TODO: a 를 복사하지 말고, b 의 items 를 소유권째 옮기세요
    let mut merged = a.clone();
    for item in &b.items {
        merged.items.push(item.clone());
    }
    merged
}

fn sample() -> Vec<Order> {
    let mut v = Vec::new();
    for (id, customer, paid) in [(1, "kim", true), (2, "lee", false), (3, "park", true), (4, "choi", false), (5, "jung", true), (6, "kang", true)] {
        v.push(Order {
            id,
            customer: format!("{customer}@example.com"),
            items: vec![format!("상품-{id}-A"), format!("상품-{id}-B")],
            paid,
        });
    }
    v
}

fn main() {
    // ---- 자가 채점
    // 1. split_paid
    let orders = sample();
    let ptrs: Vec<*const u8> = orders.iter().map(|o| o.customer.as_ptr()).collect();
    let before = allocs();
    let (paid, unpaid) = split_paid(orders);
    let used = allocs() - before;
    let ids = |v: &Vec<Order>| v.iter().map(|o| o.id).collect::<Vec<_>>();
    assert_eq!(ids(&paid), vec![1, 3, 5, 6], "split_paid: 결제 완료 주문을 원래 순서대로 모아야 합니다");
    assert_eq!(ids(&unpaid), vec![2, 4], "split_paid: 미결제 주문을 원래 순서대로 모아야 합니다");
    assert!(used <= 4, "split_paid: 힙 할당이 {used}회 일어났습니다. 주문을 clone 하지 말고 이동시키세요 (결과 Vec 버퍼용 4회까지만 허용)");
    assert_eq!(paid[0].customer.as_ptr(), ptrs[0], "split_paid: 반환된 주문의 customer 가 새로 복사된 문자열입니다. 원본을 그대로 옮기세요");
    assert_eq!(unpaid[1].customer.as_ptr(), ptrs[3], "split_paid: 반환된 주문의 customer 가 새로 복사된 문자열입니다");
    let (p, u) = split_paid(Vec::new());
    assert!(p.is_empty() && u.is_empty(), "split_paid: 빈 입력이면 둘 다 비어 있어야 합니다");

    // 2. customers_of
    let orders = sample();
    let ptrs: Vec<*const u8> = orders.iter().map(|o| o.customer.as_ptr()).collect();
    let before = allocs();
    let names = customers_of(orders);
    let used = allocs() - before;
    assert_eq!(names.len(), 6, "customers_of: 주문 수만큼 이름이 있어야 합니다");
    assert_eq!(names[0], "kim@example.com", "customers_of: 순서를 유지하세요");
    assert_eq!(names[5], "kang@example.com", "customers_of: 순서를 유지하세요");
    assert!(used <= 3, "customers_of: 힙 할당이 {used}회 일어났습니다. customer 를 clone 하지 말고 꺼내 오세요(부분 이동)");
    for (i, n) in names.iter().enumerate() {
        assert_eq!(n.as_ptr(), ptrs[i], "customers_of: {i}번째 이름이 복사본입니다. 원래 String 을 그대로 옮기세요");
    }

    // 3. add_item
    let order = sample().remove(1);
    let item = String::from("USB 허브");
    let (cust_ptr, item_ptr) = (order.customer.as_ptr(), item.as_ptr());
    let before = allocs();
    let order = add_item(order, item);
    let used = allocs() - before;
    assert_eq!(order.items, vec!["상품-2-A", "상품-2-B", "USB 허브"], "add_item: items 끝에 추가해야 합니다");
    assert_eq!((order.id, order.paid), (2, false), "add_item: 다른 필드는 그대로여야 합니다");
    assert!(used <= 1, "add_item: 힙 할당이 {used}회 일어났습니다. order 와 item 을 clone 하지 마세요 (items 용량 확장 1회만 허용)");
    assert_eq!(order.customer.as_ptr(), cust_ptr, "add_item: 주문을 통째로 복사했습니다. mut order 로 받아 그대로 고쳐서 돌려주세요");
    assert_eq!(order.items[2].as_ptr(), item_ptr, "add_item: item 을 복사했습니다. 받은 String 을 그대로 push 하세요");
    let twice = add_item(add_item(sample().remove(0), String::from("x")), String::from("y"));
    assert_eq!(twice.items.len(), 4, "add_item: 연달아 호출해도 동작해야 합니다");

    // 4. merge_items
    let mut v = sample();
    let b = v.remove(4);
    let a = v.remove(0);
    let (a_ptr, b_item_ptr) = (a.customer.as_ptr(), b.items[1].as_ptr());
    let before = allocs();
    let m = merge_items(a, b);
    let used = allocs() - before;
    assert_eq!(m.items, vec!["상품-1-A", "상품-1-B", "상품-5-A", "상품-5-B"], "merge_items: a 의 items 뒤에 b 의 items 를 이어야 합니다");
    assert_eq!((m.id, m.customer.as_str(), m.paid), (1, "kim@example.com", true), "merge_items: id·customer·paid 는 a 의 것이어야 합니다");
    assert!(used <= 2, "merge_items: 힙 할당이 {used}회 일어났습니다. a 를 clone 하지 말고, b 의 items 를 하나씩 이동시키세요");
    assert_eq!(m.customer.as_ptr(), a_ptr, "merge_items: a 를 복사했습니다. mut a 로 받아 그대로 고치세요");
    assert_eq!(m.items[3].as_ptr(), b_item_ptr, "merge_items: b 의 상품 문자열을 복사했습니다. for item in b.items 로 소유권째 옮기세요");

    println!("✅ 모든 테스트 통과!");
}
