// Stream 과 async trait: 비동기 인터페이스를 직접 다루기
// futures 크레이트의 Stream/StreamExt 와 async-trait 로 dyn 호환 비동기 트레이트를 만듭니다.

use async_trait::async_trait;
use futures::executor::block_on;
use futures::{Stream, StreamExt};
use std::pin::Pin;
use std::task::{Context, Poll};

// 페이지 단위로 데이터를 돌려주는 Stream 입니다.
struct PageStream {
    pages: Vec<Vec<u32>>,
    index: usize,
}

impl PageStream {
    fn new(pages: Vec<Vec<u32>>) -> Self {
        Self { pages, index: 0 }
    }
}

impl Stream for PageStream {
    type Item = Vec<u32>;

    fn poll_next(mut self: Pin<&mut Self>, _cx: &mut Context<'_>) -> Poll<Option<Self::Item>> {
        let this = self.as_mut().get_mut(); // PageStream 은 Unpin
        if this.index >= this.pages.len() {
            return Poll::Ready(None);
        }
        let page = this.pages[this.index].clone();
        this.index += 1;
        Poll::Ready(Some(page))
    }
}

// async fn 을 가진 트레이트는 기본적으로 dyn 호환이 아닙니다.
// async-trait 는 메서드를 Box<dyn Future> 로 바꿔 dyn 사용을 가능하게 합니다.
#[async_trait]
trait PageRepo {
    async fn fetch(&self, page: usize) -> Vec<u32>;
    fn name(&self) -> &str;
}

struct InMemory {
    rows: Vec<u32>,
}

#[async_trait]
impl PageRepo for InMemory {
    async fn fetch(&self, page: usize) -> Vec<u32> {
        self.rows.iter().skip(page * 3).take(3).copied().collect()
    }

    fn name(&self) -> &str {
        "memory"
    }
}

struct Doubling {
    inner: Box<dyn PageRepo + Send + Sync>,
}

#[async_trait]
impl PageRepo for Doubling {
    async fn fetch(&self, page: usize) -> Vec<u32> {
        self.inner
            .fetch(page)
            .await
            .into_iter()
            .map(|value| value * 2)
            .collect()
    }

    fn name(&self) -> &str {
        "doubling"
    }
}

async fn total_pages(repo: &dyn PageRepo, pages: usize) -> usize {
    let mut total = 0;
    for page in 0..pages {
        total += repo.fetch(page).await.len();
    }
    total
}

fn main() {
    let stream = PageStream::new(vec![vec![1, 2], vec![3, 4], vec![5]]);
    let all: Vec<Vec<u32>> = block_on(stream.collect());
    println!("1) Stream 수집: {all:?}");

    let repo = InMemory {
        rows: (1..=7).collect(),
    };
    let loaded = block_on(async { total_pages(&repo, 3).await });
    println!("2) 트레이트 객체로 읽은 행 수: {loaded}");

    let doubled = Doubling {
        inner: Box::new(InMemory {
            rows: (1..=6).collect(),
        }),
    };
    let values = block_on(async { doubled.fetch(1).await });
    println!("3) 합성된 저장소({}) 2페이지: {values:?}", doubled.name());

    // 4) Stream 은 지연 평가됩니다. 소비하지 않으면 poll_next 도 호출되지 않습니다.
    let mut lazy = PageStream::new(vec![vec![9]]);
    println!("4) 소비 전 index={}", lazy.index);
    let first = block_on(async { lazy.next().await });
    println!("   첫 페이지={first:?}, 소비 후 index={}", lazy.index);
}
