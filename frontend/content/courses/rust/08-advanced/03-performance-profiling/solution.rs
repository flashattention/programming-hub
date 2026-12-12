// 정답: 할당 예산을 지키며 CSV 렌더링 최적화하기

use std::alloc::{GlobalAlloc, Layout, System};
use std::fmt::Write;
use std::sync::atomic::{AtomicUsize, Ordering};

struct Counting;

static ALLOCS: AtomicUsize = AtomicUsize::new(0);

unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        ALLOCS.fetch_add(1, Ordering::Relaxed);
        unsafe { System.alloc(layout) }
    }

    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        unsafe { System.dealloc(ptr, layout) }
    }
}

#[global_allocator]
static GLOBAL: Counting = Counting;

fn reset() {
    ALLOCS.store(0, Ordering::Relaxed);
}

struct Row {
    sku: &'static str,
    qty: u32,
    cents: u64,
}

fn render(rows: &[Row]) -> String {
    // 한 행은 최대 32바이트라고 가정합니다. 부족하면 String 이 다시 할당합니다.
    let mut out = String::with_capacity(rows.len() * 32);
    for row in rows {
        write!(&mut out, "{},{},{}\n", row.sku, row.qty, row.cents)
            .expect("String 쓰기는 실패하지 않습니다");
    }
    out
}

fn main() {
    let rows = [
        Row {
            sku: "SKU-1",
            qty: 3,
            cents: 12_900,
        },
        Row {
            sku: "SKU-2",
            qty: 1,
            cents: 500,
        },
        Row {
            sku: "SKU-ALPHA-9",
            qty: 120,
            cents: 9_999_999,
        },
    ];
    let expected = "SKU-1,3,12900\nSKU-2,1,500\nSKU-ALPHA-9,120,9999999\n";

    // ---- 자가 채점
    assert_eq!(render(&rows), expected, "render: 출력 형식이 달라졌습니다");

    reset();
    let out = render(&rows);
    let allocs = ALLOCS.load(Ordering::Relaxed);
    assert_eq!(out, expected, "render: 최적화 후에도 출력은 같아야 합니다");
    assert!(
        allocs <= 1,
        "render: 할당이 {allocs}회입니다. with_capacity + write! 로 1회 이하로 줄이세요"
    );

    reset();
    let empty = render(&[]);
    let empty_allocs = ALLOCS.load(Ordering::Relaxed);
    assert!(empty.is_empty(), "render: 빈 입력은 빈 문자열");
    assert_eq!(
        empty_allocs, 0,
        "render: 빈 입력은 할당하지 않아야 합니다 (현재 {empty_allocs}회)"
    );

    // 긴 입력에서도 예약이 충분한지 확인합니다.
    let many: Vec<Row> = (0..100)
        .map(|_| Row {
            sku: "SKU-X",
            qty: 1,
            cents: 1,
        })
        .collect();
    let mut many_expected = String::new();
    for _ in 0..100 {
        many_expected.push_str("SKU-X,1,1\n");
    }
    reset();
    let rendered = render(&many);
    let many_allocs = ALLOCS.load(Ordering::Relaxed);
    assert_eq!(rendered, many_expected, "render: 100행 출력");
    assert!(
        many_allocs <= 1,
        "render: 100행에서도 할당은 1회 이하여야 합니다 (현재 {many_allocs}회)"
    );

    println!("✅ 모든 테스트 통과!");
}
