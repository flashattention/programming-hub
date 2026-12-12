---
title: "async/await 원리"
summary: "Future 트레이트와 poll, Pending/Ready, async 함수가 상태 기계로 변환되는 과정을 직접 구현하며 배웁니다. waker 와 실행기(executor)가 왜 필요한지, 스레드 기반 동시성과 무엇이 다른지 미니 block_on 으로 확인합니다."
duration: 60
level: 고급
tags: [rust, async, await, future, poll, executor, waker, state-machine]
requiresKey: false
objectives:
  - "Future 트레이트의 poll 시그니처와 Pending/Ready 의 의미를 설명할 수 있다"
  - "async 함수가 상태 기계로 컴파일되고 .await 가 Pending 지점을 만드는 과정을 설명할 수 있다"
  - "waker 와 실행기가 협력해 Future 를 완료시키는 구조를 미니 block_on 으로 구현할 수 있다"
  - "두 Future 를 동시에 진행하는 Join2 를 직접 작성하고 join 과 select 의 차이를 설명할 수 있다"
  - "async 가 적합한 작업과 스레드·rayon 이 적합한 작업을 구분하고, 블로킹 호출의 위험을 설명할 수 있다"
---

## 왜 필요한가요?

지금까지의 동시성은 스레드 기반이었습니다. 스레드는 강력하지만 비쌉니다. 스레드마다 스택과 커널 자원이 필요하고, 수만 개의 동시 연결을 스레드로 처리하면 메모리와 컨텍스트 스위치 비용이 감당하기 어렵습니다.

I/O 는 대부분의 시간을 기다립니다. 데이터베이스 응답, 파일 읽기, 네트워크 패킷을 기다리는 동안 CPU 는 놀고 있습니다. 이런 작업에 스레드를 하나씩 붙이면 "기다리는 스레드"가 수천 개 생깁니다.

**async/await** 는 기다리는 동안 다른 작업을 실행하는 방식입니다. `async fn` 은 실행을 잠시 멈추고(`Pending`) 다른 작업에 CPU 를 양보하며, 준비되면 멈춘 지점부터 재개합니다(`Ready`). 스레드 하나로 수천 개의 동시 작업을 관리할 수 있습니다.

Rust 의 async 는 다른 언어와 다릅니다. **런타임이 언어에 내장되어 있지 않습니다.** `Future` 는 표준 라이브러리에 있지만, 그것을 실행하는 executor(실행기)와 I/O 이벤트를 감시하는 reactor 는 크레이트(tokio, async-std 등)가 제공합니다. 그래서 "왜 async 코드를 그냥 실행하면 아무 일도 안 일어나는가"라는 질문이 나옵니다.

이번 강의에서는 Future 를 직접 구현하고, `poll` 을 손으로 호출하고, 작은 `block_on` 을 만들어 봅니다. 그 과정에서 async 가 마법이 아니라 **상태 기계 + 실행기 + waker**의 조합임을 이해합니다. 다음 강의의 tokio 실전이 훨씬 수월해집니다.

## 핵심 개념 1: Future 와 poll

`Future` 트레이트의 핵심은 메서드 하나입니다.

```rust
use std::future::Future;
use std::pin::Pin;
use std::task::{Context, Poll};

impl Future for MyFuture {
    type Output = u32;

    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output> {
        // ...
    }
}
```

`poll` 은 두 가지를 돌려줍니다.

- **`Poll::Ready(value)`**: 작업이 끝났고 `value` 가 결과입니다.
- **`Poll::Pending`**: 아직 끝나지 않았습니다. 나중에 다시 `poll` 해 달라는 뜻입니다.

중요한 성질이 있습니다.

- **Future 는 지연 평가됩니다.** 생성만 해서는 아무 일도 일어나지 않습니다. `poll` 을 호출해야 진행됩니다.
- **`poll` 은 여러 번 호출될 수 있습니다.** Pending 을 돌려준 Future 는 상태를 저장해 두고, 다음 poll 에서 이어서 진행해야 합니다.
- **완료 후 다시 poll 하면 안 됩니다.** `Ready` 를 돌려준 Future 를 또 poll 하면 패닉하거나 UB 가 될 수 있습니다. 실행기는 완료된 Future 를 다시 poll 하지 않습니다.
- **`Pin<&mut Self>`**: Future 가 자기 자신을 가리키는 참조를 가질 수 있어, 메모리에서 이동하지 않도록 고정합니다. `async fn` 이 만드는 Future 는 보통 `!Unpin` 입니다.

간단한 Future 를 직접 만들어 봅시다.

```rust
struct Ready<T>(Option<T>);

impl<T> Future for Ready<T> {
    type Output = T;
    fn poll(mut self: Pin<&mut Self>, _cx: &mut Context<'_>) -> Poll<T> {
        Poll::Ready(self.0.take().unwrap())
    }
}
```

