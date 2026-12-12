// Future 의 상태 기계: Pending 을 여러 번 반환하고, 마지막에 Ready 가 됩니다.
// 실행: rustc --edition 2024 examples/02_state_machine.rs && ./02_state_machine

use std::cell::Cell;
use std::future::Future;
use std::pin::Pin;
use std::rc::Rc;
use std::task::{Context, Poll, Waker};

struct Countdown {
    remaining: u32,
    polls: Rc<Cell<u32>>,
}

impl Countdown {
    fn new(remaining: u32) -> (Self, Rc<Cell<u32>>) {
        let polls = Rc::new(Cell::new(0));
        (Countdown { remaining, polls: Rc::clone(&polls) }, polls)
    }
}

impl Future for Countdown {
    type Output = u32;

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<u32> {
        let this = self.as_mut().get_mut();
        this.polls.set(this.polls.get() + 1);
        if this.remaining == 0 {
            return Poll::Ready(this.polls.get());
        }
        this.remaining -= 1;
        if this.remaining == 0 {
            Poll::Ready(this.polls.get())
        } else {
            // "나중에 다시 poll 해 달라"고 waker 에 알립니다.
            // noop waker 는 아무 일도 하지 않으므로 block_on 이 직접 다시 poll 합니다.
            cx.waker().wake_by_ref();
            Poll::Pending
        }
    }
}

// async fn 의 상태 기계를 손으로 흉내 낸 Future 입니다.
enum State {
    Start(i32),
    Waiting(i32),
    Done,
}

struct Doubler {
    state: State,
}

impl Future for Doubler {
    type Output = i32;

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<i32> {
        let this = self.as_mut().get_mut();
        match this.state {
            State::Start(value) => {
                // 첫 poll: 일부만 진행하고 Pending.
                this.state = State::Waiting(value);
                cx.waker().wake_by_ref();
                Poll::Pending
            }
            State::Waiting(value) => {
                // 두 번째 poll: 완료.
                this.state = State::Done;
                Poll::Ready(value * 2)
            }
            State::Done => panic!("완료된 Future 를 다시 poll 하면 안 됩니다"),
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
    // 1) Countdown: 남은 횟수만큼 Pending, 마지막에 지금까지의 poll 횟수를 반환합니다.
    let (countdown, polls) = Countdown::new(3);
    let result = block_on(countdown);
    println!("1) Countdown 결과(poll 횟수) = {result}, 외부 카운터 = {}", polls.get());

    // 2) Doubler: Start → Waiting → Done 상태 전이.
    println!("2) Doubler(21) = {}", block_on(Doubler { state: State::Start(21) }));

    // 3) async 블록도 상태 기계로 컴파일됩니다. 중간에 .await 가 있으면 Pending 지점이 생깁니다.
    let value = block_on(async {
        let a = Countdown::new(2).0.await;
        let b = Doubler { state: State::Start(10) }.await;
        (a, b)
    });
    println!("3) async 블록 안의 두 Future = {value:?}");

    // 4) poll 횟수는 실행 환경에 따라 달라질 수 있습니다. 여기서는 결정적입니다.
    println!("4) Future 는 상태를 스스로 저장하므로 poll 사이에 진행 상황이 유지됩니다");
}
