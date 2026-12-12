// 실습: Future 와 Stream 의 poll 을 직접 구현하기
//
// 지금 코드는 컴파일은 되지만 자가 채점에서 실패합니다. TODO 를 채우세요.
// 구조체 필드와 채점 구역은 바꾸지 마세요.
//
// 1. Countdown::poll
//    - 호출될 때마다 polls 를 1 증가시킵니다.
//    - remaining 이 0 이면 Poll::Ready(0).
//    - 아니면 remaining 을 1 줄이고, 아직 0 이 아니면
//      cx.waker().wake_by_ref() 를 호출한 뒤 Poll::Pending.
//    - 줄인 결과가 0 이 되면 그 호출에서 Poll::Ready(0).
//    예) Countdown::new(3) → poll 3회, wake 2회, 결과 0
//
// 2. PageStream::poll_next
//    - 호출될 때마다 polls 를 1 증가시킵니다.
//    - index 가 pages.len() 이상이면 Poll::Ready(None).
//    - 아니면 pages[index] 를 clone 해서 index 를 1 늘리고 Ready(Some(page)).
//
// 힌트: 두 타입 모두 Unpin 이므로 self.as_mut().get_mut() 으로 &mut Self 를 얻습니다.

use futures::{Stream, StreamExt};
use std::future::Future;
use std::pin::Pin;
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::task::{Context, Poll, Wake, Waker};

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

fn block_on<F: Future>(future: F, wake: &Arc<CountingWake>) -> F::Output {
    let waker = Waker::from(Arc::clone(wake));
    let mut cx = Context::from_waker(&waker);
    let mut future = std::pin::pin!(future);
    loop {
        match future.as_mut().poll(&mut cx) {
            Poll::Ready(value) => return value,
            Poll::Pending => {}
        }
    }
}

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

    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<u32> {
        // TODO: polls 증가, remaining 처리, wake_by_ref
        let _ = cx;
        Poll::Ready(0)
    }
}

struct PageStream {
    pages: Vec<Vec<u32>>,
    index: usize,
    polls: Arc<AtomicUsize>,
}

impl PageStream {
    fn new(pages: Vec<Vec<u32>>, polls: Arc<AtomicUsize>) -> Self {
        Self {
            pages,
            index: 0,
            polls,
        }
    }
}

impl Stream for PageStream {
    type Item = Vec<u32>;

    fn poll_next(mut self: Pin<&mut Self>, _cx: &mut Context<'_>) -> Poll<Option<Self::Item>> {
        // TODO: polls 증가, 페이지 반환 또는 None
        Poll::Ready(None)
    }
}

fn main() {
    // ---- 자가 채점
    let polls = Arc::new(AtomicUsize::new(0));
    let wake = Arc::new(CountingWake {
        wakes: AtomicUsize::new(0),
    });
    let result = block_on(Countdown::new(3, Arc::clone(&polls)), &wake);
    assert_eq!(result, 0, "Countdown(3): 최종 결과는 0");
    assert_eq!(
        polls.load(Ordering::SeqCst),
        3,
        "Countdown(3): Ready 까지 세 번 poll 되어야 합니다"
    );
    assert_eq!(
        wake.wakes.load(Ordering::SeqCst),
        2,
        "Countdown(3): Pending 을 반환한 두 번만 wake 해야 합니다"
    );

    let polls0 = Arc::new(AtomicUsize::new(0));
    let wake0 = Arc::new(CountingWake {
        wakes: AtomicUsize::new(0),
    });
    assert_eq!(
        block_on(Countdown::new(0, Arc::clone(&polls0)), &wake0),
        0,
        "Countdown(0): 즉시 Ready"
    );
    assert_eq!(
        polls0.load(Ordering::SeqCst),
        1,
        "Countdown(0): poll 은 한 번"
    );
    assert_eq!(
        wake0.wakes.load(Ordering::SeqCst),
        0,
        "Countdown(0): Ready 면 wake 하지 않습니다"
    );

    let stream_polls = Arc::new(AtomicUsize::new(0));
    let stream = PageStream::new(
        vec![vec![1, 2], vec![3, 4], vec![5]],
        Arc::clone(&stream_polls),
    );
    let pages: Vec<Vec<u32>> = block_on(stream.collect(), &Arc::new(CountingWake {
        wakes: AtomicUsize::new(0),
    }));
    assert_eq!(
        pages,
        vec![vec![1, 2], vec![3, 4], vec![5]],
        "PageStream: 페이지를 순서대로 반환"
    );
    assert_eq!(
        stream_polls.load(Ordering::SeqCst),
        4,
        "PageStream: 페이지 3개 + None 까지 네 번 poll"
    );

    let empty_polls = Arc::new(AtomicUsize::new(0));
    let empty = PageStream::new(Vec::new(), Arc::clone(&empty_polls));
    let empty_pages: Vec<Vec<u32>> = block_on(empty.collect(), &Arc::new(CountingWake {
        wakes: AtomicUsize::new(0),
    }));
    assert!(empty_pages.is_empty(), "PageStream: 빈 스트림");
    assert_eq!(
        empty_polls.load(Ordering::SeqCst),
        1,
        "PageStream: 빈 스트림은 한 번 poll 하고 None"
    );

    println!("✅ 모든 테스트 통과!");
}