`Ready` 는 첫 poll 에서 즉시 완료됩니다. `Option::take` 로 값을 꺼내 두 번 poll 해도 안전하게 만듭니다.

## 핵심 개념 2: async fn 은 상태 기계다

`async fn` 은 컴파일러가 Future 를 구현한 구조체로 바꿉니다. 함수 본문의 `.await` 지점마다 상태가 나뉩니다.

```rust
async fn load_and_total(id: u32) -> u64 {
    let price = fetch_price(id).await;   // 상태 1
    let tax = fetch_tax().await;         // 상태 2
    price + tax
}
```

컴파일러는 대략 다음과 같은 상태 기계를 만듭니다(의사 코드).

```rust
enum LoadAndTotal {
    Start { id: u32 },
    WaitingPrice { price_future: FetchPrice },
    WaitingTax { price: u64, tax_future: FetchTax },
    Done,
}
```

`poll` 이 호출될 때마다 현재 상태를 보고, 내부 Future 를 poll 합니다. Pending 이면 상태를 저장하고 Pending 을 반환합니다. 다음 poll 에서는 저장한 지점부터 이어서 진행합니다. `.await` 는 "이 Future 가 완료될 때까지 이 함수의 실행을 중단하라"는 문법입니다.

이 변환 덕분에 async 코드는 **동기 코드처럼 읽히지만, 실행은 조각조각 나뉩니다.** `load_and_total` 은 `fetch_price` 가 Pending 인 동안 스레드를 붙잡지 않습니다. 실행기는 그 시간에 다른 Future 를 poll 합니다.

`Pin` 이 필요한 이유도 여기 있습니다. 상태 기계는 자기 안에 내부 Future 를 저장하고, 그 Future 를 가리키는 참조를 가질 수 있습니다. 상태 기계가 메모리에서 이동하면 자기 참조가 깨지므로, `Pin` 으로 주소를 고정합니다. 대부분의 async 코드는 `Box::pin` 이나 런타임의 `spawn` 이 이 고정을 대신 처리합니다.

```mermaid
stateDiagram-v2
    [*] --> Start
    Start --> WaitingPrice: poll, fetch_price 시작
    WaitingPrice --> WaitingPrice: Pending
    WaitingPrice --> WaitingTax: price 완료
    WaitingTax --> WaitingTax: Pending
    WaitingTax --> Done: tax 완료
    Done --> [*]: Ready(price + tax)
```

> [!NOTE]
> `async fn` 을 호출해도 본문은 실행되지 않습니다. 반환된 Future 를 `poll` 하거나 `.await` 해야 실행됩니다. "async 함수를 호출했는데 로그가 안 찍힌다"는 대부분 이 지연 평가 때문입니다.

▶ 오른쪽 IDE의 `examples/02_state_machine.rs` 를 실행해 보세요. Pending 을 여러 번 반환하는 `Countdown`, `Start → Waiting → Done` 상태 전이를 하는 `Doubler`, async 블록 안의 두 Future 를 확인할 수 있습니다.

## 핵심 개념 3: waker 와 실행기

Future 는 "언제 다시 poll 해야 하는지"를 스스로 알 수 없습니다. 네트워크 응답이 도착했는지, 타이머가 끝났는지는 외부 이벤트입니다. 그래서 `poll` 은 `Context` 를 받고, 그 안에 **waker** 가 들어 있습니다.

- Future 가 Pending 을 반환하기 전에 `cx.waker().wake_by_ref()` 를 호출하면, 실행기에게 "이 작업을 다시 poll 할 준비가 됐다"고 알립니다.
- 실행기는 waker 를 통해 작업을 깨우고, 준비된 작업 큐에 넣습니다.
- I/O reactor 는 소켓·타이머 이벤트를 감시하다가, 준비되면 해당 waker 를 호출합니다.

실행기(executor)의 기본 루프는 다음과 같습니다.

```text
loop {
    while let Some(task) = ready_queue.pop() {
        task.poll(waker);
    }
    wait_for_event(); // 이벤트가 오면 깨어남
}
```

`block_on` 은 이 루프의 가장 단순한 형태입니다. Future 하나를 계속 poll 하고, Pending 이면 잠시 양보합니다.

```rust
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
```

`Waker::noop()` 은 아무 일도 하지 않는 waker 입니다. 즉시 완료되는 Future 나, Pending 을 돌려주지만 곧바로 다시 poll 해도 되는 Future 에는 충분합니다. 실제 I/O Future 는 noop waker 로는 깨어나지 않으므로, tokio 같은 런타임이 진짜 waker 와 reactor 를 제공합니다.

