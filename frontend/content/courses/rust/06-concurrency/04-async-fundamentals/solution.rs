// 정답: Future 상태 기계와 미니 실행기
//
// block_on, Ready 는 제공됩니다. 아래 Future/async 함수를 완성하세요.
// 지금은 즉시 완료되거나 0을 돌려주어 채점에서 실패합니다.
//
// 1. Countdown: remaining 이 0이 될 때까지 poll 마다 Pending 을 돌려주고,
//    마지막 poll 에서 지금까지의 poll 횟수(u32)를 Ready 로 돌려줍니다.
//    poll 할 때마다 polls 카운터를 1 올리고, Pending 전에 cx.waker().wake_by_ref() 를 호출하세요.
// 2. Join2: 두 Future<Output=i32> 를 동시에 poll 합니다. 둘 다 완료되면 (a, b) 를 Ready 로.
//    한쪽만 완료되면 그 결과를 저장하고 Pending 을 돌려줍니다.
//    (A, B 는 Unpin 바운드가 있습니다.)
// 3. discounted_total(prices, percent) -> u64 : percent% 할인한 합계. percent 는 100으로 제한.
// 4. first_over(values, threshold) -> Option<u64> : threshold 초과 첫 값.
// 5. run_pair(a, b) -> (i32, i32) : block_on(Join2::new(a, b)).

use std::cell::Cell;
use std::future::Future;
use std::pin::Pin;
use std::rc::Rc;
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
        Poll::Ready(self.0.take().expect("한 번만 완료"))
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
    type Output = i32;

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<i32> {
        let this = self.as_mut().get_mut();
        this.polls.set(this.polls.get() + 1);
        if this.remaining == 0 {
            return Poll::Ready(this.polls.get() as i32);
        }
        this.remaining -= 1;
        if this.remaining == 0 {
            Poll::Ready(this.polls.get() as i32)
        } else {
            cx.waker().wake_by_ref();
            Poll::Pending
        }
    }
}

struct Join2<A, B>
where
    A: Future<Output = i32>,
    B: Future<Output = i32>,
{
    a: A,
    b: B,
    out_a: Option<i32>,
    out_b: Option<i32>,
}

impl<A, B> Join2<A, B>
where
    A: Future<Output = i32>,
    B: Future<Output = i32>,
{
    fn new(a: A, b: B) -> Self {
        Join2 { a, b, out_a: None, out_b: None }
    }
}

impl<A, B> Unpin for Join2<A, B>
where
    A: Future<Output = i32>,
    B: Future<Output = i32>,
{
}

impl<A, B> Future for Join2<A, B>
where
    A: Future<Output = i32> + Unpin,
    B: Future<Output = i32> + Unpin,
{
    type Output = (i32, i32);

    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<(i32, i32)> {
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
        match (this.out_a, this.out_b) {
            (Some(a), Some(b)) => Poll::Ready((a, b)),
            _ => Poll::Pending,
        }
    }
}

async fn discounted_total(prices: &[u64], percent: u64) -> u64 {
    let percent = percent.min(100);
    prices.iter().map(|price| price * (100 - percent) / 100).sum()
}

async fn first_over(values: &[u64], threshold: u64) -> Option<u64> {
    values.iter().copied().find(|value| *value > threshold)
}

fn run_pair(a: Ready<i32>, b: Ready<i32>) -> (i32, i32) {
    block_on(Join2::new(a, b))
}

fn main() {
    // ---- 자가 채점
    // 0. 제공된 block_on / Ready
    assert_eq!(block_on(Ready::new(5)), 5, "block_on: Ready 값을 그대로 돌려줘야 합니다");

    // 1. Countdown
    let (countdown, polls) = Countdown::new(3);
    let result = block_on(countdown);
    assert_eq!(result, 3, "Countdown: 마지막 poll 에서 poll 횟수를 돌려줘야 합니다");
    assert_eq!(polls.get(), 3, "Countdown: remaining=3 이면 poll 은 3회입니다");
    let (zero, zero_polls) = Countdown::new(0);
    assert_eq!(block_on(zero), 1, "Countdown: remaining=0 이면 첫 poll 에 완료");
    assert_eq!(zero_polls.get(), 1, "Countdown: remaining=0 의 poll 횟수는 1");

    // 2. Join2
    assert_eq!(run_pair(Ready::new(1), Ready::new(2)), (1, 2), "Join2: 두 Ready 결과");
    let (left, left_polls) = Countdown::new(1);
    assert_eq!(
        block_on(Join2::new(left, Ready::new(9))),
        (1, 9),
        "Join2: 한쪽이 Pending 이어도 다른 쪽 결과를 보존해야 합니다"
    );
    assert_eq!(left_polls.get(), 1, "Join2: Pending Future 를 다시 poll 해야 합니다");

    // 3. discounted_total
    assert_eq!(block_on(discounted_total(&[1_000, 2_000], 10)), 2_700, "discounted_total: 10% 할인");
    assert_eq!(block_on(discounted_total(&[1_000, 2_000], 0)), 3_000, "discounted_total: 0% 할인");
    assert_eq!(block_on(discounted_total(&[1_000], 150)), 0, "discounted_total: percent 는 100으로 제한");
    assert_eq!(block_on(discounted_total(&[], 10)), 0, "discounted_total: 빈 입력");

    // 4. first_over
    assert_eq!(block_on(first_over(&[3, 8, 12, 20], 10)), Some(12), "first_over: 첫 초과 값");
    assert_eq!(block_on(first_over(&[3, 8], 10)), None, "first_over: 없으면 None");
    assert_eq!(block_on(first_over(&[], 0)), None, "first_over: 빈 입력");

    println!("✅ 모든 테스트 통과!");
}
