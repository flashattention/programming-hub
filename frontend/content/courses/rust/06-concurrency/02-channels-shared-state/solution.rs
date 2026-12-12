// 정답: 채널과 공유 상태로 주문 파이프라인 만들기
//
// 아래 다섯 함수를 완성하세요. 지금은 0 이나 빈 값을 돌려주어 채점에서 실패합니다.
// 표준 라이브러리만 사용합니다.
//
// 1. sum_with_workers(values, workers) -> u64
//    작업자마다 mpsc 채널을 하나씩 만들고, 값을 라운드 로빈으로 분배합니다.
//    작업자는 자기 채널에서 값을 받아 합을 구하고, 공유 결과 채널로 보냅니다.
//    메인은 결과 채널을 모두 읽어 합계를 돌려줍니다. workers 는 1 이상입니다.
// 2. parallel_signs(values, workers) -> (usize, usize)
//    scoped thread 로 값을 덩어리로 나눠 양수 개수와 음수 개수를 셉니다.
//    Arc<AtomicUsize> 두 개를 사용하고, 0 은 어느 쪽에도 세지 않습니다.
// 3. merge_categories(entries, workers) -> BTreeMap<String, usize>
//    entries 를 덩어리로 나눠 각 스레드가 지역 BTreeMap 으로 빈도를 세고,
//    Arc<Mutex<BTreeMap>> 에 짧게 잠그고 병합합니다. 결과는 키가 정렬되어야 합니다.
// 4. send_after_close() -> bool
//    채널을 만들고 수신자를 drop 한 뒤 send 가 Err 인지 돌려줍니다.
// 5. bounded_roundtrip(items) -> usize
//    mpsc::sync_channel(2) 로 생산자 스레드가 0..items 를 보내고,
//    메인에서 모두 받아 개수를 돌려줍니다.

use std::collections::BTreeMap;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex, mpsc};
use std::thread;

fn chunk_size(len: usize, workers: usize) -> usize {
    assert!(workers > 0, "workers 는 1 이상이어야 합니다");
    if len == 0 { 1 } else { len.div_ceil(workers) }
}

fn sum_with_workers(values: &[u64], workers: usize) -> u64 {
    assert!(workers > 0, "workers 는 1 이상이어야 합니다");
    let (result_tx, result_rx) = mpsc::channel::<u64>();
    let mut job_senders = Vec::new();
    let mut handles = Vec::new();

    for _ in 0..workers {
        let (job_tx, job_rx) = mpsc::channel::<u64>();
        job_senders.push(job_tx);
        let results = result_tx.clone();
        handles.push(thread::spawn(move || {
            let sum: u64 = job_rx.iter().sum();
            results.send(sum).unwrap();
        }));
    }

    for (i, value) in values.iter().enumerate() {
        job_senders[i % workers].send(*value).unwrap();
    }
    drop(job_senders);
    drop(result_tx);

    let total = result_rx.iter().sum();
    for handle in handles {
        handle.join().unwrap();
    }
    total
}

fn parallel_signs(values: &[i64], workers: usize) -> (usize, usize) {
    let positives = Arc::new(AtomicUsize::new(0));
    let negatives = Arc::new(AtomicUsize::new(0));
    let size = chunk_size(values.len(), workers);

    thread::scope(|scope| {
        for chunk in values.chunks(size) {
            let pos = Arc::clone(&positives);
            let neg = Arc::clone(&negatives);
            scope.spawn(move || {
                for value in chunk {
                    if *value > 0 {
                        pos.fetch_add(1, Ordering::Relaxed);
                    } else if *value < 0 {
                        neg.fetch_add(1, Ordering::Relaxed);
                    }
                }
            });
        }
    });

    (positives.load(Ordering::Relaxed), negatives.load(Ordering::Relaxed))
}

