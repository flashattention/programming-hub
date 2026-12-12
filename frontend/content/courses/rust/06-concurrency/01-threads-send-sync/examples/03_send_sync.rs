// Send 와 Sync: 스레드 사이에서 이동(Send)하고 공유(Sync)할 수 있는 타입.
// 실행: rustc --edition 2024 examples/03_send_sync.rs && ./03_send_sync

use std::sync::{Arc, Mutex};
use std::thread;

fn assert_send<T: Send>() {}
fn assert_sync<T: Sync>() {}

fn main() {
    // 1) 컴파일 타임 검사: 이 타입들이 실제로 Send/Sync 인지 확인합니다.
    assert_send::<u64>();
    assert_send::<String>();
    assert_send::<Arc<Mutex<Vec<u64>>>>();
    assert_sync::<Arc<Mutex<Vec<u64>>>>();
    assert_sync::<&'static str>();
    // assert_send::<std::rc::Rc<u64>>(); // 컴파일 오류: Rc 는 Send 가 아닙니다.
    // assert_sync::<std::cell::Cell<u64>>(); // 컴파일 오류: Cell 은 Sync 가 아닙니다.
    println!("1) u64/String/Arc<Mutex<..>> 는 Send, Arc<Mutex<..>>/&str 은 Sync");

    // 2) Send: 소유권을 스레드로 이동할 수 있습니다.
    let owned = vec![10u64, 20, 30];
    let handle = thread::spawn(move || owned.iter().sum::<u64>());
    println!("2) 이동한 Vec 의 합계 = {}", handle.join().unwrap());

    // 3) Sync: &T 를 여러 스레드가 공유할 수 있습니다.
    let shared = Arc::new(Mutex::new(Vec::<u64>::new()));
    let mut handles = Vec::new();
    for worker in 0..3 {
        let clone = Arc::clone(&shared);
        handles.push(thread::spawn(move || {
            clone.lock().unwrap().push(worker);
        }));
    }
    for handle in handles {
        handle.join().unwrap();
    }
    let mut values = shared.lock().unwrap().clone();
    values.sort();
    println!("3) 공유 Vec = {values:?}");

    // 4) Send/Sync 는 자동 트레이트입니다. 필드가 모두 Send 면 구조체도 Send 입니다.
    //    Rc/RefCell/Cell/원시 포인터는 이 규칙을 만족하지 않아 스레드로 보낼 수 없습니다.
    #[derive(Debug)]
    struct Job {
        id: u32,
        payload: String,
    }
    assert_send::<Job>();
    let job = Job { id: 7, payload: String::from("report") };
    let handle = thread::spawn(move || format!("job-{}-{}", job.id, job.payload));
    println!("4) {}", handle.join().unwrap());

    // 5) dyn Trait 에도 Send/Sync 바운드를 붙일 수 있습니다.
    let task: Box<dyn Fn() -> u32 + Send + Sync> = Box::new(|| 42);
    let handle = thread::spawn(move || task());
    println!("5) Box<dyn Fn + Send + Sync> = {}", handle.join().unwrap());
}
