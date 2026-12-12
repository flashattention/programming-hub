// 실습: 빌려서 다루는 재고 관리 함수
//
// 창고 재고(Vec<Item>)를 다루는 다섯 함수를 완성하세요. 매개변수는 모두 참조(&, &mut)입니다.
// 지금 코드는 빌림 오류를 피하려고 clone 을 남발하거나 아직 구현되지 않아서 채점에서 실패합니다.
// 채점은 결과 값과 함께 힙 할당 횟수(allocs())와 "반환한 참조가 원본 원소를 가리키는가"를 검사합니다.
// 함수 시그니처는 바꾸지 마세요.
//
// 1. inventory_value(items) -> u64 : 재고 가치 합계 Σ(stock × price). 할당 0회.
// 2. cheapest_in_stock(items) -> Option<&Item> : 재고가 1개 이상인 상품 중 가장 싼 것(같으면 앞의 것)을
//    가리키는 참조. 없으면 None. 복사본이 아니라 items 안의 원소를 가리켜야 합니다.
// 3. restock(items, threshold, amount) -> Vec<String> : stock < threshold 인 상품의 stock 을 amount 만큼 늘리고,
//    늘린 상품의 sku 를 순서대로 돌려줍니다. 재고 전체를 clone 하지 마세요(반환할 sku 사본만 허용).
// 4. transfer(items, from, to, qty) -> bool : items[from] 의 재고 qty 개를 items[to] 로 옮깁니다.
//    재고가 모자라거나 from == to 이면 아무것도 바꾸지 않고 false. 할당 0회.
//    힌트: 두 칸을 동시에 &mut 로 잡으면 E0499. 한 번에 한 칸씩 인덱스로 고치세요.
// 5. drain_backorders(backorders) -> Vec<String> : 대기 주문 목록을 통째로 꺼내 돌려주고, 원래 자리는 빈 Vec 으로.
//    할당 0회. 힌트: &mut 뒤에서 값을 꺼내 오는 std::mem::take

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
struct Item {
    sku: String,
    stock: u32,
    price: u32,
}

fn inventory_value(items: &Vec<Item>) -> u64 {
    // TODO: 빌린 채로 읽기만 하세요. 지금은 재고 전체를 복사합니다.
    let copy = items.clone();
    let mut sum = 0u64;
    for it in copy {
        sum += it.stock as u64 * it.price as u64;
    }
    sum
}

fn cheapest_in_stock(items: &Vec<Item>) -> Option<&Item> {
    // TODO: 재고 있는 상품 중 가장 싼 원소를 가리키는 참조를 돌려주세요
    None
}

fn restock(items: &mut Vec<Item>, threshold: u32, amount: u32) -> Vec<String> {
    // TODO: 스냅숏 없이 &mut 로 순회하며 그 자리에서 고치세요
    // (items 를 빌려 순회하면서 items[i] 를 고치면 E0502 가 나서, 통째로 복사해 두고 돈 코드입니다)
    let snapshot = items.clone();
    let mut restocked = Vec::new();
    for i in 0..snapshot.len() {
        if snapshot[i].stock < threshold {
            let mut updated = snapshot[i].clone();
            updated.stock += amount;
            items[i] = updated;
            restocked.push(snapshot[i].sku.clone());
        }
    }
    restocked
}

fn transfer(items: &mut Vec<Item>, from: usize, to: usize, qty: u32) -> bool {
    if from == to || items[from].stock < qty {
        return false;
    }
    // TODO: clone 없이 인덱스로 stock 만 고치세요
    let mut a = items[from].clone();
    let mut b = items[to].clone();
    a.stock -= qty;
    b.stock += qty;
    items[from] = a;
    items[to] = b;
    true
}

fn drain_backorders(backorders: &mut Vec<String>) -> Vec<String> {
    // TODO: 복사하지 말고 원래 Vec 을 꺼내 오세요
    let out = backorders.clone();
    backorders.clear();
    out
}

fn warehouse() -> Vec<Item> {
    let mut v = Vec::new();
    for (sku, stock, price) in [("KB-01", 12, 39_000), ("MS-02", 0, 15_000), ("HB-03", 3, 22_000), ("CB-04", 40, 5_000), ("MN-05", 2, 5_000)] {
        v.push(Item { sku: String::from(sku), stock, price });
    }
    v
}