```mermaid
flowchart LR
    A["Future::poll"] --> B{"Ready?"}
    B -- 예 --> C["결과 반환"]
    B -- 아니오 --> D["Pending + waker 등록"]
    D --> E["실행기: 다른 작업 실행"]
    E --> F["I/O 이벤트 · 타이머"]
    F --> G["waker.wake()"]
    G --> H["준비 큐에 다시 넣음"]
    H --> A
```

> [!IMPORTANT]
> async 코드를 `block_on` 없이, 또는 런타임 없이 그냥 호출하면 아무 일도 일어나지 않습니다. `#[tokio::main]` 이 하는 일이 바로 런타임을 만들고 Future 를 실행하는 것입니다.

## 핵심 개념 4: 동시성과 병렬성, join과 select

async 는 **동시성(concurrency)** 을 제공합니다. 여러 작업이 번갈아 진행되지만, 한 시점에 CPU 를 쓰는 작업은 하나일 수 있습니다. **병렬성(parallelism)** 은 여러 코어에서 실제로 동시에 실행되는 것이고, 이는 스레드·rayon 의 영역입니다.

- I/O 대기가 많은 작업: async (적은 스레드로 많은 연결)
- CPU 계산이 많은 작업: 스레드/rayon (코어 활용)
- 둘 다 필요하면 async 런타임 안에서 `spawn_blocking`/`rayon` 으로 계산을 위임

여러 Future 를 조합하는 방법은 두 가지입니다.

- **join**: 모든 Future 가 완료될 때까지 기다리고 결과를 모읍니다.
- **select**: 먼저 완료된 하나를 골라 처리하고 나머지는 취소합니다.

`futures` 크레이트의 `join!`/`select!`, tokio 의 `join!`/`select!` 가 이 역할을 합니다. 직접 구현하려면 두 Future 를 모두 poll 하고, 각각의 결과를 저장하는 구조가 필요합니다.

```rust
struct Join2<A: Future, B: Future> {
    a: A,
    b: B,
    out_a: Option<A::Output>,
    out_b: Option<B::Output>,
}
```

`poll` 에서 a 와 b 를 각각 poll 하고, 둘 다 `Some` 이 되면 `Ready((a, b))` 를 돌려줍니다. 한쪽만 완료되면 그 결과를 저장하고 `Pending` 을 돌려줍니다. 다음 poll 에서 완료된 쪽은 건너뛰고 나머지를 poll 합니다.

▶ 오른쪽 IDE의 `examples/03_join_futures.rs` 를 실행해 보세요. 직접 만든 `Join2`, 순차 await, `futures::join!` 을 비교할 수 있습니다.

## 핵심 개념 5: async 의 비용과 함정

async 는 공짜가 아닙니다. Future 는 상태 기계이므로 크기가 커질 수 있고, `Box::pin` 은 힙 할당입니다. `.await` 마다 상태 저장과 분기가 생깁니다. 그래도 I/O 대기에는 큰 이득입니다.

**블로킹 호출을 async 안에서 하지 마세요.** `std::thread::sleep`, 동기 파일 I/O, 동기 HTTP 클라이언트, 무거운 CPU 계산은 실행기 스레드를 붙잡습니다. 한 작업이 블록하면 같은 스레드의 다른 수천 작업이 멈춥니다.

```rust
// 나쁜 예: 실행기 스레드를 3초간 붙잡음
async fn bad() {
    std::thread::sleep(std::time::Duration::from_secs(3));
}

// 좋은 예: 런타임의 타이머
async fn good() {
    tokio::time::sleep(std::time::Duration::from_secs(3)).await;
}
```

CPU 계산은 `tokio::task::spawn_blocking` 이나 rayon 으로 넘깁니다. 파일 I/O 는 런타임의 비동기 API 를 씁니다.

**async 는 취소 가능성을 설계해야 합니다.** Future 가 drop 되면 진행 중이던 작업이 중단됩니다. `select!` 에서 진 쪽은 drop 되므로, 중간 상태가 일관적인지 확인해야 합니다. "송금을 시작했는데 취소되어 절반만 반영" 같은 문제를 피하려면, 취소 지점을 명확히 하고 트랜잭션·멱등성을 설계합니다. 이 주제는 tokio 강의에서 더 자세히 다룹니다.

**async 함수는 기본적으로 `Send` 가 아닐 수 있습니다.** 런타임이 작업을 다른 스레드로 옮기려면 Future 가 `Send` 여야 합니다. `Rc` 를 `.await` 너머로 들고 있으면 `Send` 가 아니게 되어 `spawn` 이 거부됩니다. 이때 `Arc` 로 바꾸거나, `.await` 전에 `Rc` 사용을 끝냅니다.

## 핵심 개념 6: 언제 async 를 쓰지 말아야 하나

