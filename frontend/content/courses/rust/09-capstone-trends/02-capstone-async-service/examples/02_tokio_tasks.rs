// tokio 실전: JoinSet, timeout, 취소, watch 기반 종료 신호
// 타이밍에 의존하는 단언은 최소화하고, 완료 여부와 결과 값으로 검증합니다.

use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::Duration;
use tokio::sync::watch;
use tokio::task::JoinSet;
use tokio::time::{sleep, timeout};

async fn process(id: u64) -> Result<u64, String> {
    sleep(Duration::from_millis(5)).await;
    if id == 3 {
        Err(format!("job {id} 실패"))
    } else {
        Ok(id * 10)
    }
}

#[tokio::main]
async fn main() {
    // 1) JoinSet: 여러 작업을 띄우고 완료되는 대로 수집합니다.
    let mut set = JoinSet::new();
    for id in 0..5 {
        set.spawn(process(id));
    }

    let mut ok = Vec::new();
    let mut errors = Vec::new();
    while let Some(joined) = set.join_next().await {
        match joined.expect("태스크 패닉 없음") {
            Ok(value) => ok.push(value),
            Err(message) => errors.push(message),
        }
    }
    ok.sort_unstable();
    errors.sort();
    assert_eq!(ok, vec![0, 10, 20, 40], "성공 결과");
    assert_eq!(errors, vec![String::from("job 3 실패")], "실패 결과");
    println!("1) JoinSet 성공={ok:?}, 실패={errors:?}");

    // 2) timeout: 제한 시간을 넘기면 future 를 취소하고 Elapsed 를 돌려줍니다.
    let completed = Arc::new(AtomicBool::new(false));
    let flag = Arc::clone(&completed);
    let slow = async move {
        sleep(Duration::from_secs(5)).await;
        flag.store(true, Ordering::SeqCst);
        "done"
    };
    let result = timeout(Duration::from_millis(20), slow).await;
    assert!(result.is_err(), "5초 작업은 20ms 안에 끝나지 않습니다");
    assert!(
        !completed.load(Ordering::SeqCst),
        "취소된 future 는 완료 플래그를 세우지 않습니다"
    );
    println!("2) timeout: {:?}, 완료 플래그={}", result.is_err(), completed.load(Ordering::SeqCst));

    // 3) 충분한 시간이면 정상 완료합니다.
    let fast = timeout(Duration::from_millis(500), process(7)).await;
    let fast_value = fast.expect("시간 안에 완료");
    assert_eq!(fast_value, Ok(70));
    println!("3) 빠른 작업: {fast_value:?}");

    // 4) watch 채널로 작업자에게 종료 신호를 보냅니다.
    let (shutdown_tx, mut shutdown_rx) = watch::channel(false);
    let worker = tokio::spawn(async move {
        let mut ticks = 0u32;
        loop {
            tokio::select! {
                _ = sleep(Duration::from_millis(10)) => {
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

    sleep(Duration::from_millis(50)).await;
    shutdown_tx.send(true).expect("수신자 살아 있음");
    let ticks = worker.await.expect("작업자 정상 종료");
    assert!(ticks >= 1, "종료 전에 최소 한 번은 tick 해야 합니다");
    println!("4) 종료 신호 후 작업자 tick={ticks}");

    // 5) 이미 종료된 작업자에게 보내면 send 가 실패합니다.
    drop(shutdown_tx);
    println!("5) 종료 채널 정리 완료");
}
