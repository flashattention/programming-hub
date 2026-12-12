---
title: "채널과 공유 상태"
summary: "mpsc 채널로 값의 소유권을 스레드 사이에서 이동시키고, Arc<Mutex<T>>·원자 타입으로 공유 상태를 보호합니다. crossbeam 의 select 와 다중 소비자 채널, 데드락과 배압까지 주문 파이프라인 실습으로 익힙니다."
duration: 60
level: 중급
tags: [rust, concurrency, mpsc, channel, mutex, atomic, crossbeam, deadlock]
requiresKey: false
objectives:
  - "mpsc 채널로 여러 생산자의 결과를 하나의 소비자에서 순서에 상관없이 모을 수 있다"
  - "Arc<Mutex<T>> 로 공유 상태를 갱신하고, 잠금 범위를 짧게 유지하는 코드를 작성할 수 있다"
  - "AtomicUsize·compare_exchange 로 단일 값 상태를 락 없이 갱신하고 Ordering 의 의미를 설명할 수 있다"
  - "crossbeam 의 select! 와 다중 소비자 채널로 작업자 풀을 구성할 수 있다"
  - "메시지 전달과 공유 메모리 중 상황에 맞는 방식을 고르고, 데드락·배압·종료 문제를 설명할 수 있다"
---

## 왜 필요한가요?

스레드를 만들 수 있게 되었으니, 이제 스레드끼리 **협력**해야 합니다. 주문 이벤트를 받아 결제·재고·알림 작업자에게 나눠 주고, 각 작업자의 결과를 모아 통계를 내는 구조를 생각해 봅시다. 작업자들은 서로의 존재를 몰라도 되지만, 일감과 결과는 주고받아야 합니다.

협력 방식은 크게 두 가지입니다.

- **메시지 전달(message passing)**: 채널에 값을 넣고 다른 스레드가 꺼냅니다. 값의 소유권이 이동하므로 공유 메모리가 없습니다.
- **공유 메모리(shared memory)**: 여러 스레드가 같은 데이터를 보고 고칩니다. 락이나 원자 연산으로 동기화합니다.

Rust 는 두 방식 모두를 제공합니다. 채널은 "공유하지 말고 보내라"는 원칙을 타입으로 표현하고, `Arc<Mutex<T>>` 는 공유가 정말 필요할 때 안전한 임계 구역을 만듭니다. 원자 타입은 단일 값에 한해 락 없이 갱신합니다.

어려움은 컴파일러가 **데이터 레이스**는 막아 주지만 **논리적 경합·데드락·배압**은 막아 주지 않는다는 점입니다. 락 순서를 잘못 잡으면 프로그램이 멈추고, 무제한 큐에 생산자가 폭주하면 메모리가 터집니다. 이번 강의에서는 채널과 공유 상태의 기본기를 익히고, 실제 파이프라인에서 생기는 문제를 다룹니다.

## 핵심 개념 1: mpsc 채널 — 소유권을 보내다

`std::sync::mpsc` 는 **다중 생산자, 단일 소비자**(multi-producer, single-consumer) 채널입니다. `channel()` 은 `(Sender<T>, Receiver<T>)` 를 돌려줍니다. `Sender` 는 `clone` 할 수 있어 여러 스레드가 보낼 수 있고, `Receiver` 는 하나입니다.

```rust
use std::sync::mpsc;
use std::thread;

let (tx, rx) = mpsc::channel::<(u32, u64)>();
for worker in 0..3 {
    let sender = tx.clone();
    thread::spawn(move || {
        sender.send((worker, 10)).unwrap();
    });
}
drop(tx); // 원본까지 닫아야 수신 루프가 끝납니다.

for message in rx {
    println!("{message:?}");
}
```

핵심 성질은 다음과 같습니다.

