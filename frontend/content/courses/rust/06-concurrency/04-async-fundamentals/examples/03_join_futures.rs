// 두 Future 를 동시에 진행하는 Join2 와, futures 크레이트의 join! 비교.
// 실행: rustc --edition 2024 examples/03_join_futures.rs && ./03_join_futures

use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll, Waker};

struct Ready<T>(Option<T>);

impl<T> Ready<T> {
    fn new(value: T) -> Self {
        Ready(Some(value))
    }
}

impl<T> Unpin for Ready<T> {}

impl<T> Future for Ready<T> {
    type Output = T;
    fn poll(mut self: Pin<&mut Self>, _cx: &mut Context<'_>) -> Poll<T> {
        Poll::Ready(self.0.take().unwrap())
    }
}

struct Join2<A: Future, B: Future> {
    a: A,
    b: B,
    out_a: Option<A::Output>,
    out_b: Option<B::Output>,
}

impl<A: Future, B: Future> Join2<A, B> {
    fn new(a: A, b: B) -> Self {
        Join2 { a, b, out_a: None, out_b: None }
    }
}

// Join2 는 필드를 이동해 꺼내므로 고정에 의존하지 않습니다.
impl<A: Future, B: Future> Unpin for Join2<A, B> {}

impl<A, B> Future for Join2<A, B>
where
    A: Future + Unpin,
    B: Future + Unpin,
{
    type Output = (A::Output, B::Output);

    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output> {
        let this = self.get_mut();
        if this.out_a.is_none() {
            if let Poll::Ready(value) = Pin::new(&mut this.a).poll(cx) {
                this.out_a = Some(value);
            }
        }
        if this.out_b.is_none() {
            if let Poll::Ready(value) = Pin::new(&mut this.b).poll(cx) {
                this.out_b = Some(value);
            }
        }
        match (this.out_a.take(), this.out_b.take()) {
            (Some(a), Some(b)) => Poll::Ready((a, b)),
            (a, b) => {
                // 아직 끝나지 않은 쪽은 다시 넣어 둡니다.
                this.out_a = a;
                this.out_b = b;
                Poll::Pending
            }
        }
    }
}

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
    // 1) 직접 만든 Join2 로 두 Future 를 동시에 poll 합니다.
    let (a, b) = block_on(Join2::new(Ready::new(10), Ready::new(32)));
    println!("1) Join2 결과 = ({a}, {b})");

    // 2) 순차 await 와 비교: join 은 두 Future 를 번갈아 poll 합니다.
    let sequential = block_on(async {
        let a = Ready::new(1).await;
        let b = Ready::new(2).await;
        (a, b)
    });
    println!("2) 순차 await 결과 = {sequential:?}");

    // 3) futures 크레이트의 join! 은 여러 Future 를 동시에 진행합니다.
    let joined = block_on(async {
        futures::join!(
            async {
                let x = 20;
                x + 1
            },
            async { 21 * 2 }
        )
    });
    println!("3) futures::join! 결과 = {joined:?}");

    // 4) join! 은 모든 Future 가 완료되어야 반환합니다.
    println!("4) join 은 모두 완료, select 는 먼저 완료된 것 하나를 고릅니다");
}
