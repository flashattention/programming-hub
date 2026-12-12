// 정답: 로그 정규화와 배치 집계 — Cow 와 할당 줄이기
//
// 로그 처리 파이프라인에서 불필요한 복사를 없애는 함수들을 완성하세요.
// 지금은 항상 소유 문자열을 만들거나 빈 값을 돌려주어 채점에서 실패합니다.
// 함수 시그니처는 바꾸지 마세요.
//
// 1. normalize(input) -> Cow<'_, str>
//    - 앞뒤 공백을 제거합니다.
//    - 이미 소문자이고 연속 공백이 없으면 Cow::Borrowed 로 빌려 돌려줍니다.
//    - 아니면 소문자로 바꾸고 연속 공백을 하나로 합친 Cow::Owned 를 돌려줍니다.
//    - 탭·줄바꿈도 공백으로 취급합니다.
// 2. tag_refs(line) -> Vec<&str>
//    - "tags:" 뒤의 쉼표 구분 태그를 trim 해서 빌린 슬라이스로 돌려줍니다. 빈 태그는 버립니다.
//    - 태그 문자열을 복사하지 마세요(Vec 자체의 할당만 허용).
// 3. group_counts(records, expected) -> HashMap<&str, usize>
//    - 레코드 문자열별 등장 횟수를 셉니다. HashMap::with_capacity(expected) 를 사용하세요.
// 4. encode_ids(ids) -> String
//    - 쉼표로 구분한 문자열을 만듭니다. with_capacity 로 한 번만 할당하고 write! 로 채우세요.
// 5. reset_with(buffer, text)
//    - buffer 를 비우고 text 를 채웁니다. 기존 용량을 유지하고 새 할당이 없어야 합니다.
//    - buffer.clear() 와 push_str 를 사용하세요.

use std::borrow::Cow;
use std::collections::HashMap;
use std::fmt::Write;

fn normalize(input: &str) -> Cow<'_, str> {
    let trimmed = input.trim();
    let needs_work = trimmed.chars().any(|c| c.is_uppercase())
        || trimmed.chars().any(|c| c.is_whitespace() && c != ' ')
        || trimmed.contains("  ");
    if !needs_work {
        return Cow::Borrowed(trimmed);
    }

    let mut out = String::with_capacity(trimmed.len());
    let mut last_space = false;
    for ch in trimmed.chars() {
        if ch.is_whitespace() {
            if !last_space {
                out.push(' ');
            }
            last_space = true;
        } else {
            for lower in ch.to_lowercase() {
                out.push(lower);
            }
            last_space = false;
        }
    }
    Cow::Owned(out)
}

fn tag_refs(line: &str) -> Vec<&str> {
    let Some((_, rest)) = line.split_once("tags:") else {
        return Vec::new();
    };
    rest.split(',').map(str::trim).filter(|tag| !tag.is_empty()).collect()
}

fn group_counts<'a>(records: &[&'a str], expected: usize) -> HashMap<&'a str, usize> {
    let mut counts = HashMap::with_capacity(expected);
    for record in records {
        *counts.entry(*record).or_insert(0) += 1;
    }
    counts
}

fn encode_ids(ids: &[u32]) -> String {
    let mut out = String::with_capacity(ids.len() * 8);
    for (i, id) in ids.iter().enumerate() {
        if i > 0 {
            out.push(',');
        }
        write!(&mut out, "{id}").unwrap();
    }
    out
}

fn reset_with(buffer: &mut String, text: &str) {
    buffer.clear();
    buffer.push_str(text);
}

fn main() {
    // ---- 자가 채점
    // 1. normalize
    let borrowed = normalize("  order paid  ");
    assert_eq!(borrowed.as_ref(), "order paid", "normalize: 앞뒤 공백을 제거해야 합니다");
    assert!(matches!(borrowed, Cow::Borrowed(_)), "normalize: 이미 정규화된 입력은 빌려야 합니다");
    let owned = normalize("  Order   Paid  ");
    assert_eq!(owned.as_ref(), "order paid", "normalize: 소문자로 바꾸고 연속 공백을 합쳐야 합니다");
    assert!(matches!(owned, Cow::Owned(_)), "normalize: 변경이 필요하면 소유 문자열을 만들어야 합니다");
    assert_eq!(normalize("A\tB\nC").as_ref(), "a b c", "normalize: 탭·줄바꿈도 공백으로 처리하세요");
    assert_eq!(normalize("").as_ref(), "", "normalize: 빈 문자열은 빈 빌림입니다");
    assert_eq!(normalize("한글  주문").as_ref(), "한글 주문", "normalize: 한글도 연속 공백을 합칩니다");

    // 2. tag_refs
    let line = "order-77 tags: fast, fragile , ,  ";
    assert_eq!(tag_refs(line), vec!["fast", "fragile"], "tag_refs: trim 후 빈 태그를 버려야 합니다");
    assert!(tag_refs("order-78").is_empty(), "tag_refs: tags: 가 없으면 빈 Vec");
    let trimmed = tag_refs(line);
    assert!(
        line[line.find("fast").unwrap()..].starts_with(trimmed[0]),
        "tag_refs: 태그는 원본 문자열을 빌려야 합니다(복사 금지)"
    );

    // 3. group_counts
    let records = ["/orders", "/payments", "/orders", "/health", "/orders", "/health"];
    let counts = group_counts(&records, 4);
    assert_eq!(counts.get("/orders"), Some(&3), "group_counts: /orders 는 3회입니다");
    assert_eq!(counts.get("/health"), Some(&2), "group_counts: /health 는 2회입니다");
    assert_eq!(counts.get("/payments"), Some(&1), "group_counts: /payments 는 1회입니다");
    assert!(counts.capacity() >= 4, "group_counts: with_capacity(expected) 로 버킷을 미리 잡으세요");
    assert!(group_counts(&[], 0).is_empty(), "group_counts: 빈 입력은 빈 맵");

    // 4. encode_ids
    assert_eq!(encode_ids(&[1, 22, 333]), "1,22,333", "encode_ids: 쉼표 구분 형식이 틀렸습니다");
    assert_eq!(encode_ids(&[]), "", "encode_ids: 빈 입력은 빈 문자열");
    let before = allocs();
    let encoded = encode_ids(&[10, 20, 30, 40]);
    let used = allocs() - before;
    assert_eq!(encoded, "10,20,30,40", "encode_ids: 결과가 틀렸습니다");
    assert!(used <= 1, "encode_ids: 할당이 {used}회 일어났습니다. with_capacity 로 한 번만 할당하세요");

    // 5. reset_with
    let mut buffer = String::with_capacity(64);
    buffer.push_str("이전 배치 데이터");
    let capacity = buffer.capacity();
    let before = allocs();
    reset_with(&mut buffer, "새 배치");
    let used = allocs() - before;
    assert_eq!(buffer, "새 배치", "reset_with: 내용이 바뀌지 않았습니다");
    assert_eq!(buffer.capacity(), capacity, "reset_with: 기존 용량을 유지해야 합니다");
    assert_eq!(used, 0, "reset_with: 할당이 {used}회 일어났습니다. clear + push_str 로 재사용하세요");

    println!("✅ 모든 테스트 통과!");
}

// ---- 할당 계측기 (수정하지 마세요) ----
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
