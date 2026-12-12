// tokio::spawn 과 JoinSet: 비동기 작업을 만들고 결과를 모읍니다.
// 실행: rustc --edition 2024 examples/01_spawn_joinset.rs && ./01_spawn_joinset

use tokio::task::JoinSet;

#[tokio::main]
async fn main() {
    // 1) spawn 은 JoinHandle 을 돌려줍니다. 작업은 런타임의 워커에서 실행됩니다.
    let handle = tokio::spawn(async {
        let x = 21;
        x * 2
    });
    println!("1) spawn 결과 = {}", handle.await.unwrap());

    // 2) JoinSet 은 동적으로 작업을 추가하고 완료된 순서대로 회수합니다.
    let mut set = JoinSet::new();
    for i in 0..5u64 {
        set.spawn(async move { i * i });
    }
    let mut squares = Vec::new();
    while let Some(result) = set.join_next().await {
        squares.push(result.unwrap());
    }
    squares.sort();
    println!("2) JoinSet 결과(정렬) = {squares:?}");

    // 3) 이름 붙은 작업과 중첩 spawn.
    let outer = tokio::spawn(async {
        let inner = tokio::spawn(async { 10u32 });
        inner.await.unwrap() + 5
    });
    println!("3) 중첩 spawn 결과 = {}", outer.await.unwrap());

    // 4) abort 로 아직 끝나지 않은 작업을 취소합니다.
    let pending = tokio::spawn(async {
        std::future::pending::<()>().await;
        unreachable!()
    });
    pending.abort();
    let cancelled = pending.await;
    println!("4) abort 후 join 결과 is_cancelled = {}", cancelled.is_err());

    // 5) spawn_blocking: 동기·CPU 작업을 별도 블로킹 스레드에 맡깁니다.
    let sum = tokio::task::spawn_blocking(|| (1..=1_000_000u64).sum::<u64>())
        .await
        .unwrap();
    println!("5) spawn_blocking 합계 = {sum}");
}
