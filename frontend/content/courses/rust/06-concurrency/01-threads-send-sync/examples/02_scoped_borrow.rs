// scoped thread: 스택 데이터를 빌려 쓰는 스레드. 'static 없이도 안전합니다.
// 실행: rustc --edition 2024 examples/02_scoped_borrow.rs && ./02_scoped_borrow

use std::thread;

fn main() {
    // 1) scope 안에서 만든 스레드는 바깥 지역 변수를 빌릴 수 있습니다.
    let name = String::from("order-service");
    thread::scope(|scope| {
        scope.spawn(|| {
            println!("1) 빌린 이름 = {name}");
        });
        scope.spawn(|| {
            // 공유 참조는 여러 스레드가 동시에 빌릴 수 있습니다.
            let len = name.len();
            println!("   이름 길이 = {len}");
        });
    });
    println!("   scope 종료 후에도 name 사용 가능: {name}");

    // 2) 가변 슬라이스를 조각내어 각 스레드가 자기 구간만 고칩니다.
    let mut values = vec![1u64, 2, 3, 4, 5, 6];
    thread::scope(|scope| {
        let (left, right) = values.split_at_mut(3);
        scope.spawn(move || {
            for v in left {
                *v *= 10;
            }
        });
        scope.spawn(move || {
            for v in right {
                *v += 100;
            }
        });
    });
    println!("2) 병렬 수정 후 = {values:?}");

    // 3) scope.spawn 의 반환값은 join 하지 않아도 scope 종료 시 수집됩니다.
    //    직접 결과를 받고 싶으면 handle.join() 을 호출합니다.
    let result = thread::scope(|scope| {
        let a = scope.spawn(|| 10u64);
        let b = scope.spawn(|| 32u64);
        a.join().unwrap() + b.join().unwrap()
    });
    println!("3) scoped join 합계 = {result}");

    // 4) scope 는 중첩할 수 있습니다.
    thread::scope(|outer| {
        outer.spawn(|| {
            thread::scope(|inner| {
                inner.spawn(|| println!("4) 내부 scope 스레드"));
            });
        });
    });

    // 5) scoped thread 의 panic 은 join 에서 Err 로 돌아옵니다.
    let caught = thread::scope(|scope| {
        let handle = scope.spawn(|| panic!("의도적인 패닉"));
        handle.join().is_err()
    });
    println!("5) scoped 패닉 감지 = {caught}");
}
