// Arc 는 원자적 참조 카운트로 스레드 사이에서 소유권을 공유합니다.
// 실행: rustc --edition 2024 examples/03_arc_threads.rs && ./03_arc_threads

use std::sync::Arc;
use std::thread;

fn main() {
    // 읽기 전용 데이터는 Arc 로 여러 스레드가 함께 빌려 읽습니다.
    let prices: Arc<Vec<u64>> = Arc::new(vec![12_000, 39_000, 5_500, 22_000, 8_900, 15_000]);
    println!("1) 시작 strong={}", Arc::strong_count(&prices));

    let mut handles = Vec::new();
    let chunk = 2;
    for shard in 0..3 {
        let shared = Arc::clone(&prices); // 포인터 복사 + 카운트 증가
        handles.push(thread::spawn(move || {
            let start = shard * chunk;
            let end = (start + chunk).min(shared.len());
            let sum: u64 = shared[start..end].iter().sum();
            (shard, sum)
        }));
    }

    let mut partials = Vec::new();
    for handle in handles {
        partials.push(handle.join().expect("스레드 패닉"));
    }
    partials.sort();
    let total: u64 = partials.iter().map(|(_, sum)| *sum).sum();
    println!("2) 부분합 = {partials:?}");
    println!("   전체 합 = {total}");

    // join 후에는 clone 들이 모두 drop 되어 strong count 가 1 로 돌아옵니다.
    println!("3) 종료 후 strong={}", Arc::strong_count(&prices));

    // 4) Arc<Vec<T>> 는 읽기 전용입니다. 내용을 고치려면 Arc<Mutex<Vec<T>>> 같은 조합이 필요합니다.
    //    (Mutex 는 다음다음 강의에서 자세히 다룹니다.)
    println!("4) Arc 는 공유 소유권만 제공하고, 내부 가변성은 별도 타입이 담당합니다");
}
