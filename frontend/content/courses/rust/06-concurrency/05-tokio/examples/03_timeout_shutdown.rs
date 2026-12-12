// timeout, 취소, graceful shutdown, 블로킹 작업 분리.
// 실행: rustc --edition 2024 examples/03_timeout_shutdown.rs && ./03_timeout_shutdown

use std::time::Duration;
use tokio::sync::watch;
use tokio::time::{sleep, timeout};

#[tokio::main(flavor = "current_thread")]
async fn main() {
    // 1) timeout: 정해진 시간 안에 완료되면 Ok, 아니면 Err.
    let ok = timeout(Duration::from_millis(50), async { 42 }).await;
    println!("1) 빠른 작업 = {ok:?}");

    let slow = timeout(Duration::from_millis(10), std::future::pending::<u64>()).await;
    println!("   느린 작업(10ms 제한) = {}", if slow.is_err() { "시간 초과" } else { "완료" });

    // 2) 취소: 작업을 abort 하면 Future 가 drop 되고 await 는 JoinError 를 돌려줍니다.
    let task = tokio::spawn(async {
        sleep(Duration::from_secs(10)).await;
        1u8
    });
    task.abort();
    let result = task.await;
    println!("2) abort 후 에러 여부 = {}", result.is_err());

    // 3) watch 로 종료 신호를 보내고, 작업자는 select! 로 신호와 일을 함께 기다립니다.
    let (shutdown_tx, mut shutdown_rx) = watch::channel(false);
    let worker = tokio::spawn(async move {
        let mut ticks = 0;
        loop {
            tokio::select! {
                _ = sleep(Duration::from_millis(5)) => {
                    ticks += 1;
                }
                changed = shutdown_rx.changed() => {
                    if changed.is_err() || *shutdown_rx.borrow() {
                        break;
                    }
                }
            }
        }
        ticks
    });
    sleep(Duration::from_millis(20)).await;
    shutdown_tx.send(true).unwrap();
    let ticks = worker.await.unwrap();
    println!("3) 종료 신호 전까지 tick = {ticks}");

    // 4) 블로킹 CPU 작업은 spawn_blocking 으로 분리합니다.
    let sum = tokio::task::spawn_blocking(|| (1..=100_000u64).sum::<u64>())
        .await
        .unwrap();
    println!("4) spawn_blocking 합계 = {sum}");

    // 5) sleep 은 실행기 스레드를 붙잡지 않습니다. std::thread::sleep 과 다릅니다.
    let start = std::time::Instant::now();
    sleep(Duration::from_millis(20)).await;
    println!("5) tokio sleep 경과 = {:?}", start.elapsed());
}
