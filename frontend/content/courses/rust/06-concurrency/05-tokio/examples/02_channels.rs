// tokio 채널: mpsc, oneshot, broadcast, watch.
// 실행: rustc --edition 2024 examples/02_channels.rs && ./02_channels

use std::time::Duration;
use tokio::sync::{broadcast, mpsc, oneshot, watch};

#[tokio::main]
async fn main() {
    // 1) mpsc: 여러 생산자, 하나의 소비자. 용량이 차면 send 가 기다립니다(배압).
    let (tx, mut rx) = mpsc::channel::<u64>(4);
    let producer = tokio::spawn(async move {
        for i in 0..5 {
            tx.send(i).await.unwrap();
        }
    });
    let mut received = Vec::new();
    while let Some(value) = rx.recv().await {
        received.push(value);
    }
    producer.await.unwrap();
    println!("1) mpsc 수신 = {received:?}");

    // 2) oneshot: 요청 하나에 응답 하나. 요청-응답 패턴에 적합합니다.
    let (reply_tx, reply_rx) = oneshot::channel::<String>();
    tokio::spawn(async move {
        reply_tx.send(String::from("주문 승인")).unwrap();
    });
    println!("2) oneshot 응답 = {:?}", reply_rx.await.unwrap());

    // 3) broadcast: 하나의 값을 여러 구독자가 받습니다. 늦은 구독자는 놓칠 수 있습니다.
    let (bcast_tx, _) = broadcast::channel::<u32>(8);
    let mut sub_a = bcast_tx.subscribe();
    let mut sub_b = bcast_tx.subscribe();
    bcast_tx.send(42).unwrap();
    let a = sub_a.recv().await.unwrap();
    let b = sub_b.recv().await.unwrap();
    println!("3) broadcast: A={a}, B={b}");

    // 4) watch: 마지막 값만 유지합니다. 설정 변경 알림에 적합합니다.
    let (watch_tx, mut watch_rx) = watch::channel("v1");
    watch_tx.send("v2").unwrap();
    watch_rx.changed().await.unwrap();
    println!("4) watch 현재 값 = {:?}", *watch_rx.borrow());

    // 5) select!: 두 채널 중 준비된 쪽을 먼저 처리합니다. biased 로 우선순위를 고정할 수 있습니다.
    let (fast_tx, mut fast_rx) = mpsc::channel::<&str>(2);
    let (_slow_tx, mut slow_rx) = mpsc::channel::<&str>(2);
    fast_tx.send("주문 이벤트").await.unwrap();
    tokio::select! {
        biased;
        Some(msg) = fast_rx.recv() => println!("5) fast 분기: {msg}"),
        Some(msg) = slow_rx.recv() => println!("5) slow 분기: {msg}"),
    }

    // 6) recv 에 타임아웃을 걸어 무한 대기를 피합니다.
    let (_tx, mut empty_rx) = mpsc::channel::<u8>(1);
    match tokio::time::timeout(Duration::from_millis(10), empty_rx.recv()).await {
        Ok(Some(v)) => println!("6) 예상과 달리 값 도착: {v}"),
        Ok(None) => println!("6) 채널이 닫힘"),
        Err(_) => println!("6) 10ms 안에 메시지 없음"),
    }
}
