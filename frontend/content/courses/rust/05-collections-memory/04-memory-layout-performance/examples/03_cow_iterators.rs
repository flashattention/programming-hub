// Cow 로 빌림과 소유를 필요할 때만 선택하고, 이터레이터의 제로 코스트 추상화를 확인합니다.
// 실행: rustc --edition 2024 examples/03_cow_iterators.rs && ./03_cow_iterators

use std::borrow::Cow;
use std::hint::black_box;

// 변경이 필요 없으면 입력을 빌리고, 필요할 때만 새 String 을 만듭니다.
fn normalize(input: &str) -> Cow<'_, str> {
    let trimmed = input.trim();
    let needs_work = trimmed.chars().any(|c| c.is_uppercase())
        || trimmed.contains("  ")
        || trimmed.chars().any(|c| c.is_whitespace() && c != ' ');
    if !needs_work {
        return Cow::Borrowed(trimmed);
    }
    let mut out = String::with_capacity(trimmed.len());
    let mut last_space = false;
    for ch in trimmed.chars() {
        let ch = ch.to_lowercase().next().unwrap_or(ch);
        if ch == ' ' {
            if !last_space {
                out.push(' ');
            }
            last_space = true;
        } else {
            out.push(ch);
            last_space = false;
        }
    }
    Cow::Owned(out)
}

fn main() {
    // 1) 이미 정규화된 입력은 복사하지 않습니다.
    let a = normalize("order paid");
    let b = normalize("  Order   Paid  ");
    println!("1) 정규화된 입력: {:?} (borrowed={})", a, matches!(a, Cow::Borrowed(_)));
    println!("   바꿔야 하는 입력: {:?} (owned={})", b, matches!(b, Cow::Owned(_)));

    // 2) Cow 는 &str 처럼 쓸 수 있고, 필요하면 to_owned 로 소유합니다.
    println!("2) 길이={}, 첫 단어={:?}", b.len(), b.split(' ').next());

    // 3) 이터레이터 체인과 인덱스 루프는 같은 결과를 냅니다.
    //    제로 코스트 추상화는 "고수준 코드가 저수준 코드와 같은 기계어로 컴파일된다"는 뜻입니다.
    let values: Vec<u64> = (0..100_000).collect();
    let mut sum_loop = 0u64;
    for v in &values {
        sum_loop += *v;
    }
    let sum_iter: u64 = values.iter().sum();
    let sum_chain: u64 = values
        .iter()
        .copied()
        .filter(|v| v % 2 == 0)
        .map(|v| v / 2)
        .sum();
    // black_box 는 컴파일러가 계산을 미리 해 버리지 않게 막는 도구입니다(벤치마크에서 사용).
    println!(
        "3) loop={}, iter={}, chain={} (마지막은 다른 계산)",
        black_box(sum_loop),
        black_box(sum_iter),
        black_box(sum_chain)
    );

    // 4) 같은 데이터라도 배치가 다르면 캐시 효율이 달라집니다.
    //    Vec<Struct> 는 원소가 연속, Vec<Box<Struct>> 는 포인터를 따라가야 합니다.
    #[derive(Clone)]
    struct Row { id: u32, amount: u32 }
    let contiguous: Vec<Row> = (0..1_000).map(|i| Row { id: i, amount: i * 2 }).collect();
    let boxed: Vec<Box<Row>> = contiguous.iter().cloned().map(Box::new).collect();
    let sum_contiguous: u32 = contiguous.iter().map(|r| r.amount).sum();
    let sum_boxed: u32 = boxed.iter().map(|r| r.amount).sum();
    println!("4) 합계 동일={} (연속 배치가 캐시에 유리)", sum_contiguous == sum_boxed);
}
