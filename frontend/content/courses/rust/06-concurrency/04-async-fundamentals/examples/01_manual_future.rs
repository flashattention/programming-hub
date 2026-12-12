// Future 와 poll, 그리고 미니 실행기(block_on). 표준 라이브러리만 사용합니다.
// 실행: rustc --edition 2024 examples/01_manual_future.rs && ./01_manual_future

use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll, Waker};

/// 항상 즉시 완료되는 Future 입니다.
struct Ready<T>(Option<T>);

impl<T> Ready<T> {
    fn new(value: T) -> Self {
        Ready(Some(value))
    }
}

// Ready 는 필드를 그대로 꺼내므로 고정(pin)에 의존하지 않습니다.
impl<T> Unpin for Ready<T> {}

impl<T> Future for Ready<T> {
    type Output = T;

    fn poll(mut self: Pin<&mut Self>, _cx: &mut Context<'_>) -> Poll<T> {
        // Option 에서 값을 꺼내 Ready 로 반환합니다.
        Poll::Ready(self.0.take().expect("Ready 는 한 번만 완료됩니다"))
    }
}

/// 아주 작은 실행기: Future 를 Box::pin 으로 고정하고, 완료될 때까지 poll 합니다.
/// 실제 런타임은 waker 를 이용해 잠들었다가 이벤트가 오면 깨웁니다.
fn block_on<F: Future>(fut: F) -> F::Output {
    let mut fut = Box::pin(fut);
    let waker = Waker::noop();
    let mut cx = Context::from_waker(waker);
    loop {
        match fut.as_mut().poll(&mut cx) {
            Poll::Ready(value) => return value,
            Poll::Pending => std::thread::yield_now(),
        }
    }
}

fn main() {
    // 1) Ready Future 를 직접 poll 합니다.
    let waker = Waker::noop();
    let mut cx = Context::from_waker(waker);
    let mut ready = Ready::new(41);
    match Pin::new(&mut ready).poll(&mut cx) {
        Poll::Ready(value) => println!("1) 직접 poll 결과 = {value}"),
        Poll::Pending => println!("1) 예상과 달리 Pending"),
    }

    // 2) block_on 으로 Future 를 완료합니다.
    println!("2) block_on(Ready(42)) = {}", block_on(Ready::new(42)));

    // 3) async 블록도 Future 입니다. Box::pin 으로 고정해 실행합니다.
    let value = block_on(async {
        let a = 20;
        let b = 22;
        a + b
    });
    println!("3) async 블록 결과 = {value}");

    // 4) Future 는 poll 되기 전까지 아무 일도 하지 않습니다(지연 평가).
    let lazy = Ready::new("아직 실행 안 됨");
    println!("4) Future 생성만 하고 poll 하지 않음 → 출력 없음");
    println!("   이제 block_on: {}", block_on(lazy));

    // 5) Poll 은 Ready 또는 Pending 두 가지입니다.
    let poll: Poll<u8> = Poll::Ready(7);
    println!("5) Poll::Ready(7) = {poll:?}");
}