- **`send` 는 값을 이동시킵니다.** 보낸 쪽에서 값을 다시 쓸 수 없습니다. 소유권이 메시지와 함께 소비자에게 넘어가므로 데이터 레이스가 없습니다.
- **모든 `Sender` 가 drop 되면 수신 루프가 끝납니다.** `for message in rx` 는 채널이 닫힐 때까지 기다립니다. 원본 `tx` 를 drop 하지 않으면 영원히 기다립니다.
- **순서는 생산자별로 보장됩니다.** 같은 `Sender` 에서 보낸 메시지는 보낸 순서대로 도착하지만, 서로 다른 생산자 사이의 순서는 보장되지 않습니다. 결과를 정렬해야 하는 경우가 많습니다.
- **수신자가 사라지면 `send` 는 `Err` 를 돌려줍니다.** 패닉하지 않으므로 종료 신호로 활용할 수 있습니다.

`try_recv()` 는 기다리지 않고 `Ok`, `Err(Empty)`, `Err(Disconnected)` 중 하나를 돌려줍니다. 이벤트 루프에서 다른 일도 하면서 채널을 확인할 때 씁니다. `recv_timeout(duration)` 은 정해진 시간만 기다립니다.

`sync_channel(capacity)` 은 **용량이 제한된** 채널입니다. 큐가 가득 차면 `send` 가 블록되어 생산자가 소비자 속도에 맞춥니다. 이것을 **배압(backpressure)** 이라고 합니다. 무제한 채널은 생산자가 빠르면 메모리가 무한정 늘어날 수 있으므로, 실제 서비스에서는 제한된 큐가 안전합니다.

> [!NOTE]
> mpsc 의 `Receiver` 는 `Sync` 가 아니므로 여러 스레드가 동시에 `recv` 할 수 없습니다. 작업자 풀처럼 여러 소비자가 필요하면 `crossbeam::channel` 을 쓰거나, 작업 채널을 작업자별로 나눕니다.

## 핵심 개념 2: Arc<Mutex<T>> — 공유 상태의 임계 구역

공유 상태를 여러 스레드가 고쳐야 한다면 `Arc<Mutex<T>>` 를 씁니다. `Arc` 는 소유권을 공유하고, `Mutex` 는 한 번에 한 스레드만 접근하게 합니다.

```rust
use std::sync::{Arc, Mutex};

let totals = Arc::new(Mutex::new(0u64));
let mut handles = Vec::new();
for _ in 0..4 {
    let shared = Arc::clone(&totals);
    handles.push(std::thread::spawn(move || {
        let mut guard = shared.lock().unwrap();
        *guard += 1;
    }));
}
```

`lock()` 은 `MutexGuard<T>` 를 돌려주고, 가드가 drop 되면 자동으로 잠금이 풀립니다. 따라서 **잠금 범위는 가드 변수의 수명**입니다.

```rust
{
    let mut guard = totals.lock().unwrap();
    *guard += 1;
} // 여기서 해제
```

잠금을 잡은 채 오래 머물면 다른 스레드가 모두 기다립니다. 로그 출력, 직렬화, 파일 I/O, 네트워크 호출을 가드 안에서 하지 마세요. 지역 계산을 먼저 끝내고, 공유 상태에는 결과만 짧게 반영합니다.

`Mutex` 의 **독(poisoning)** 은 잠금을 잡은 스레드가 패닉했을 때 발생합니다. 이후 `lock()` 은 `Err(PoisonError)` 를 돌려줍니다. `unwrap()` 은 연쇄 패닉을 만들고, `into_inner()` 로 값을 꺼내 복구할 수 있습니다.

데드락은 두 개 이상의 잠금을 잡을 때 가장 흔합니다. 스레드 A 가 X 를 잡고 Y 를 기다리는 동안, B 가 Y 를 잡고 X 를 기다리면 영원히 멈춥니다. 예방은 규칙입니다.

- 여러 잠금은 **항상 같은 순서**로 잡습니다.
- 가능하면 잠금 하나로 상태를 묶습니다.
- 잠금을 잡은 채 다른 잠금을 잡는 코드를 최소화합니다.
- `try_lock` 으로 실패 시 다른 일을 하게 할 수 있지만, 근본 해결은 임계 구역 축소입니다.

