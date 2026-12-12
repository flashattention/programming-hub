// clone 은 얼마나 비쌀까? 힙 할당 횟수를 직접 세어 봅니다.
// 아래 CountingAlloc 은 "할당 계측기"입니다. 프로그램의 모든 힙 할당을 가로채 횟수를 셉니다.
// unsafe 와 전역 할당자는 5모듈에서 배웁니다. 지금은 allocs() 가 "지금까지의 할당 횟수"라는 것만 알면 됩니다.
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicUsize, Ordering};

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

// Copy 가 될 수 있는 타입: 힙 자원을 갖지 않는 작은 값
#[derive(Debug, Clone, Copy, PartialEq)]
struct Money {
    won: u64,
}

#[derive(Debug, Clone)]
struct Order {
    id: u32,
    customer: String,
    items: Vec<String>,
}

fn make_orders(n: u32) -> Vec<Order> {
    (0..n)
        .map(|i| Order {
            id: i,
            customer: format!("customer-{i}"),
            items: vec![String::from("키보드"), String::from("마우스")],
        })
        .collect()
}

fn main() {
    let orders = make_orders(1_000);

    // 1) 이동: 할당 0회
    let before = allocs();
    let moved = orders;
    println!("1) Vec<Order> 1,000건 이동   → 힙 할당 {}회", allocs() - before);

    // 2) clone: Vec 버퍼 1 + 주문마다 (customer 1 + items Vec 1 + 상품 String 2) = 1 + 1,000 × 4
    let before = allocs();
    let copy = moved.clone();
    println!("2) Vec<Order> 1,000건 clone  → 힙 할당 {}회", allocs() - before);

    // 3) 루프 안의 clone: "일단 컴파일되게" 붙인 clone 이 가장 흔한 낭비입니다.
    let before = allocs();
    let mut total_items = 0;
    for o in moved.clone() {
        // ← 읽기만 하는데 통째로 clone
        total_items += o.items.len();
    }
    println!("3) 읽기만 하는 루프에 clone  → 힙 할당 {}회 (상품 {total_items}개)", allocs() - before);

    let before = allocs();
    let mut total_items = 0;
    for o in &moved {
        // ← 빌려서 읽기(다음 강의 주제)
        total_items += o.items.len();
    }
    println!("   같은 루프를 &moved 로     → 힙 할당 {}회 (상품 {total_items}개)", allocs() - before);

    // 4) Copy 타입: 대입해도 원본이 살아 있고, 할당이 없습니다.
    let before = allocs();
    let price = Money { won: 39_000 };
    let discounted = Money { won: price.won * 9 / 10 };
    let backup = price; // 비트 단위 복사
    println!("4) Copy 타입 Money: price={price:?}, backup={backup:?}, 할인가={discounted:?}, 할당 {}회", allocs() - before);

    // 5) Copy 의 비용은 크기에 비례합니다. [u8; 4096] 도 Copy 지만 대입마다 4KB 를 복사합니다.
    let page = [0u8; 4096];
    let page2 = page;
    println!("5) [u8; 4096] 도 Copy: 대입 한 번에 {}바이트 복사 (첫 바이트 {})", size_of_val(&page2), page[0]);

    drop(copy);
}
