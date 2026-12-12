// 할당 횟수 세기: 커스텀 GlobalAlloc 으로 힙 사용을 계측합니다.
// "빠르게 보이는 코드"가 얼마나 많은 할당을 만드는지 직접 확인합니다.

use std::alloc::{GlobalAlloc, Layout, System};
use std::fmt::Write;
use std::sync::atomic::{AtomicUsize, Ordering};

struct Counting;

static ALLOCS: AtomicUsize = AtomicUsize::new(0);
static BYTES: AtomicUsize = AtomicUsize::new(0);

unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        ALLOCS.fetch_add(1, Ordering::Relaxed);
        BYTES.fetch_add(layout.size(), Ordering::Relaxed);
        unsafe { System.alloc(layout) }
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        unsafe { System.dealloc(ptr, layout) }
    }

    unsafe fn realloc(&self, ptr: *mut u8, layout: Layout, new_size: usize) -> *mut u8 {
        ALLOCS.fetch_add(1, Ordering::Relaxed);
        BYTES.fetch_add(new_size, Ordering::Relaxed);
        unsafe { System.realloc(ptr, layout, new_size) }
    }
}

#[global_allocator]
static GLOBAL: Counting = Counting;

fn reset() {
    ALLOCS.store(0, Ordering::Relaxed);
    BYTES.store(0, Ordering::Relaxed);
}

fn measure<T>(f: impl FnOnce() -> T) -> (T, usize, usize) {
    reset();
    let value = f();
    (value, ALLOCS.load(Ordering::Relaxed), BYTES.load(Ordering::Relaxed))
}

fn naive_join(n: u32) -> String {
    let mut out = String::new();
    for i in 0..n {
        out.push_str(&i.to_string());
    }
    out
}

fn fast_join(n: u32) -> String {
    // 각 숫자는 최대 4자리라고 가정하고 한 번에 필요한 만큼 확보합니다.
    let mut out = String::with_capacity(n as usize * 4);
    for i in 0..n {
        write!(&mut out, "{i}").expect("String 쓰기는 실패하지 않습니다");
    }
    out
}

fn main() {
    // 1) 문자열 연결: 반복문 안의 to_string 이 매번 할당합니다.
    let (naive, naive_allocs, naive_bytes) = measure(|| naive_join(1_000));
    let (fast, fast_allocs, fast_bytes) = measure(|| fast_join(1_000));
    assert_eq!(naive, fast, "두 구현의 결과는 같아야 합니다");
    println!(
        "1) naive: {}회 / {}B, fast: {}회 / {}B",
        naive_allocs, naive_bytes, fast_allocs, fast_bytes
    );
    assert!(
        fast_allocs <= 1,
        "with_capacity + write! 는 한 번만 할당해야 합니다 (실제 {fast_allocs}회)"
    );

    // 2) Vec 성장: push 마다 용량이 부족하면 재할당이 일어납니다.
    let (_, vec_allocs, _) = measure(|| {
        let mut values = Vec::new();
        for i in 0..1_024 {
            values.push(i);
        }
        values
    });
    let (_, reserved_allocs, _) = measure(|| {
        let mut values = Vec::with_capacity(1_024);
        for i in 0..1_024 {
            values.push(i);
        }
        values
    });
    println!("2) Vec push: {}회, with_capacity: {}회", vec_allocs, reserved_allocs);
    assert_eq!(reserved_allocs, 1, "with_capacity 는 정확히 한 번 할당합니다");
    assert!(
        vec_allocs > 4,
        "용량 예약 없는 push 는 여러 번 재할당합니다 (실제 {vec_allocs}회)"
    );

    // 3) clone 은 깊은 복사와 할당을 동반합니다.
    let source: Vec<String> = (0..100).map(|i| i.to_string()).collect();
    let (_, clone_allocs, clone_bytes) = measure(|| source.clone());
    println!("3) Vec<String> clone: {}회 / {}B", clone_allocs, clone_bytes);
    assert!(
        clone_allocs >= 100,
        "String 100개를 clone 하면 문자열마다 할당이 생깁니다"
    );

    // 4) 작은 Vec 은 스택이 아니라 힙을 씁니다. 빈 Vec 은 할당하지 않습니다.
    let (_, empty_allocs, _) = measure(Vec::<u8>::new);
    println!("4) 빈 Vec: {}회", empty_allocs);
    assert_eq!(empty_allocs, 0, "Vec::new 는 할당하지 않습니다");
}
