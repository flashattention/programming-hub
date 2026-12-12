---
title: "Pin과 async 내부"
summary: "async fn 이 컴파일되는 상태 기계와 자기 참조 구조체의 문제를 이해하고, Pin·Unpin 이 왜 필요한지 배웁니다. Future 와 Stream 을 직접 구현하고 Waker 기반 미니 실행기를 만들며 async trait 의 동적 디스패치까지 확인합니다."
duration: 70
level: 고급
tags: [rust, async, pin, unpin, future, stream, waker, executor]
requiresKey: false
objectives:
  - "Future 의 poll 계약과 Waker 가 실행기와 협력하는 방식을 설명할 수 있다"
  - "async fn 이 자기 참조 상태 기계로 변환되는 과정과 이동이 위험한 이유를 설명할 수 있다"
  - "Pin·Unpin·PhantomPinned 를 사용해 주소 고정이 필요한 값을 안전하게 다룰 수 있다"
  - "Stream 과 async trait 을 구현하고 dyn 호환 여부를 판단할 수 있다"
  - "Waker 를 이용한 미니 실행기를 만들어 비동기 작업을 완료시킬 수 있다"
---

## 왜 필요한가요?

`async fn` 을 쓰면 비동기 코드를 동기 코드처럼 읽을 수 있습니다. 하지만 컴파일러가 이 함수를 어떻게 바꾸는지 모르면, 이상한 오류 앞에서 손을 놓게 됩니다. "future cannot be sent between threads safely", "`self` has an incompatible type", "borrowed data escapes outside of method" 같은 메시지가 대표적입니다. 이 오류들은 대부분 async 상태 기계와 `Pin` 의 규칙에서 나옵니다.

비동기 함수는 호출 즉시 실행되지 않습니다. `Future` 라는 값이 만들어지고, 실행기가 `poll` 을 호출할 때 조금씩 진행됩니다. 함수 중간의 `.await` 마다 상태를 저장해야 하므로, 컴파일러는 함수 전체를 **상태 기계(state machine)** 로 바꿉니다. 이 상태 기계는 자기 자신의 지역 변수를 가리키는 포인터를 가질 수 있습니다. 바로 **자기 참조(self-referential)** 구조입니다.

자기 참조 값이 메모리에서 이동하면 포인터가 엉뚱한 곳을 가리키게 됩니다. Rust 는 이 문제를 `Pin` 이라는 타입으로 해결합니다. "이 값은 이동하지 않는다"는 약속을 타입 시스템에 넣은 것입니다. 이번 강의에서는 `Future` 의 계약, `Pin`/`Unpin` 의 의미, `Stream` 과 async trait, 그리고 직접 만든 미니 실행기까지 살펴봅니다.

## 핵심 개념 1: Future 는 poll 하나짜리 트레이트

`Future` 의 정의는 단순합니다.

```rust
pub trait Future {
    type Output;
    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output>;
}

pub enum Poll<T> {
    Ready(T),
    Pending,
}
```

`poll` 은 진행할 수 있는 만큼 진행하고, 끝났으면 `Ready(출력)`, 아직이면 `Pending` 을 돌려줍니다. `Pending` 을 돌려줄 때는 **나중에 다시 깨워 달라**는 정보를 `cx.waker()` 에 등록해야 합니다. 실행기는 이 `Waker` 를 받아 두었다가 이벤트가 오면 `wake()` 를 호출하고, 그때 다시 `poll` 합니다.

```rust
fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output> {
    match self.try_read() {
        Some(bytes) => Poll::Ready(bytes),
        None => {
            self.register_waker(cx.waker());
            Poll::Pending
        }
    }
}
```

`Pending` 을 반환하면서 wake 를 등록하지 않으면, 실행기는 영원히 다시 poll 하지 않습니다. 작업이 멈춘 것처럼 보이는 "조용한 교착"이 생깁니다. 반대로 필요 없는데도 계속 `wake_by_ref()` 를 호출하면 바쁜 대기(busy loop)가 되어 CPU 를 태웁니다.