```mermaid
sequenceDiagram
    participant A as 스레드 A
    participant B as 스레드 B
    A->>A: lock(X) 성공
    B->>B: lock(Y) 성공
    A->>B: lock(Y) 대기
    B->>A: lock(X) 대기
    Note over A,B: 서로의 잠금을 기다려 영원히 멈춤
```

`Mutex` 는 재진입(reentrant)이 아닙니다. 같은 스레드가 같은 잠금을 두 번 잡으면 데드락입니다. `lock()` 을 호출하는 함수가 이미 잠금을 잡은 상태인지 주의합니다.

## 핵심 개념 3: 원자 타입 — 단일 값의 락 없는 갱신

카운터 하나를 보호하려고 `Mutex` 를 쓰면 잠금 경합이 생깁니다. `AtomicUsize`, `AtomicU64`, `AtomicBool` 같은 원자 타입은 CPU 의 원자 명령으로 값을 갱신해 락 없이 안전합니다.

```rust
use std::sync::atomic::{AtomicU64, Ordering};

let requests = AtomicU64::new(0);
requests.fetch_add(1, Ordering::Relaxed);
let current = requests.load(Ordering::Relaxed);
```

주요 연산은 다음과 같습니다.

| 연산 | 의미 |
|---|---|
| `load` / `store` | 값 읽기 / 쓰기 |
| `fetch_add` / `fetch_sub` | 더하기 / 빼기, 이전 값 반환 |
| `swap` | 값 교체, 이전 값 반환 |
| `compare_exchange` | 예상 값과 같을 때만 교체 |
| `fetch_update` | 클로저로 갱신, 실패 시 재시도 |

`Ordering` 은 메모리 순서를 지정합니다. 초보자는 `Relaxed` 와 `SeqCst` 부터 구분하면 충분합니다.

- **`Relaxed`**: 원자성만 보장하고, 다른 변수와의 순서는 보장하지 않습니다. 단순 카운터에 적합합니다.
- **`SeqCst`**: 모든 스레드가 같은 순서로 연산을 관찰합니다. 가장 직관적이지만 비용이 큽니다.
- **`Acquire`/`Release`**: 한 변수의 쓰기와 읽기 사이에 순서를 만듭니다. 락 구현·플래그 전달에 씁니다.

원자 타입은 **단일 값**에만 적합합니다. "재고 수량과 예약 수량을 함께 갱신"처럼 여러 값의 일관성이 필요하면 `Mutex` 나 다른 동기화가 필요합니다. 또한 원자 연산도 경합이 심하면 캐시 라인 핑퐁으로 느려집니다. 스레드별 카운터를 따로 두고 마지막에 합치는 편이 빠른 경우가 많습니다.

`compare_exchange` 는 락 없는 상태 전이에 쓰입니다.

```rust
let state = AtomicU64::new(0); // 0=준비, 1=실행
let result = state.compare_exchange(0, 1, Ordering::SeqCst, Ordering::SeqCst);
```

성공하면 `Ok(이전 값)`, 실패하면 `Err(현재 값)` 입니다. "이미 다른 스레드가 시작했는가"를 확인하는 데 적합합니다.

## 핵심 개념 4: crossbeam — select 와 다중 소비자

표준 mpsc 는 단일 소비자입니다. 여러 작업자가 하나의 큐에서 일감을 가져가는 구조에는 `crossbeam::channel` 이 편합니다. `Receiver` 가 `Clone` 이라 여러 스레드가 같은 채널에서 `recv` 할 수 있습니다(각 메시지는 한 소비자에게만 전달).

```rust
use crossbeam::channel::{bounded, select};

let (job_tx, job_rx) = bounded::<Job>(100);
let (result_tx, result_rx) = bounded::<Result>(100);

for _ in 0..4 {
    let jobs = job_rx.clone();
    let results = result_tx.clone();
    std::thread::spawn(move || {
        for job in jobs {
            results.send(process(job)).unwrap();
        }
    });
}
```

`select!` 는 여러 채널 중 준비된 것에서 하나를 받습니다. 타임아웃 분기(`after`)나 기본 분기(`default`)도 둘 수 있습니다.

