// rayon 을 쓸 때의 함정: 작은 입력, 공유 Mutex, 중첩 병렬, 커스텀 풀.
// 실행: rustc --edition 2024 examples/03_pitfalls.rs && ./03_pitfalls

use rayon::prelude::*;
use std::sync::Mutex;
use std::time::Instant;

fn main() {
    // 1) 작은 입력: 병렬화 오버헤드가 이득을 상쇄할 수 있습니다.
    //    아래 시간은 환경에 따라 달라지므로 단정하지 않고 참고만 출력합니다.
    let small: Vec<u64> = (1..=100).collect();
    let start = Instant::now();
    let seq: u64 = small.iter().sum();
    let seq_time = start.elapsed();
    let start = Instant::now();
    let par: u64 = small.par_iter().sum();
    let par_time = start.elapsed();
    println!(
        "1) 작은 입력: 결과 동일={}, 순차 {:?}, 병렬 {:?} (오버헤드가 클 수 있음)",
        seq == par, seq_time, par_time
    );

    // 2) 공유 Mutex 에 매 원소마다 잠그면 병렬성보다 경합이 커집니다.
    //    fold/reduce 로 지역 결과를 모으는 편이 낫습니다.
    let values: Vec<u64> = (1..=100_000).collect();
    let shared = Mutex::new(0u64);
    values.par_iter().for_each(|v| {
        // 나쁜 예: 잠금이 모든 원소에 걸립니다.
        *shared.lock().unwrap() += v;
    });
    println!("2) Mutex 누적 = {}", shared.into_inner().unwrap());

    let total: u64 = values.par_iter().sum();
    println!("   fold/reduce 스타일 합계 = {total}");

    // 3) 중첩 병렬: 안쪽 par_iter 도 같은 풀을 쓰므로 과도하면 오히려 느려집니다.
    let matrix: Vec<Vec<u64>> = (0..20).map(|r| (0..50).map(|c| (r * c) as u64).collect()).collect();
    let row_sums: Vec<u64> = matrix.par_iter().map(|row| row.par_iter().sum()).collect();
    println!("3) 중첩 병렬 행 합계 앞 3개 = {:?}", &row_sums[..3]);

    // 4) 커스텀 풀: 스레드 수를 제한해 다른 작업과 자원을 나눌 수 있습니다.
    let pool = rayon::ThreadPoolBuilder::new().num_threads(2).build().unwrap();
    let result = pool.install(|| values.par_iter().map(|v| v * 2).sum::<u64>());
    println!("4) 2스레드 풀 결과 = {result}");

    // 5) 부작용이 있는 클로저는 피합니다. par_iter 의 실행 순서는 정해져 있지 않습니다.
    println!("5) par_iter 안에서는 순서·부작용에 의존하지 않습니다");
}