> [!IMPORTANT]
> `poll` 은 언제든 다시 호출될 수 있고, 한 번에 여러 번 호출될 수도 있습니다. `Pending` 을 반환한 뒤 상태를 잃지 않도록 모든 진행 상황을 `self` 에 저장해야 합니다. `poll` 안에서 블로킹 I/O 를 호출하면 실행기 스레드 전체가 멈춥니다.

`async fn` 과 `async` 블록은 이 트레이트를 구현한 값으로 컴파일됩니다. 그래서 `async` 함수를 호출해도 본문은 실행되지 않고, `Future` 값만 만들어집니다. 실행기가 필요하다는 말이 여기서 나옵니다.

## 핵심 개념 2: async fn 은 자기 참조 상태 기계다

다음 코드를 봅시다.

```rust
async fn load_profile(id: u64) -> String {
    let name = fetch_name(id).await;
    let greeting = format!("안녕하세요, {name}");
    save_log(&greeting).await;
    greeting
}
```

컴파일러는 대략 다음과 같은 상태 기계를 만듭니다.

```rust
enum LoadProfile {
    Start { id: u64 },
    AfterName { name: String },
    AfterLog { greeting: String },
    Done,
}
```

`AfterName` 상태에서는 `name` 이 지역 변수로 저장됩니다. 뒤에서 `greeting` 이 `name` 을 빌리거나, `save_log(&greeting)` 이 `greeting` 을 빌린 채 `.await` 를 만나면, 상태 기계는 **자기 필드를 가리키는 참조**를 들고 있게 됩니다.

```mermaid
flowchart LR
    F["LoadProfile future"] --> N["필드: name (String)"]
    F --> G["필드: greeting (String)"]
    F --> R["필드: &greeting (포인터)"]
    R -. "같은 구조체 내부를 가리킴" .-> G
```

이 값이 메모리에서 다른 주소로 복사되면 `&greeting` 은 이전 주소를 가리킵니다. 그 주소의 메모리는 이미 해제되었거나 다른 값이 들어갔을 수 있습니다. 안전한 Rust 에서는 참조가 유효하지 않게 되는 순간이 없어야 하므로, 컴파일러는 자기 참조 future 를 함부로 이동하지 못하게 막습니다.

`Future::poll` 이 `Pin<&mut Self>` 를 받는 이유가 여기 있습니다. `Pin` 은 "이 값의 주소가 poll 하는 동안 바뀌지 않는다"는 보장을 타입으로 표현합니다. `async fn` 이 만든 future 는 보통 `!Unpin` 이라 스택에서 자유롭게 이동할 수 없고, `Box::pin` 이나 `tokio::spawn` 처럼 고정된 자리에 두어야 합니다.

## 핵심 개념 3: Pin 과 Unpin

`Pin<P>` 는 포인터 `P` 를 감싸는 래퍼입니다. `Pin<&mut T>`, `Pin<Box<T>>`, `Pin<&T>` 형태로 씁니다. `Pin` 자체는 크기가 늘지 않습니다. `Pin<Box<T>>` 는 `Box<T>` 와 같은 크기입니다.

`Pin` 의 핵심 규칙은 **`T: Unpin` 이 아니면 `&mut T` 를 안전하게 꺼낼 수 없다**는 것입니다. `&mut T` 를 꺼낼 수 있으면 `std::mem::swap` 이나 `mem::replace` 로 값을 이동시킬 수 있기 때문입니다.

```rust
let mut value = String::from("hello");
let pinned: Pin<&mut String> = Pin::new(&mut value); // String: Unpin
```

`Unpin` 은 "이동해도 안전하다"는 자동 트레이트입니다. 대부분의 타입(`u32`, `String`, `Vec<T>`, 우리가 만든 평범한 구조체)은 자동으로 `Unpin` 입니다. `async fn` 이 만든 future, `PhantomPinned` 를 포함한 구조체는 `!Unpin` 입니다.

```rust
use std::marker::PhantomPinned;
use std::pin::Pin;

struct SelfRef {
    data: Vec<u8>,
    _pin: PhantomPinned,
}

let mut value = SelfRef { data: vec![1], _pin: PhantomPinned };
// let _ = Pin::new(&mut value); // E0277: PhantomPinned cannot be unpinned

let pinned = Box::pin(value);      // 힙에 두고 주소 고정
let _: Pin<Box<SelfRef>> = pinned;
```

