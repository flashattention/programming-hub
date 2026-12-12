// 직접 만드는 미니 실행기: Future, poll, Waker
// 표준 라이브러리만으로 block_on 을 구현합니다.

use std::future::Future;
use std::pin::pin;
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::task::{Context, Poll, Wake, Waker};

// 깨어날 때마다 횟수를 세는 Waker 입니다.
struct CountingWake {
    wakes: AtomicUsize,
}

impl Wake for CountingWake {
    fn wake(self: Arc<Self>) {
        self.wakes.fetch_add(1, Ordering::SeqCst);
    }

    fn wake_by_ref(self: &Arc<Self>) {
        self.wakes.fetch_add(1, Ordering::SeqCst);
    }
}

// 3, 2, 1, 0 순서로 깨어나며 카운트다운하는 Future 입니다.
struct Countdown {
    remaining: u32,
    polls: Arc<AtomicUsize>,
}

impl Countdown {
    fn new(remaining: u32, polls: Arc<AtomicUsize>) -> Self {
        Self { remaining, polls }
    }
}

impl Future for Countdown {
    type Output = u32;

    fn poll(mut self: std::pin::Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<u32> {
        self.polls.fetch_add(1, Ordering::SeqCst);
        let this = self.as_mut().get_mut(); // Countdown 은 Unpin 입니다.
        if this.remaining == 0 {
            return Poll::Ready(0);
        }
        this.remaining -= 1;
        if this.remaining == 0 {
            return Poll::Ready(0);
        }
        // 지금은 즉시 다시 poll 할 수 있지만, 실제 실행기에서는 이 신호가 필요합니다.
        cx.waker().wake_by_ref();
        Poll::Pending
    }
}

fn block_on<F: Future>(future: F, wake: &Arc<CountingWake>) -> F::Output {
    let waker = Waker::from(Arc::clone(wake));
    let mut cx = Context::from_waker(&waker);
    let mut future = pin!(future);
    loop {
        match future.as_mut().poll(&mut cx) {
            Poll::Ready(value) => return value,
            Poll::Pending => {
                // 실제 실행기는 여기서 스레드를 재웁니다. 여기서는 바쁜 대기입니다.
            }
        }
    }
}

fn main() {
    let polls = Arc::new(AtomicUsize::new(0));
    let wake = Arc::new(CountingWake {
        wakes: AtomicUsize::new(0),
    });

    let result = block_on(Countdown::new(3, Arc::clone(&polls)), &wake);
    println!(
        "1) 결과={result}, poll={}, wake={}",
        polls.load(Ordering::SeqCst),
        wake.wakes.load(Ordering::SeqCst)
    );

    // 2) 이미 0 이면 첫 poll 에서 바로 Ready 입니다.
    let polls2 = Arc::new(AtomicUsize::new(0));
    let wake2 = Arc::new(CountingWake {
        wakes: AtomicUsize::new(0),
    });
    let result2 = block_on(Countdown::new(0, Arc::clone(&polls2)), &wake2);
    println!(
        "2) 결과={result2}, poll={}, wake={}",
        polls2.load(Ordering::SeqCst),
        wake2.wakes.load(Ordering::SeqCst)
    );

    // 3) async 블록도 Future 입니다. 같은 실행기로 돌릴 수 있습니다.
    let polls3 = Arc::new(AtomicUsize::new(0));
    let wake3 = Arc::new(CountingWake {
        wakes: AtomicUsize::new(0),
    });
    let sum = block_on(
        async {
            let a = Countdown::new(2, Arc::clone(&polls3)).await;
            let b = Countdown::new(1, Arc::clone(&polls3)).await;
            a + b
        },
        &wake3,
    );
    println!("3) async 블록 결과={sum}");
}
