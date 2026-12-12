// Arc<Mutex<T>> 와 원자 타입으로 공유 상태를 안전하게 갱신합니다.
// 실행: rustc --edition 2024 examples/02_arc_mutex.rs && ./02_arc_mutex

use std::collections::BTreeMap;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use std::thread;

fn main() {
    // 1) Arc<Mutex<BTreeMap>>: 여러 스레드가 같은 맵에 부분 결과를 병합합니다.
    let totals: Arc<Mutex<BTreeMap<&'static str, u64>>> = Arc::new(Mutex::new(BTreeMap::new()));
    let mut handles = Vec::new();
    for worker in 0..4 {
        let shared = Arc::clone(&totals);
        handles.push(thread::spawn(move || {
            // 잠금 밖에서 지역 계산을 먼저 합니다.
            let local = [("전자", 10 + worker), ("생활", 5 + worker)];
            // 공유 상태는 짧게 잠그고 병합합니다.
            let mut guard = shared.lock().unwrap();
            for (category, amount) in local {
                *guard.entry(category).or_insert(0) += amount;
            }
        }));
    }
    for handle in handles {
        handle.join().unwrap();
    }
    println!("1) 카테고리 합계 = {:?}", totals.lock().unwrap());

    // 2) 원자 타입: 단일 정수 카운터는 Mutex 없이도 안전합니다.
    let requests = Arc::new(AtomicU64::new(0));
    let errors = Arc::new(AtomicU64::new(0));
    let mut handles = Vec::new();
    for worker in 0..4 {
        let req = Arc::clone(&requests);
        let err = Arc::clone(&errors);
        handles.push(thread::spawn(move || {
            for i in 0..100 {
                req.fetch_add(1, Ordering::Relaxed);
                if (worker + i) % 7 == 0 {
                    err.fetch_add(1, Ordering::Relaxed);
                }
            }
        }));
    }
    for handle in handles {
        handle.join().unwrap();
    }
    println!(
        "2) 요청={}, 오류={}",
        requests.load(Ordering::Relaxed),
        errors.load(Ordering::Relaxed)
    );

    // 3) compare_exchange: 현재 값이 예상과 같을 때만 바꿉니다. 락 없는 상태 전이에 씁니다.
    let state = Arc::new(AtomicU64::new(0)); // 0=준비, 1=실행
    let cas = Arc::clone(&state);
    let handle = thread::spawn(move || {
        cas.compare_exchange(0, 1, Ordering::SeqCst, Ordering::SeqCst).is_ok()
    });
    println!("3) 0→1 전이 성공={}", handle.join().unwrap());
    println!("   이미 1이라 0→1 재시도={:?}", state.compare_exchange(0, 1, Ordering::SeqCst, Ordering::SeqCst));

    // 4) Mutex 는 잠금을 잡은 스레드가 패닉하면 독이 듭니다. into_inner 로 복구할 수 있습니다.
    let poisoned = Arc::new(Mutex::new(10u32));
    let clone = Arc::clone(&poisoned);
    let _ = thread::spawn(move || {
        let _guard = clone.lock().unwrap();
        panic!("잠금을 잡은 채 패닉");
    })
    .join();
    let recovered = poisoned.lock().unwrap_or_else(|e| e.into_inner());
    println!("4) 독이 든 잠금에서 복구한 값 = {recovered}");
}