`Box::pin(value)` 는 값을 힙으로 옮긴 뒤 그 주소를 고정합니다. `Pin<Box<T>>` 자체를 다른 변수로 옮겨도 힙의 `T` 주소는 그대로입니다. 스택 값을 고정하려면 `pin!` 매크로를 씁니다.

```rust
use std::pin::pin;

let future = async { 42 };
let mut future = pin!(future);     // 스택에 고정, Shadowing 으로 재사용 방지
```

`pin!` 은 값을 감싼 `Pin<&mut T>` 를 돌려주고, 원래 변수를 다시 쓰지 못하도록 섀도잉합니다. `tokio::select!` 나 `futures::join!` 같은 매크로가 내부에서 쓰는 방식입니다.

### Pin projection

구조체 안에 `Pin<Box<Inner>>` 필드가 있으면, 바깥 구조체를 pin 한 뒤 그 필드에 접근하는 **pin projection** 이 필요합니다. 필드를 `&mut` 로 꺼내면 안 되기 때문입니다.

```rust
struct Connection {
    id: u32,
    buffer: Vec<u8>,
    _pin: PhantomPinned,
}

impl Connection {
    // 안전한 projection: 고정이 필요 없는 필드만 &mut 로 노출
    fn buffer_mut(self: Pin<&mut Self>) -> &mut Vec<u8> {
        // SAFETY: buffer 는 이동에 민감한 데이터를 담지 않습니다.
        unsafe { &mut self.get_unchecked_mut().buffer }
    }
}
```

`get_unchecked_mut` 는 `unsafe` 입니다. "이 필드를 꺼내도 구조체의 다른 자기 참조가 깨지지 않는다"는 불변식을 개발자가 보장해야 합니다. 실무에서는 `pin-project` 크레이트의 매크로로 이 `unsafe` 를 감추는 경우가 많습니다. 이 샌드박스에는 없으므로, 직접 구현할 때는 projection 대상 필드와 이유를 주석으로 남기세요.

> [!WARNING]
> `Pin<&mut T>` 에서 `&mut T` 를 꺼내는 안전한 방법은 `T: Unpin` 일 때뿐입니다. `unsafe` 로 꺼낸 뒤 값을 이동시키면 future 의 내부 포인터가 깨져 정의되지 않은 동작이 됩니다. 컴파일러가 막아 주지 않는 영역이므로 불변식을 문서화해야 합니다.

## 핵심 개념 4: Stream 과 async trait

`Stream` 은 비동기 이터레이터입니다. `futures` 크레이트에 정의되어 있습니다.

```rust
pub trait Stream {
    type Item;
    fn poll_next(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Option<Self::Item>>;
}
```

`Iterator::next` 가 즉시 값을 돌려주는 반면, `poll_next` 는 `Pending` 을 돌려줄 수 있습니다. `StreamExt` 는 `next`, `map`, `filter`, `collect` 같은 어댑터를 제공합니다. `tokio_stream` 은 tokio 환경에서 같은 트레이트를 다시 내보냅니다.

```rust
impl Stream for PageStream {
    type Item = Vec<u32>;

    fn poll_next(mut self: Pin<&mut Self>, _cx: &mut Context<'_>) -> Poll<Option<Self::Item>> {
        let this = self.as_mut().get_mut(); // PageStream: Unpin
        if this.index >= this.pages.len() {
            return Poll::Ready(None);
        }
        let page = this.pages[this.index].clone();
        this.index += 1;
        Poll::Ready(Some(page))
    }
}
```

async 함수를 트레이트 메서드로 두는 것도 가능해졌습니다. Rust 1.75(2023년 12월)부터 **async fn in trait** 이 안정화되었습니다.

```rust
trait Repo {
    async fn fetch(&self, id: u64) -> String;
}
```

하지만 `async fn` 을 가진 트레이트는 기본적으로 `dyn` 호환이 아닙니다. 반환 future 의 구체 타입이 메서드마다 달라 vtable 에 담을 수 없기 때문입니다. `dyn Repo` 가 필요하면 `async-trait` 크레이트로 메서드를 `Pin<Box<dyn Future + '_>>` 로 바꾸는 방법을 씁니다. 이때 호출마다 힙 할당이 한 번 발생합니다.

