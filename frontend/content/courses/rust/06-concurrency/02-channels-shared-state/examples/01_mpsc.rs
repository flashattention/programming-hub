// mpsc 채널: 소유권을 메시지로 옮기고, 여러 생산자와 하나의 소비자를 연결합니다.
// 실행: rustc --edition 2024 examples/01_mpsc.rs && ./01_mpsc

use std::sync::mpsc;
use std::thread;

fn main() {
    // 1) 기본 채널: Sender 는 복제할 수 있고, Receiver 는 하나입니다.
    let (tx, rx) = mpsc::channel::<(u32, u64)>();

    let mut handles = Vec::new();
    for worker in 0..3 {
        let sender = tx.clone();
        handles.push(thread::spawn(move || {
            for i in 0..3u64 {
                // send 는 값을 이동시킵니다. 보낸 뒤 이 스레드에서는 값을 쓸 수 없습니다.
                sender.send((worker, (worker as u64 + 1) * (i + 1))).unwrap();
            }
        }));
    }
    drop(tx); // 원본 Sender 를 닫아야 Receiver 의 반복이 끝납니다.

    let mut received = Vec::new();
    for message in rx {
        received.push(message);
    }
    for handle in handles {
        handle.join().unwrap();
    }
    received.sort();
    println!("1) 받은 메시지 = {received:?}");
    let total: u64 = received.iter().map(|(_, value)| value).sum();
    println!("   합계 = {total}");

    // 2) 수신자가 사라진 뒤 send 하면 Err 를 돌려줍니다. 패닉하지 않습니다.
    let (tx2, rx2) = mpsc::channel::<u8>();
    drop(rx2);
    println!("2) 수신자 drop 후 send = {:?}", tx2.send(1));

    // 3) sync_channel 은 용량이 제한된 큐입니다. 가득 차면 send 가 블록되어
    //    생산자와 소비자의 속도를 맞춥니다(배압, backpressure).
    let (bounded_tx, bounded_rx) = mpsc::sync_channel::<u32>(2);
    let producer = thread::spawn(move || {
        for i in 0..5 {
            bounded_tx.send(i).unwrap();
        }
    });
    let mut sum = 0;
    for value in bounded_rx {
        sum += value;
    }
    producer.join().unwrap();
    println!("3) sync_channel(2) 로 받은 합계 = {sum}");

    // 4) try_recv 는 기다리지 않고 즉시 결과를 돌려줍니다.
    let (tx3, rx3) = mpsc::channel::<&str>();
    tx3.send("ready").unwrap();
    println!("4) try_recv = {:?}, 두 번째 = {:?}", rx3.try_recv(), rx3.try_recv());
}