fn merge_categories(entries: &[&str], workers: usize) -> BTreeMap<String, usize> {
    let merged = Arc::new(Mutex::new(BTreeMap::<String, usize>::new()));
    let size = chunk_size(entries.len(), workers);

    thread::scope(|scope| {
        for chunk in entries.chunks(size) {
            let shared = Arc::clone(&merged);
            scope.spawn(move || {
                let mut local = BTreeMap::new();
                for entry in chunk {
                    *local.entry(entry.to_string()).or_insert(0) += 1;
                }
                // 잠금은 병합하는 짧은 구간에만 잡습니다.
                let mut guard = shared.lock().unwrap();
                for (category, count) in local {
                    *guard.entry(category).or_insert(0) += count;
                }
            });
        }
    });

    Arc::try_unwrap(merged)
        .expect("scope 종료 후에는 Arc 소유자가 하나여야 합니다")
        .into_inner()
        .expect("뮤텍스 독이 들지 않아야 합니다")
}

fn send_after_close() -> bool {
    let (tx, rx) = mpsc::channel::<u8>();
    drop(rx);
    tx.send(1).is_err()
}

fn bounded_roundtrip(items: usize) -> usize {
    let (tx, rx) = mpsc::sync_channel::<usize>(2);
    let producer = thread::spawn(move || {
        for i in 0..items {
            if tx.send(i).is_err() {
                break;
            }
        }
    });
    let count = rx.iter().count();
    producer.join().unwrap();
    count
}

fn main() {
    // ---- 자가 채점
    // 1. sum_with_workers
    let values: Vec<u64> = (1..=1_000).collect();
    assert_eq!(sum_with_workers(&values, 4), 500_500, "sum_with_workers: 1..=1000 합계");
    assert_eq!(sum_with_workers(&values, 1), 500_500, "sum_with_workers: 작업자 1명");
    assert_eq!(sum_with_workers(&[], 3), 0, "sum_with_workers: 빈 입력");
    assert_eq!(sum_with_workers(&[7, 8, 9], 8), 24, "sum_with_workers: 작업자 수가 값보다 많아도 됩니다");

    // 2. parallel_signs
    let numbers = [3, -1, 0, -5, 8, -2, 0, 4];
    assert_eq!(parallel_signs(&numbers, 2), (3, 3), "parallel_signs: 양수 3개, 음수 3개");
    assert_eq!(parallel_signs(&[], 4), (0, 0), "parallel_signs: 빈 입력");
    assert_eq!(parallel_signs(&[0, 0], 2), (0, 0), "parallel_signs: 0 은 세지 않습니다");
    assert_eq!(parallel_signs(&[5], 8), (1, 0), "parallel_signs: 원소 하나");

    // 3. merge_categories
    let entries = ["전자", "생활", "전자", "식품", "생활", "전자", "식품"];
    let merged = merge_categories(&entries, 3);
    assert_eq!(merged.get("전자"), Some(&3), "merge_categories: 전자 3회");
    assert_eq!(merged.get("생활"), Some(&2), "merge_categories: 생활 2회");
    assert_eq!(merged.get("식품"), Some(&2), "merge_categories: 식품 2회");
    assert_eq!(
        merged.keys().map(String::as_str).collect::<Vec<_>>(),
        vec!["생활", "식품", "전자"],
        "merge_categories: BTreeMap 키가 정렬되어야 합니다"
    );
    assert!(merge_categories(&[], 4).is_empty(), "merge_categories: 빈 입력");

    // 4. send_after_close
    assert!(send_after_close(), "send_after_close: 수신자가 없으면 send 는 Err 여야 합니다");

    // 5. bounded_roundtrip
    assert_eq!(bounded_roundtrip(0), 0, "bounded_roundtrip: 0개");
    assert_eq!(bounded_roundtrip(10), 10, "bounded_roundtrip: 10개");
    assert_eq!(bounded_roundtrip(10_000), 10_000, "bounded_roundtrip: 배압이 걸려도 모두 전달되어야 합니다");

    println!("✅ 모든 테스트 통과!");
}