```rust
#[async_trait::async_trait]
trait Repo {
    async fn fetch(&self, id: u64) -> String;
}

async fn load(repo: &dyn Repo, id: u64) -> String {
    repo.fetch(id).await
}
```

Rust 1.85(2025년 2월)부터는 **async closure** 도 안정화되어 `async |x| { ... }` 문법을 쓸 수 있습니다. async trait 의 세부 규칙과 버전별 변화는 컴파일러 버전에 따라 다르므로, 라이브러리를 공개할 때는 최소 지원 버전(MSRV)을 명시하고 CI 에서 고정하세요.

## 핵심 개념 5: 미니 실행기 만들기

실행기의 일은 세 가지입니다.

1. future 를 고정된 자리에 둔다.
2. `poll` 을 호출한다.
3. `Pending` 이면 waker 를 저장하고, 깨어나면 다시 poll 한다.

가장 단순한 실행기는 바쁜 대기입니다.

```rust
fn block_on<F: Future>(future: F) -> F::Output {
    let waker = Waker::noop();          // 아무 일도 하지 않는 waker
    let mut cx = Context::from_waker(&waker);
    let mut future = pin!(future);
    loop {
        match future.as_mut().poll(&mut cx) {
            Poll::Ready(value) => return value,
            Poll::Pending => {}          // 실제로는 여기서 잠들어야 합니다
        }
    }
}
```

바쁜 대기는 future 가 스스로 곧 깨어날 때만 동작합니다. 네트워크 I/O 처럼 외부 이벤트를 기다리는 future 는 `Pending` 만 반복하고 CPU 를 100% 쓰게 됩니다. 실제 실행기는 epoll/kqueue 같은 OS 이벤트 큐와 타이머를 관리하며, 이벤트가 준비된 future 만 다시 poll 합니다.

`Waker` 는 `Wake` 트레이트를 구현한 `Arc` 로 만들 수 있습니다.

```rust
struct CountingWake { wakes: AtomicUsize }

impl Wake for CountingWake {
    fn wake(self: Arc<Self>) {
        self.wakes.fetch_add(1, Ordering::SeqCst);
    }
}

let wake = Arc::new(CountingWake { wakes: AtomicUsize::new(0) });
let waker = Waker::from(Arc::clone(&wake));
```

`wake` 는 소비, `wake_by_ref` 는 참조로 깨웁니다. 실행기는 waker 를 복제해 여러 이벤트 소스에 나눠 줄 수 있으므로, `Waker` 는 `Clone` 입니다. `Wake` 구현은 스레드 안전해야 하며, 보통 원자 값이나 채널로 실행기 큐에 신호를 보냅니다.

> [!NOTE]
> `tokio::spawn` 은 future 가 `Send + 'static` 을 만족해야 합니다. 실행기가 다른 스레드로 작업을 옮길 수 있고, future 가 호출자보다 오래 살기 때문입니다. `Rc` 나 스택 참조를 캡처한 future 는 spawn 할 수 없고, `tokio::task::LocalSet` 이나 `spawn_local` 을 써야 합니다.

▶ 오른쪽 IDE의 `examples/01_pin_unpin.rs` 를 실행해 보세요. `Unpin` 타입과 `!Unpin` 타입의 차이, `Box::pin` 이후 주소가 유지되는 모습을 확인할 수 있습니다.

▶ `examples/02_mini_executor.rs` 에서는 `Future` 를 직접 구현하고, poll 횟수와 wake 횟수를 세는 실행기를 만듭니다.

▶ `examples/03_stream_async_trait.rs` 에서는 `Stream` 구현과 `async-trait` 를 사용한 dyn 호환 비동기 트레이트를 확인합니다.

## 실무에서는