async 는 모든 문제의 해답이 아닙니다.

| 상황 | 권장 |
|---|---|
| 수천 개의 동시 네트워크 연결 | async + tokio |
| CPU 100% 계산, 큰 배열 처리 | 스레드/rayon |
| 짧은 CLI 작업 | 동기 코드 |
| 파일 몇 개 읽기 | 동기 또는 스레드 |
| 요청-응답 서버 | async + tokio (I/O 중심이면) |
| 배치 데이터 변환 | rayon |

async 런타임은 복잡성과 디버깅 비용을 추가합니다. 스택 트레이스가 비동기 경계를 넘으면 읽기 어려워지고, 블로킹 하나가 전체를 멈출 수 있습니다. I/O 동시성이 정말 필요한지, 스레드 풀로 충분한지 먼저 따져야 합니다.

## 실무에서는

- **런타임을 하나만 만듭니다.** `#[tokio::main]` 은 진입점에서 한 번. 라이브러리 함수 안에서 런타임을 새로 만들지 않습니다.
- **블로킹을 격리합니다.** 동기 라이브러리는 `spawn_blocking`, CPU 계산은 rayon/스레드 풀로. async 함수 안에서 `std::thread::sleep` 을 쓰지 않습니다.
- **`spawn` 에는 `Send + 'static` 이 필요합니다.** 빌린 데이터는 `Arc` 로 소유하거나, scoped task(tokio 의 `JoinSet`/`scope`)를 씁니다.
- **취소 안전성을 검토합니다.** `select!` 에서 패배한 Future 는 drop 됩니다. 공유 상태를 중간에 바꾸는 Future 는 취소되어도 일관적이어야 합니다.
- **타임아웃을 겁니다.** 외부 I/O 는 언제든 느려질 수 있습니다. `timeout` 으로 상한을 두고, 재시도·서킷 브레이커를 설계합니다.
- **Future 를 직접 구현할 때는 `Pin` 규칙을 지킵니다.** `get_mut` 은 `Unpin` 일 때만, 그 외에는 안전한 projection 도구를 씁니다. 완료 후 재-poll 을 피합니다.
- **관측을 넣습니다.** 작업 수, 큐 대기 시간, poll 횟수, 블로킹 시간을 메트릭으로 남깁니다. async 버그는 타이밍에 숨어 있습니다.
- **테스트는 런타임과 시간을 제어합니다.** tokio 의 `start_paused` 로 타이머를 즉시 진행시키고, 결정적인 순서를 만듭니다.

## 정리

- `Future::poll` 은 `Poll::Ready(value)` 또는 `Poll::Pending` 을 돌려줍니다. Future 는 poll 되기 전까지 아무 일도 하지 않습니다.
- `async fn` 은 `.await` 지점마다 상태를 나눈 상태 기계로 컴파일됩니다. `Pin` 은 자기 참조 상태 기계가 이동하지 않도록 고정합니다.
- waker 는 "다시 poll 해 달라"는 신호이고, 실행기는 준비된 작업을 poll 하는 루프입니다. I/O reactor 가 이벤트를 waker 에 연결합니다.
- `block_on` 은 가장 단순한 실행기입니다. 실제 I/O 에는 tokio 같은 런타임이 필요합니다.
- join 은 모두 완료를 기다리고, select 는 먼저 완료된 하나를 고릅니다. 진 쪽 Future 는 drop 되므로 취소 안전성을 고려합니다.
- async 는 I/O 동시성에, 스레드/rayon 은 CPU 병렬성에 적합합니다. async 안의 블로킹 호출은 실행기 전체를 멈춥니다.
- async 런타임은 복잡성을 더합니다. 정말 필요한지 먼저 판단합니다.

## 다음 강의 예고

다음 강의 [tokio](/courses/rust/06-concurrency/05-tokio)에서는 실전 async 런타임을 다룹니다. `#[tokio::main]`, `tokio::spawn` 과 `JoinSet`, `select!`, mpsc/oneshot/broadcast/watch 채널, `timeout` 과 취소 안전성, `spawn_blocking` 을 주문 처리 서비스 실습으로 익힙니다. 이번 강의에서 만든 미니 실행기의 개념이 실제 런타임에서 어떻게 확장되는지 확인합니다.

## 더 읽을거리

- [Asynchronous Programming in Rust (공식 async book)](https://rust-lang.github.io/async-book/)
- [std::future::Future 문서](https://doc.rust-lang.org/std/future/trait.Future.html)
- [std::task::Waker 문서](https://doc.rust-lang.org/std/task/struct.Waker.html)
- [futures crate 문서](https://docs.rs/futures/latest/futures/)
- [Tokio tutorial](https://tokio.rs/tokio/tutorial)