```rust
select! {
    recv(fast_rx) -> msg => handle_fast(msg?),
    recv(slow_rx) -> msg => handle_slow(msg?),
    after(Duration::from_millis(100)) -> _ => timeout(),
}
```

`crossbeam::scope` 는 표준 `thread::scope` 와 비슷하게 스택을 빌리는 스레드를 만들고 종료를 기다립니다. `crossbeam` 은 워크 스틸링 기반 작업 큐(`deque`)도 제공하지만, 대규모 데이터 병렬성은 다음 강의의 rayon 이 더 편합니다.

채널을 나누는 방식도 설계입니다. 작업자마다 전용 채널을 주면(위의 `sum_with_workers` 예) 분배를 직접 해야 하지만, 각 작업자의 큐 길이를 따로 관찰할 수 있고 특정 작업자에게 우선순위를 줄 수 있습니다. 반대로 하나의 공유 채널을 두면 작업자들이 알아서 가져가 부하가 균형 잡히지만, 한 작업자가 느리면 큐가 그쪽에 쌓이지 않고 전체 처리량이 줄어듭니다. 어느 쪽이든 "작업이 얼마나 고르게 오는가"와 "공정성이 필요한가"를 기준으로 고릅니다.

| 구분 | std mpsc | crossbeam channel |
|---|---|---|
| 생산자 | 다수 | 다수 |
| 소비자 | 하나 | 다수 (`Receiver: Clone`) |
| 용량 | 무제한 / `sync_channel` | `unbounded` / `bounded` |
| 선택 수신 | 없음 | `select!` |
| 스코프 | `thread::scope` | `crossbeam::scope` |

▶ 오른쪽 IDE의 `examples/03_crossbeam_select.rs` 를 실행해 보세요. `select!`, `recv_timeout`, 다중 소비자 작업자 풀, `crossbeam::scope` 를 확인할 수 있습니다.

## 핵심 개념 5: 메시지 전달 vs 공유 메모리

두 방식은 경쟁 관계가 아니라 도구입니다. 판단 기준은 "데이터의 소유권이 한 번에 한 곳에 있는가"입니다.

**채널이 나은 경우**

- 작업을 여러 작업자에게 분배하고 결과를 모을 때 (소유권 이동)
- 이벤트 스트림, 로그 파이프라인, 요청-응답
- 생산자와 소비자의 속도를 분리하고 배압을 걸 때
- 공유 상태의 락 경합을 피하고 싶을 때

**공유 상태가 나은 경우**

- 여러 스레드가 같은 큰 자료구조를 읽고 일부만 갱신할 때 (캐시, 레지스트리)
- 읽기가 압도적이어서 복사 비용이 클 때 (`RwLock`)
- 단일 카운터·플래그 (`Atomic*`)

```mermaid
flowchart LR
    P1["생산자 1"] -->|"send"| Q["bounded 채널"]
    P2["생산자 2"] -->|"send"| Q
    Q -->|"recv"| W1["작업자 1"]
    Q -->|"recv"| W2["작업자 2"]
    W1 -->|"send"| R["결과 채널"]
    W2 -->|"send"| R
    R --> C["수집·집계"]
    S["공유 캐시<br/>Arc&lt;Mutex&lt;T&gt;&gt;"] -.-> W1
    S -.-> W2
```

실무에서는 두 방식을 섞습니다. 작업 분배는 채널로, 통계 누적은 원자 카운터로, 설정 공유는 `Arc<RwLock<Config>>` 로 처리합니다. 중요한 것은 **공유하는 데이터의 범위를 최소화**하는 것입니다.

종료(graceful shutdown)도 설계해야 합니다. 모든 생산자가 `Sender` 를 drop 하면 소비자 루프가 끝납니다. 반대로 소비자를 먼저 종료하려면 종료 신호 채널이나 `AtomicBool` 플래그를 두고, 작업자들이 이를 확인하게 합니다. 무한 루프에서 `recv` 만 기다리면 종료 신호를 받을 수 없으므로 `select!` 나 타임아웃을 함께 씁니다.

## 실무에서는

