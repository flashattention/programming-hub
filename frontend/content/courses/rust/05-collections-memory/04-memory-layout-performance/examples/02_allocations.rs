// 할당 횟수를 세어 with_capacity, clear 재사용, collect 의 예약을 비교합니다.
// 실행: rustc --edition 2024 examples/02_allocations.rs && ./02_allocations

use std::alloc::{GlobalAlloc, Layout, System};
use std::fmt::Write;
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

fn main() {
    // 1) 크기를 모르고 push 만 하면 재할당이 여러 번 일어납니다.
    let before = allocs();
    let mut grown = Vec::new();
    for i in 0..10_000u32 {
        grown.push(i);
    }
    let grown_allocs = allocs() - before;
    println!("1) 예약 없이 10,000 push: 할당 {grown_allocs}회, capacity={}", grown.capacity());

    // 2) with_capacity 로 정확히 잡으면 한 번만 할당합니다.
    let before = allocs();
    let mut reserved = Vec::with_capacity(10_000);
    for i in 0..10_000u32 {
        reserved.push(i);
    }
    let reserved_allocs = allocs() - before;
    println!("2) with_capacity(10,000): 할당 {reserved_allocs}회, capacity={}", reserved.capacity());

    // 3) clear 는 용량을 유지하므로 반복 배치에서 재할당이 없습니다.
    let mut buffer = String::with_capacity(1_024);
    buffer.push_str("첫 번째 배치");
    let capacity = buffer.capacity();
    let before = allocs();
    for i in 0..100 {
        buffer.clear();
        // write! 는 String 의 기존 버퍼에 직접 씁니다. format! 처럼 임시 String 을 만들지 않습니다.
        write!(&mut buffer, "배치-{i}").unwrap();
    }
    println!(
        "3) clear 재사용 100회: 추가 할당 {}회, capacity 유지={}",
        allocs() - before,
        buffer.capacity() == capacity
    );

    // 4) collect 는 size_hint 를 이용해 필요한 만큼 미리 예약합니다.
    let before = allocs();
    let doubled: Vec<u32> = (0..10_000u32).map(|x| x * 2).collect();
    println!("4) map+collect: 할당 {}회, len={}", allocs() - before, doubled.len());

    // 5) into_boxed_slice 는 남는 용량을 잘라냅니다.
    let mut v = Vec::with_capacity(1_000);
    v.extend(0..10u32);
    let boxed: Box<[u32]> = v.into_boxed_slice();
    println!("5) into_boxed_slice: len={}, 메모리상 크기={} bytes", boxed.len(), std::mem::size_of_val(&*boxed));
}
