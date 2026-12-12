// 마이크로벤치마크의 기본: 워밍업, 반복, black_box, 중앙값
// 선형 탐색과 이진 탐색, 해시 조회를 같은 데이터로 비교합니다.
// 절대 시간은 기기마다 다르므로 "어느 쪽이 더 빠른가"의 경향만 봅니다.

use std::collections::HashSet;
use std::hint::black_box;
use std::time::{Duration, Instant};

fn median(mut samples: Vec<Duration>) -> Duration {
    samples.sort();
    samples[samples.len() / 2]
}

fn bench<F: FnMut() -> u64>(mut f: F) -> Duration {
    // 1) 워밍업: 페이지 폴트와 분기 예측을 어느 정도 데웁니다.
    for _ in 0..3 {
        black_box(f());
    }
    // 2) 여러 번 측정하고 중앙값을 씁니다. 평균은 이상치에 취약합니다.
    let mut samples = Vec::with_capacity(7);
    for _ in 0..7 {
        let start = Instant::now();
        let mut checksum = 0u64;
        for _ in 0..5 {
            checksum = checksum.wrapping_add(black_box(f()));
        }
        samples.push(start.elapsed() / 5);
        black_box(checksum);
    }
    median(samples)
}

fn main() {
    let data: Vec<u64> = (0..10_000).map(|i| i * 3).collect();
    let set: HashSet<u64> = data.iter().copied().collect();

    // 질의는 결정적인 LCG 로 만듭니다.
    let mut state = 42u64;
    let mut queries = Vec::with_capacity(200);
    for _ in 0..200 {
        state = state.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1);
        queries.push(state % 30_000);
    }

    let mut found_linear = 0u64;
    let linear = bench(|| {
        let mut found = 0;
        for query in &queries {
            if data.iter().any(|value| value == query) {
                found += 1;
            }
        }
        found_linear = found;
        found as u64
    });

    let mut found_binary = 0u64;
    let binary = bench(|| {
        let mut found = 0;
        for query in &queries {
            if data.binary_search(query).is_ok() {
                found += 1;
            }
        }
        found_binary = found;
        found as u64
    });

    let mut found_hash = 0u64;
    let hash = bench(|| {
        let mut found = 0;
        for query in &queries {
            if set.contains(query) {
                found += 1;
            }
        }
        found_hash = found;
        found as u64
    });

    // 정확성부터 확인합니다. 빠르지만 틀린 구현은 의미가 없습니다.
    assert_eq!(found_linear, found_binary);
    assert_eq!(found_binary, found_hash);

    println!("200회 질의 기준 (중앙값, 5회 평균)");
    println!("  선형 탐색: {:?}", linear);
    println!("  이진 탐색: {:?}", binary);
    println!("  해시 조회: {:?}", hash);
    println!("  찾은 개수: {found_linear}");

    // 3) 결과를 소비해 최적화로 사라지지 않게 합니다.
    black_box((linear, binary, hash));
}
