// Mutex 와 RwLock: 스레드 사이의 내부 가변성. 잠금(lock)으로 한 번에 하나만 접근합니다.
// 실행: rustc --edition 2024 examples/02_mutex_rwlock.rs && ./02_mutex_rwlock

use std::collections::HashMap;
use std::sync::{Arc, Mutex, RwLock};
use std::thread;

fn main() {
    // 1) Arc<Mutex<T>>: 여러 스레드가 같은 카운터를 안전하게 증가시킵니다.
    let counter = Arc::new(Mutex::new(0u64));
    let mut handles = Vec::new();
    for worker in 0..4 {
        let shared = Arc::clone(&counter);
        handles.push(thread::spawn(move || {
            for _ in 0..250 {
                // 잠금을 잡고, 가드를 통해 값을 고치고, 블록이 끝나면 자동 해제됩니다.
                let mut value = shared.lock().expect("뮤텍스 독이 깨짐");
                *value += 1;
            }
            worker
        }));
    }
    for handle in handles {
        handle.join().unwrap();
    }
    println!("1) 4 × 250 증가 결과 = {}", *counter.lock().unwrap());

    // 2) RwLock: 읽기는 동시에 여럿, 쓰기는 혼자. 읽기가 많은 설정·캐시에 적합합니다.
    let config: Arc<RwLock<HashMap<&str, u32>>> = Arc::new(RwLock::new(HashMap::from([
        ("timeout_ms", 3_000),
        ("retries", 2),
    ])));

    let mut readers = Vec::new();
    for _ in 0..3 {
        let shared = Arc::clone(&config);
        readers.push(thread::spawn(move || {
            let guard = shared.read().unwrap();
            guard.get("timeout_ms").copied().unwrap_or(0)
        }));
    }
    let writer = {
        let shared = Arc::clone(&config);
        thread::spawn(move || {
            shared.write().unwrap().insert("retries", 5);
        })
    };
    writer.join().unwrap();
    let values: Vec<u32> = readers.into_iter().map(|h| h.join().unwrap()).collect();
    println!("2) 동시에 읽은 timeout_ms = {values:?}");
    println!("   쓰기 후 retries = {:?}", config.read().unwrap().get("retries"));

    // 3) 잠금 범위를 짧게 유지합니다. 아래처럼 guard 를 오래 들고 있으면 다른 스레드가 기다립니다.
    {
        let mut map = config.write().unwrap();
        map.insert("workers", 8);
        // 이 블록을 벗어나야 쓰기 잠금이 풀립니다.
    }
    println!("3) workers = {:?}", config.read().unwrap().get("workers"));

    // 4) 독(poisoning): 잠금을 잡은 스레드가 패닉하면 Mutex 는 "독이 들었다"고 표시합니다.
    let poisoned = Arc::new(Mutex::new(1u32));
    let clone = Arc::clone(&poisoned);
    let _ = thread::spawn(move || {
        let _guard = clone.lock().unwrap();
        panic!("잠금을 잡은 채 패닉");
    })
    .join();
    match poisoned.lock() {
        Ok(v) => println!("4) 예상과 달리 정상 잠금: {v}"),
        Err(e) => {
            let recovered = e.into_inner();
            println!("4) 독이 든 잠금에서 값 복구 = {recovered}");
        }
    }

    // 5) 두 잠금을 서로 다른 순서로 잡으면 데드락이 생길 수 있습니다.
    //    A: lock(x) → lock(y), B: lock(y) → lock(x) 는 영원히 기다립니다.
    //    해결: 잠금 순서를 전역 규칙으로 정하거나, 잠금 하나로 상태를 묶습니다.
    println!("5) 데드락 예방: 잠금은 항상 같은 순서로, 범위는 짧게");
}