fn main() {
    // ---- 자가 채점
    // 1. inventory_value
    let items = warehouse();
    let before = allocs();
    let v = inventory_value(&items);
    let used = allocs() - before;
    assert_eq!(v, 12 * 39_000 + 3 * 22_000 + 40 * 5_000 + 2 * 5_000, "inventory_value: Σ(stock × price) 가 틀렸습니다");
    assert_eq!(used, 0, "inventory_value: 힙 할당이 {used}회 일어났습니다. 읽기만 하는 함수는 clone 없이 빌려서 도세요");
    assert_eq!(inventory_value(&Vec::new()), 0, "inventory_value: 빈 창고는 0");
    let big = vec![Item { sku: String::from("X"), stock: 100_000, price: 4_000_000 }];
    assert_eq!(inventory_value(&big), 400_000_000_000, "inventory_value: u32 곱셈은 넘칩니다. u64 로 바꿔서 곱하세요");

    // 2. cheapest_in_stock
    let items = warehouse();
    let c = cheapest_in_stock(&items);
    assert!(c.is_some(), "cheapest_in_stock: 재고 있는 상품이 있는데 None 을 돌려줬습니다");
    let c = c.unwrap();
    assert_eq!(c.sku, "CB-04", "cheapest_in_stock: 재고 있는 상품 중 가장 싼 것(같은 가격이면 앞의 것)이어야 합니다");
    assert!(std::ptr::eq(c, &items[3]), "cheapest_in_stock: items 안의 원소를 가리키는 참조여야 합니다");
    let none = vec![Item { sku: String::from("Z"), stock: 0, price: 1 }];
    assert!(cheapest_in_stock(&none).is_none(), "cheapest_in_stock: 재고 있는 상품이 없으면 None");
    let mut only_soldout_cheap = warehouse();
    only_soldout_cheap[3].stock = 0;
    let c2 = cheapest_in_stock(&only_soldout_cheap).map(|i| i.sku.as_str());
    assert_eq!(c2, Some("MN-05"), "cheapest_in_stock: 품절 상품(stock 0)은 건너뛰어야 합니다");

    // 3. restock
    let mut items = warehouse();
    let sku_ptr = items[1].sku.as_ptr();
    let before = allocs();
    let r = restock(&mut items, 5, 10);
    let used = allocs() - before;
    assert_eq!(r, vec!["MS-02", "HB-03", "MN-05"], "restock: 늘린 상품의 sku 를 순서대로 돌려주세요");
    let stocks: Vec<u32> = items.iter().map(|i| i.stock).collect();
    assert_eq!(stocks, vec![12, 10, 13, 40, 12], "restock: stock < threshold 인 상품만 amount 만큼 늘려야 합니다");
    assert!(used <= 3 + 2, "restock: 힙 할당이 {used}회 일어났습니다. 재고 전체를 clone 하지 말고 &mut 로 순회하세요 (sku 사본 3개 + 결과 Vec 만 허용)");
    assert_eq!(items[1].sku.as_ptr(), sku_ptr, "restock: 원소를 새 값으로 갈아 끼우지 말고 그 자리에서 stock 만 고치세요");
    assert!(restock(&mut items, 5, 10).is_empty(), "restock: 대상이 없으면 빈 Vec");

    // 4. transfer
    let mut items = warehouse();
    let before = allocs();
    let ok = transfer(&mut items, 0, 1, 5);
    let used = allocs() - before;
    assert!(ok, "transfer: 재고가 충분하면 true");
    assert_eq!((items[0].stock, items[1].stock), (7, 5), "transfer: from 에서 빼고 to 에 더하세요");
    assert_eq!(used, 0, "transfer: 힙 할당이 {used}회 일어났습니다. 원소를 clone 하지 말고 인덱스로 stock 만 고치세요");
    assert!(!transfer(&mut items, 2, 0, 4), "transfer: 재고가 모자라면 false");
    assert_eq!((items[2].stock, items[0].stock), (3, 7), "transfer: 실패하면 아무것도 바꾸지 마세요");
    assert!(!transfer(&mut items, 3, 3, 1), "transfer: from == to 이면 false");
    assert_eq!(items[3].stock, 40, "transfer: from == to 이면 재고가 그대로여야 합니다");
    assert!(transfer(&mut items, 4, 2, 2), "transfer: 재고 전부를 옮기는 것도 허용됩니다");
    assert_eq!((items[4].stock, items[2].stock), (0, 5), "transfer: 재고 전부를 옮긴 결과가 틀렸습니다");

    // 5. drain_backorders
    let mut backorders = vec![String::from("B-1"), String::from("B-2"), String::from("B-3")];
    let buf_ptr = backorders.as_ptr();
    let before = allocs();
    let drained = drain_backorders(&mut backorders);
    let used = allocs() - before;
    assert_eq!(drained, vec!["B-1", "B-2", "B-3"], "drain_backorders: 모든 대기 주문을 돌려줘야 합니다");
    assert!(backorders.is_empty(), "drain_backorders: 원래 목록은 비어 있어야 합니다");
    assert_eq!(used, 0, "drain_backorders: 힙 할당이 {used}회 일어났습니다. clone 대신 std::mem::take 로 꺼내세요");
    assert_eq!(drained.as_ptr(), buf_ptr, "drain_backorders: 원래 Vec 버퍼를 그대로 돌려줘야 합니다");
    backorders.push(String::from("B-4"));
    assert_eq!(drain_backorders(&mut backorders), vec!["B-4"], "drain_backorders: 비운 뒤 다시 쓸 수 있어야 합니다");

    println!("✅ 모든 테스트 통과!");
}
