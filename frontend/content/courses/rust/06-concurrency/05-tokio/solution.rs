// 정답: tokio 로 주문 처리 서비스 흉내 내기
//
// 아래 다섯 async 함수를 완성하세요. 지금은 0 이나 빈 값을 돌려주어 채점에서 실패합니다.
// tokio 크레이트를 사용합니다. 함수 시그니처는 바꾸지 마세요.
//
// 1. double_all(values) -> Vec<u64>
//    값마다 tokio::spawn 으로 작업을 만들고 JoinSet 으로 결과를 모아 정렬합니다.
// 2. pool_sum(jobs, workers) -> u64
//    작업자마다 mpsc 작업 채널을 만들고 라운드 로빈으로 분배합니다.
//    각 작업자는 받은 값을 모두 더해 결과 mpsc 채널로 보냅니다.
//    모든 작업이 끝나면 결과를 합산하세요. workers 는 1 이상입니다.
// 3. request_response(value) -> u64
//    oneshot 채널로 응답을 받습니다. spawn 한 작업이 value * 2 를 보냅니다.
// 4. maybe_slow(value, slow) -> Option<u64>
//    slow=false 면 50ms 제한 안에 value * 2 를 완료해 Some 을 돌려줍니다.
//    slow=true 면 10ms 제한을 걸고 pending Future 를 기다려 None 을 돌려줍니다.
// 5. broadcast_twice(value) -> (u64, u64)
//    broadcast 채널에 구독자 두 개를 만들고 value 를 보낸 뒤, 둘 다 받은 값을 돌려줍니다.

use std::time::Duration;
use tokio::sync::{broadcast, mpsc, oneshot};
use tokio::task::JoinSet;
use tokio::time::timeout;

async fn double_all(values: Vec<u64>) -> Vec<u64> {
    let mut set = JoinSet::new();
    for value in values {
        set.spawn(async move { value * 2 });
    }
    let mut out = Vec::new();
    while let Some(result) = set.join_next().await {
        out.push(result.unwrap());
    }
    out.sort();
    out
}

async fn pool_sum(jobs: Vec<u64>, workers: usize) -> u64 {
    assert!(workers > 0, "workers 는 1 이상이어야 합니다");
    let (result_tx, mut result_rx) = mpsc::channel::<u64>(workers);
    let mut set = JoinSet::new();
    let mut job_senders = Vec::new();

    for _ in 0..workers {
        let (job_tx, mut job_rx) = mpsc::channel::<u64>(16);
        job_senders.push(job_tx);
        let results = result_tx.clone();
        set.spawn(async move {
            let mut sum = 0;
            while let Some(value) = job_rx.recv().await {
                sum += value;
            }
            // 결과 채널 용량이 workers 이므로 모든 작업자가 블록 없이 보낼 수 있습니다.
            let _ = results.send(sum).await;
        });
    }

    for (i, job) in jobs.into_iter().enumerate() {
        job_senders[i % workers].send(job).await.unwrap();
    }
    drop(job_senders);
    drop(result_tx);

    while set.join_next().await.is_some() {}
    let mut total = 0;
    while let Some(sum) = result_rx.recv().await {
        total += sum;
    }
    total
}

async fn request_response(value: u64) -> u64 {
    let (tx, rx) = oneshot::channel();
    tokio::spawn(async move {
        let _ = tx.send(value * 2);
    });
    rx.await.expect("응답 작업이 먼저 끝나면 안 됩니다")
}

async fn maybe_slow(value: u64, slow: bool) -> Option<u64> {
    if slow {
        timeout(Duration::from_millis(10), std::future::pending::<u64>())
            .await
            .ok()
    } else {
        timeout(Duration::from_millis(50), async move { value * 2 })
            .await
            .ok()
    }
}

async fn broadcast_twice(value: u64) -> (u64, u64) {
    let (tx, _) = broadcast::channel::<u64>(4);
    let mut a = tx.subscribe();
    let mut b = tx.subscribe();
    tx.send(value).unwrap();
    let va = a.recv().await.unwrap();
    let vb = b.recv().await.unwrap();
    (va, vb)
}

#[tokio::main]
async fn main() {
    // ---- 자가 채점
    // 1. double_all
    assert_eq!(double_all(vec![1, 2, 3]).await, vec![2, 4, 6], "double_all: 각 값을 두 배로, 정렬");
    assert_eq!(double_all(vec![5]).await, vec![10], "double_all: 원소 하나");
    assert!(double_all(Vec::new()).await.is_empty(), "double_all: 빈 입력");

    // 2. pool_sum
    assert_eq!(pool_sum((1..=100).collect(), 4).await, 5_050, "pool_sum: 1..=100 합계");
    assert_eq!(pool_sum((1..=100).collect(), 1).await, 5_050, "pool_sum: 작업자 1명");
    assert_eq!(pool_sum(Vec::new(), 3).await, 0, "pool_sum: 빈 작업");
    assert_eq!(pool_sum(vec![7, 8, 9], 8).await, 24, "pool_sum: 작업자 수가 작업보다 많아도 됩니다");

    // 3. request_response
    assert_eq!(request_response(21).await, 42, "request_response: value * 2");
    assert_eq!(request_response(0).await, 0, "request_response: 0");

    // 4. maybe_slow
    assert_eq!(maybe_slow(5, false).await, Some(10), "maybe_slow: 빠른 작업은 Some");
    assert_eq!(maybe_slow(5, true).await, None, "maybe_slow: 느린 작업은 시간 초과로 None");

    // 5. broadcast_twice
    assert_eq!(broadcast_twice(7).await, (7, 7), "broadcast_twice: 두 구독자가 같은 값을 받아야 합니다");
    assert_eq!(broadcast_twice(0).await, (0, 0), "broadcast_twice: 0");

    println!("✅ 모든 테스트 통과!");
}
