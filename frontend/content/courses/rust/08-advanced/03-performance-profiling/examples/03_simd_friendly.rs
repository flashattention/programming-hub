// hub: release
// 벡터화 친화적인 루프 모양: 인덱스 순회, chunks_exact, 이터레이터 fold
// 컴파일러가 SIMD 로 바꿀 수 있는지는 타깃 CPU 와 최적화 수준에 따라 다릅니다.
// 여기서는 "같은 계산을 세 가지 모양으로 썼을 때의 경향"만 확인합니다.

use std::hint::black_box;
use std::time::{Duration, Instant};

fn sum_sq_index(data: &[u64]) -> u64 {
    let mut sum = 0u64;
    for index in 0..data.len() {
        let value = data[index];
        sum = sum.wrapping_add(value.wrapping_mul(value));
    }
    sum
}

fn sum_sq_chunks(data: &[u64]) -> u64 {
    let mut lanes = [0u64; 4];
    let mut chunks = data.chunks_exact(4);
    for chunk in &mut chunks {
        for (lane, value) in lanes.iter_mut().zip(chunk) {
            *lane = lane.wrapping_add(value.wrapping_mul(*value));
        }
    }
    let mut sum = lanes.iter().fold(0u64, |acc, lane| acc.wrapping_add(*lane));
    for value in chunks.remainder() {
        sum = sum.wrapping_add(value.wrapping_mul(*value));
    }
    sum
}

fn sum_sq_fold(data: &[u64]) -> u64 {
    data.iter().fold(0u64, |acc, value| {
        acc.wrapping_add(value.wrapping_mul(*value))
    })
}

fn best_of<F: Fn() -> u64>(f: F) -> (Duration, u64) {
    // 워밍업
    for _ in 0..2 {
        black_box(f());
    }
    let mut best = Duration::MAX;
    let mut result = 0;
    for _ in 0..7 {
        let start = Instant::now();
        result = black_box(f());
        best = best.min(start.elapsed());
    }
    (best, result)
}

fn main() {
    let data: Vec<u64> = (0..200_000u64)
        .map(|i| (i.wrapping_mul(2_654_435_761) % 1_000) as u64)
        .collect();
    let slice = black_box(data.as_slice());

    let (index_time, index_sum) = best_of(|| sum_sq_index(slice));
    let (chunks_time, chunks_sum) = best_of(|| sum_sq_chunks(slice));
    let (fold_time, fold_sum) = best_of(|| sum_sq_fold(slice));

    assert_eq!(index_sum, chunks_sum, "세 구현의 합이 같아야 합니다");
    assert_eq!(chunks_sum, fold_sum, "세 구현의 합이 같아야 합니다");

    let per = |duration: Duration| duration.as_secs_f64() * 1e9 / data.len() as f64;
    println!("합계: {index_sum}");
    println!("  index:  {:?} ({:.2} ns/elem)", index_time, per(index_time));
    println!("  chunks: {:?} ({:.2} ns/elem)", chunks_time, per(chunks_time));
    println!("  fold:   {:?} ({:.2} ns/elem)", fold_time, per(fold_time));
    println!(
        "  chunks / index = {:.2}x",
        chunks_time.as_secs_f64() / index_time.as_secs_f64()
    );

    // SIMD 를 강제하려면 rustc -C target-cpu=native 나 portable_simd 가 필요합니다.
    // 여기서는 자동 벡터화 가능성만 비교합니다. 측정값은 기기마다 달라집니다.
}