- **공유보다 전달을 먼저 고려합니다.** 값을 보내면 락이 필요 없습니다. 공유는 정말 큰 데이터를 여러 곳에서 읽어야 할 때로 미룹니다.
- **큐에 상한을 둡니다.** 무제한 큐는 생산자 폭주 시 메모리 폭발로 이어집니다. `sync_channel`/`bounded` 로 배압을 겁니다.
- **잠금 범위를 짧게, 잠금 순서를 통일합니다.** 가드 안에서 I/O·직렬화·다른 잠금을 피합니다. 여러 잠금은 문서화된 순서로 잡습니다.
- **원자 타입은 단일 값에만.** 여러 필드의 일관성이 필요하면 `Mutex` 를 씁니다. `Relaxed` 는 카운터에, 순서 보장이 필요하면 `SeqCst`/`Acquire`/`Release` 를 씁니다.
- **패닉과 종료를 설계합니다.** 독이 든 `Mutex` 정책, 채널이 닫혔을 때의 동작, 종료 신호를 미리 정합니다.
- **결과 순서를 가정하지 않습니다.** 여러 생산자의 메시지는 도착 순서가 다를 수 있습니다. 정렬 키를 두거나, 순서가 중요하면 단일 생산자로 설계합니다.
- **관측을 넣습니다.** 큐 길이, 처리량, 잠금 대기 시간, 원자 경합을 메트릭으로 남깁니다. 데드락은 재현이 어렵기 때문에 평소의 관측이 결정적입니다.
- **테스트는 결정적으로.** 타이밍에 의존하는 assert 대신 결과 값·호출 횟수·순서를 검증합니다. 동시성 버그는 반복 실행과 스트레스 테스트로 확률을 높입니다.

## 정리

- mpsc 채널은 값을 이동시켜 소유권을 넘깁니다. `Sender` 는 복제 가능하고 `Receiver` 는 하나이며, 모든 `Sender` 가 drop 되면 수신 루프가 끝납니다.
- `sync_channel`/`bounded` 는 배압을 제공합니다. 무제한 큐는 메모리 폭발 위험이 있습니다.
- `Arc<Mutex<T>>` 는 공유 상태의 임계 구역을 만듭니다. 가드가 drop 되면 잠금이 풀리며, 잠금 범위를 짧게 유지하고 순서를 통일해 데드락을 피합니다.
- 원자 타입은 단일 값을 락 없이 갱신합니다. `Relaxed` 는 카운터, `SeqCst`/`Acquire`/`Release` 는 순서 보장이 필요할 때 씁니다.
- crossbeam 은 다중 소비자 채널, `select!`, 스코프를 제공합니다. 작업자 풀과 여러 이벤트 소스 처리에 적합합니다.
- 메시지 전달은 소유권 이동·배압·격리에, 공유 상태는 큰 데이터의 읽기 공유·집계에 적합합니다. 두 방식을 섞되 공유 범위를 최소화합니다.
- 데이터 레이스는 컴파일러가 막지만 데드락·기아·배압 문제는 설계와 관측으로 다룹니다.

## 다음 강의 예고

다음 강의 [rayon](/courses/rust/06-concurrency/03-rayon)에서는 데이터 병렬성을 선언적으로 작성합니다. `par_iter` 로 컬렉션을 병렬 순회하고, `map`/`filter`/`fold`/`reduce` 를 조합하며, 워크 스틸링이 부하 불균형을 어떻게 해결하는지 배웁니다. 스레드를 직접 만들지 않고도 코어를 활용하는 감각과, 병렬화가 오히려 느려지는 조건을 함께 확인합니다.

## 더 읽을거리

- [The Rust Programming Language — 16.2 Transferring Data Between Threads](https://doc.rust-lang.org/book/ch16-02-message-passing.html)
- [std::sync::mpsc 문서](https://doc.rust-lang.org/std/sync/mpsc/index.html)
- [std::sync::atomic 문서](https://doc.rust-lang.org/std/sync/atomic/index.html)
- [crossbeam channel 문서](https://docs.rs/crossbeam/latest/crossbeam/channel/index.html)
- [Rust Atomics and Locks (Mara Bos)](https://marabos.nl/atomics/)
