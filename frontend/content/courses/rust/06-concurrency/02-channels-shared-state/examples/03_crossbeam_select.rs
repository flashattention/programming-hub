// crossbeam 채널과 select!: 여러 채널을 동시에 기다리고, 작업자 풀을 만듭니다.
// 실행: rustc --edition 2024 examples/03_crossbeam_select.rs && ./03_crossbeam_select

use crossbeam::channel::{bounded, unbounded, select, Receiver};
use std::thread;
use std::time::Duration;

fn main() {
    // 1) select!: 준비된 여러 채널 중 하나에서 받습니다.
    let (fast_tx, fast_rx) = bounded::<&str>(1);
    let (slow_tx, slow_rx) = bounded::<&str>(1);
    fast_tx.send("주문 이벤트").unwrap();
    // slow_rx 는 비어 있으므로 select 는 fast_rx 를 고릅니다.
    select! {
        recv(fast_rx) -> msg => println!("1) fast 채널: {:?}", msg.unwrap()),
        recv(slow_rx) -> msg => println!("1) slow 채널: {:?}", msg.unwrap()),
    }
    slow_tx.send("배송 이벤트").unwrap();
    println!("   slow 채널에 남은 메시지 = {:?}", slow_rx.recv().unwrap());

    // 2) recv_timeout 으로 무한 대기를 피합니다.
    let (_tx, empty_rx) = bounded::<u8>(1);
    match empty_rx.recv_timeout(Duration::from_millis(10)) {
        Ok(value) => println!("2) 예상과 달리 값 도착: {value}"),
        Err(e) => println!("2) 10ms 안에 없음: {e}"),
    }

    // 3) 작업자 풀: 하나의 작업 채널을 여러 작업자가 공유합니다(crossbeam Receiver 는 Clone).
    let (job_tx, job_rx) = unbounded::<(u32, u64)>();
    let (result_tx, result_rx) = unbounded::<(u32, u64)>();

    let mut handles = Vec::new();
    for worker in 0..3 {
        let jobs: Receiver<(u32, u64)> = job_rx.clone();
        let results = result_tx.clone();
        handles.push(thread::spawn(move || {
            for (id, value) in jobs {
                let doubled = value * 2;
                results.send((id, doubled)).unwrap();
                println!("   worker {worker}: job {id} → {doubled}");
            }
        }));
    }
    drop(job_rx);
    drop(result_tx);

    for id in 0..6u32 {
        job_tx.send((id, id as u64 + 1)).unwrap();
    }
    drop(job_tx);

    for handle in handles {
        handle.join().unwrap();
    }
    let mut results: Vec<(u32, u64)> = result_rx.iter().collect();
    results.sort();
    println!("3) 작업 결과 = {results:?}");

    // 4) crossbeam::scope 는 스택을 빌리는 스레드를 만들고, 끝까지 기다립니다.
    let data = vec![1u64, 2, 3, 4];
    let sum = crossbeam::scope(|scope| {
        let (left, right) = data.split_at(2);
        let a = scope.spawn(move |_| left.iter().sum::<u64>());
        let b = scope.spawn(move |_| right.iter().sum::<u64>());
        a.join().unwrap() + b.join().unwrap()
    })
    .unwrap();
    println!("4) crossbeam::scope 합계 = {sum}");
}
