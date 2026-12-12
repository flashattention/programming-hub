// thread::spawn 과 join: 스레드를 만들고 결과를 모읍니다.
// 실행: rustc --edition 2024 examples/01_spawn_join.rs && ./01_spawn_join

use std::thread;

fn main() {
    // 1) move 클로저로 데이터를 스레드 안으로 옮깁니다.
    let message = String::from("주문 처리 시작");
    let handle = thread::spawn(move || {
        println!("   [worker] {message}");
        message.len()
    });
    let len = handle.join().expect("스레드가 패닉했습니다");
    println!("1) worker 반환값 = {len}");

    // 2) 여러 스레드에 데이터를 나눠 합계를 구합니다.
    let values: Vec<u64> = (1..=10_000).collect();
    let mut handles = Vec::new();
    for chunk in values.chunks(2_500) {
        // chunk 는 values 를 빌리지만, move 로 소유권을 넘기면 'static 요구에 걸립니다.
        // 여기서는 to_vec 으로 복사해 넘깁니다(작은 실습 데이터).
        let owned = chunk.to_vec();
        handles.push(thread::spawn(move || owned.iter().sum::<u64>()));
    }
    let total: u64 = handles.into_iter().map(|h| h.join().unwrap()).sum();
    println!("2) 1..=10000 합계 = {total}");

    // 3) 각 스레드의 이름과 반환값을 함께 받습니다.
    let named = thread::Builder::new()
        .name("order-worker".to_string())
        .spawn(|| format!("이름={:?}", thread::current().name()))
        .unwrap();
    println!("3) {}", named.join().unwrap());

    // 4) join 은 Result 를 돌려줍니다. 스레드가 패닉하면 Err 입니다.
    let panicked = thread::spawn(|| {
        panic!("의도적인 패닉");
    });
    println!("4) 패닉한 스레드 join 결과 Err = {}", panicked.join().is_err());

    // 5) 사용 가능한 병렬성 힌트. 스레드 수를 정할 때 참고합니다.
    let parallel = thread::available_parallelism().map(|n| n.get()).unwrap_or(1);
    println!("5) available_parallelism = {parallel}");
}