- **재귀 async 함수에는 `Box::pin` 을 씁니다.** `async fn` 이 자기 자신을 호출하면 future 크기를 컴파일 시점에 정할 수 없어 `E0733` 오류가 납니다. `Box::pin(self.visit(...)).await` 로 끊습니다.
- **`tokio::spawn` 경계를 의식합니다.** `'static` 이 아닌 참조를 캡처하면 컴파일 오류가 납니다. 공유 상태는 `Arc`, 설정 값은 복제하는 것이 기본입니다. 스코프를 넘어 빌린 데이터를 안전하게 공유하는 API 는 tokio 버전과 실험적 기능에 따라 달라지므로, 사용 중인 버전의 문서를 확인하세요.
- **블로킹 작업을 async 런타임에 넣지 않습니다.** 파일 I/O, CPU 연산, 동기 DB 호출은 `spawn_blocking` 이나 별도 스레드 풀로 보냅니다. `poll` 안에서 `std::thread::sleep` 을 호출하면 실행기 스레드가 통째로 멈춥니다.
- **취소 안전성(cancellation safety)을 확인합니다.** `select!` 에서 진 쪽 future 는 drop 됩니다. `.await` 중간에 drop 되어도 데이터가 일관적인지 확인하고, 필요하면 `tokio::spawn` 으로 분리하거나 중단 지점을 설계합니다.
- **`async-trait` 의 할당 비용을 압니다.** 모든 호출이 `Box<dyn Future>` 를 만듭니다. 핫패스라면 제네릭 `impl Trait` 이나 구체 타입으로 우회하고, dyn 이 필요한 경계에만 사용하세요.
- **future 를 직접 구현할 때는 `Unpin` 을 먼저 확인합니다.** 대부분의 자료 구조는 `Unpin` 이므로 `get_mut` 으로 충분합니다. 자기 참조 필드가 있을 때만 `unsafe` projection 을 검토합니다.
- **타이머·타임아웃은 실행기에 맡깁니다.** 직접 `sleep` 루프를 돌리지 말고 `tokio::time::timeout` 을 씁니다. 시간 기반 테스트는 `tokio::time::pause` 로 결정적으로 만듭니다.

## 정리

- `Future` 는 `poll(Pin<&mut Self>, &mut Context) -> Poll<Output>` 하나로 정의됩니다. `Pending` 을 반환할 때 waker 를 등록해야 다시 poll 됩니다.
- `async fn` 은 `.await` 마다 상태를 저장하는 상태 기계로 컴파일되며, 자기 지역 변수를 가리키는 포인터를 가질 수 있습니다.
- `Pin` 은 값의 주소가 고정됨을 타입으로 보장합니다. `T: Unpin` 이면 `&mut T` 를 꺼낼 수 있고, 아니면 `Box::pin`·`pin!` 으로 고정해야 합니다.
- `PhantomPinned` 는 `Unpin` 자동 구현을 막는 표식입니다. pin projection 은 `unsafe` 이며 불변식을 문서화해야 합니다.
- `Stream` 은 `poll_next` 로 값을 비동기적으로 내놓습니다. async trait 은 1.75부터 지원되지만 dyn 호환은 별도 설계가 필요합니다.
- 실행기는 future 를 고정하고 poll 하며 waker 로 재개합니다. 바쁜 대기 구현은 학습용이고, 실제 서비스는 tokio 같은 실행기를 씁니다.

## 다음 강의 예고

다음 강의 [성능 엔지니어링](/courses/rust/08-advanced/03-performance-profiling)에서는 프로파일링 도구로 병목을 찾고, 할당 횟수를 세고, 인라인·LTO·PGO 같은 빌드 최적화를 적용하는 방법을 다룹니다. "측정 없이 최적화하지 않는다"는 원칙 아래, 이번 강의에서 만든 작은 실행기와 future 가 실제로 어떤 비용을 만드는지도 함께 살펴봅니다.

## 더 읽을거리

- [Asynchronous Programming in Rust — Futures and the async syntax](https://rust-lang.github.io/async-book/01_getting_started/04_async_await_primer.html)
- [std::pin module documentation](https://doc.rust-lang.org/std/pin/index.html)
- [Rust RFC 2394 — async/await](https://rust-lang.github.io/rfcs/2394-async_await.html)
- [Rust 1.75 release notes — async fn in traits](https://blog.rust-lang.org/2023/12/28/Rust-1.75.0.html)
- [Rust 1.85 release notes — async closures](https://blog.rust-lang.org/2025/02/20/Rust-1.85.0.html)
- [futures crate — Stream trait](https://docs.rs/futures/latest/futures/stream/trait.Stream.html)
