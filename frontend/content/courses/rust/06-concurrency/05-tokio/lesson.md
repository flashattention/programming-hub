---
title: "tokio"
summary: "실전 async 런타임 tokio 를 사용해 작업을 spawn 하고 JoinSet 으로 회수하며, mpsc·oneshot·broadcast·watch 채널과 select!, 타임아웃, 취소 안전성, 블로킹 작업 분리를 익힙니다. 주문 처리 서비스 실습으로 구조적 동시성을 완성합니다."
duration: 65
level: 고급
tags: [rust, tokio, async, spawn, joinset, select, channels, cancellation, timeout]
requiresKey: false
objectives:
  - "tokio::spawn 과 JoinSet 으로 비동기 작업을 실행하고 결과·패닉·취소를 처리할 수 있다"
  - "mpsc·oneshot·broadcast·watch 채널의 용도와 전달 semantics 를 구분해 사용할 수 있다"
  - "select! 로 여러 비동기 이벤트를 조합하고, 각 분기의 취소 안전성을 판단할 수 있다"
  - "timeout·sleep·interval 로 시간을 제어하고, 블로킹 작업을 spawn_blocking 으로 격리할 수 있다"
  - "watch 신호와 JoinSet 으로 graceful shutdown 을 설계하고, 흔한 async 함정을 피할 수 있다"
---

## 왜 필요한가요?

지난 강의에서 Future 와 poll, waker, 미니 실행기를 만들었습니다. 개념은 이해했지만, 실제 서비스에 쓰려면 다음이 필요합니다.

- 네트워크·파일 I/O 이벤트를 감시하는 reactor
- 준비된 작업을 효율적으로 스케줄하는 멀티스레드 executor
- 타이머, 채널, 취소, graceful shutdown
- 블로킹 작업을 격리하는 장치

이 모든 것을 직접 만들면 몇 달이 걸립니다. **tokio** 는 Rust 생태계의 사실상 표준 async 런타임으로, 이 기능을 검증된 형태로 제공합니다. axum·reqwest·sqlx·tonic 같은 주요 라이브러리가 tokio 위에서 동작합니다.

tokio 를 쓴다고 async 의 원리를 몰라도 되는 것은 아닙니다. `spawn` 한 작업이 왜 `Send + 'static` 을 요구하는지, `select!` 에서 진 분기가 왜 취소되는지, `std::sync::Mutex` 를 `.await` 너머로 들고 있으면 왜 문제인지 이해해야 합니다. 이번 강의는 tokio 의 API 를 **원리와 함께** 익히고, 주문 처리 서비스 형태의 실습으로 마무리합니다.

## 핵심 개념 1: 런타임과 spawn

`#[tokio::main]` 은 프로그램 진입점에 런타임을 만듭니다.

```rust
#[tokio::main]
async fn main() {
    let handle = tokio::spawn(async {
        21 * 2
    });
    println!("{}", handle.await.unwrap());
}
```

`tokio::spawn` 은 Future 를 **작업(task)** 으로 런타임에 등록하고 `JoinHandle<T>` 를 돌려줍니다. `JoinHandle` 을 await 하면 작업의 출력을 받습니다. 작업이 패닉하면 `Err(JoinError)` 가 됩니다.

`spawn` 의 제약은 두 가지입니다.

- **`Send + 'static`**: 런타임이 작업을 다른 워커 스레드로 옮길 수 있어야 하므로 Future 가 `Send` 여야 하고, 작업이 호출자보다 오래 살 수 있으므로 빌린 데이터를 가질 수 없습니다. 빌린 데이터는 `Arc` 로 소유하고, 요청 범위의 작업은 `JoinSet` 으로 묶어 관리합니다.
- **`'static`**: `.await` 너머로 참조를 들고 가지 않습니다. `Rc` 도 `Send` 가 아니므로 spawn 경계를 넘을 수 없습니다.

런타임 종류는 두 가지입니다.

| 종류 | 특징 | 사용 |
|---|---|---|
| multi-thread (기본) | 여러 워커 스레드, 작업을 병렬 실행 | 서버, 일반 서비스 |
| current-thread | 한 스레드에서 협력적 실행 | 테스트, 단순 CLI, WASM |

`#[tokio::main(flavor = "current_thread")]` 로 선택합니다. 테스트에서는 `#[tokio::test]` 가 기본 current-thread 런타임을 만듭니다.

`JoinSet` 은 동적으로 작업을 추가하고 완료된 순서대로 회수합니다.

```rust
let mut set = JoinSet::new();
for id in 0..10 {
    set.spawn(async move { process(id).await });
}
while let Some(result) = set.join_next().await {
    handle(result?);
}
```

`JoinSet` 은 작업이 모두 끝나면 빈 상태가 되고, `abort_all()` 로 일괄 취소할 수 있습니다. 서버에서 요청 범위의 병렬 작업을 관리할 때 유용합니다.

> [!WARNING]
> `tokio::spawn` 한 작업의 `JoinHandle` 을 버리면 작업은 계속 실행되지만 결과·패닉을 관찰할 수 없습니다. "fire and forget"이 정말 의도된 경우가 아니라면 `JoinSet` 이나 핸들 await 로 회수하세요.

## 핵심 개념 2: 채널 — mpsc, oneshot, broadcast, watch

tokio 는 상황별로 다른 채널을 제공합니다.

| 채널 | 형태 | 용도 | 특징 |
|---|---|---|---|
| `mpsc` | 다수 생산자 → 하나 소비자 | 작업 큐, 이벤트 스트림 | 용량 제한, 배압 |
| `oneshot` | 하나 → 하나 | 요청-응답 | 한 번만 전송 |
| `broadcast` | 하나 → 다수 | 이벤트 팬아웃 | 늦은 구독자는 놓칠 수 있음 |
| `watch` | 하나 → 다수, 최신 값 | 설정 변경, 종료 신호 | 마지막 값만 유지 |

```rust
let (tx, mut rx) = mpsc::channel::<Job>(100);
tokio::spawn(async move {
    tx.send(job).await.unwrap();
});
while let Some(job) = rx.recv().await {
    process(job).await;
}
```

`mpsc::channel(capacity)` 는 **비동기 배압**을 제공합니다. 큐가 가득 차면 `send().await` 가 기다립니다. 모든 `Sender` 가 drop 되면 `recv()` 가 `None` 을 돌려주어 루프가 끝납니다.

`oneshot` 은 요청 하나에 응답 하나입니다.

```rust
let (tx, rx) = oneshot::channel();
tokio::spawn(async move { tx.send(compute()).unwrap(); });
let value = rx.await?;
```

`broadcast` 는 하나의 값을 여러 구독자에게 보냅니다. 구독자가 값을 따라가지 못하면 `RecvError::Lagged(n)` 이 나고, 그만큼 메시지를 놓칩니다. 모든 이벤트를 반드시 처리해야 한다면 `broadcast` 대신 구독자별 `mpsc` 를 씁니다.

`watch` 는 **마지막 값만** 유지합니다. `changed().await` 로 변경을 기다리고, `borrow()` 로 현재 값을 읽습니다. 설정 리로드, 종료 플래그처럼 "최신 상태"만 중요한 곳에 적합합니다.

```mermaid
flowchart LR
    P["요청 처리 task"] -->|"oneshot"| C["응답 대기"]
    W1["worker 1"] -->|"mpsc send"| Q["작업 큐"]
    W2["worker 2"] -->|"mpsc send"| Q
    Q -->|"mpsc recv"| S["집계 task"]
    B["이벤트 소스"] -->|"broadcast"| L1["로그 task"]
    B -->|"broadcast"| L2["메트릭 task"]
    CFG["설정"] -->|"watch"| R["리로드 task"]
```

## 핵심 개념 3: select! 와 취소 안전성

`tokio::select!` 는 여러 Future 를 동시에 기다리다가 **먼저 완료된 분기 하나**를 실행합니다.

```rust
tokio::select! {
    Some(job) = rx.recv() => handle(job).await,
    _ = shutdown.changed() => break,
    _ = tokio::time::sleep(Duration::from_secs(30)) => timeout(),
}
```

중요한 성질은 **선택되지 않은 Future 가 drop 된다**는 것입니다. 즉 취소됩니다. 이것이 `select!` 의 강력함이자 위험입니다.

- `mpsc::Receiver::recv()` 는 **취소 안전**합니다. 메시지를 꺼내기 전에 drop 되면 메시지는 큐에 남습니다.
- `oneshot::Receiver` 도 취소 안전합니다.
- `tokio::time::sleep` 은 취소 안전합니다. drop 되면 타이머가 사라집니다.
- `AsyncReadExt::read_exact` 같은 일부 I/O 연산은 **취소 안전하지 않습니다.** 중간에 drop 되면 읽은 바이트가 사라질 수 있습니다.
- 공유 상태를 중간에 바꾸는 Future 는 취소되었을 때 일관성을 보장해야 합니다.

`biased;` 를 쓰면 분기 순서를 고정해 우선순위를 줍니다. 기본은 무작위 선택으로, 한 분기가 굶는 것을 줄입니다.

```rust
tokio::select! {
    biased;
    _ = shutdown.changed() => break,   // 종료를 먼저 확인
    Some(job) = rx.recv() => handle(job).await,
}
```

`select!` 안에서 `handle(job).await` 를 하면 그 작업이 끝날 때까지 다른 분기를 처리하지 못합니다. 긴 작업은 별도 task 로 spawn 하거나, select 바깥에서 처리합니다.

## 핵심 개념 4: 시간과 블로킹

tokio 의 시간 API 는 실행기를 블록하지 않습니다.

```rust
tokio::time::sleep(Duration::from_millis(100)).await;
let result = tokio::time::timeout(Duration::from_secs(5), fetch()).await;
let mut ticker = tokio::time::interval(Duration::from_secs(1));
ticker.tick().await;
```

`timeout` 은 `Ok(출력)` 또는 `Err(Elapsed)` 를 돌려줍니다. 외부 I/O 에는 항상 상한을 두는 습관이 좋습니다.

`interval` 은 주기 작업에 씁니다. 처리 시간이 간격보다 길면 tick 이 밀리는데, `MissedTickBehavior` 로 동작을 정합니다.

- `Burst`(기본): 밀린 tick 을 연속 실행
- `Delay`: 다음 tick 을 지금부터 다시 계산
- `Skip`: 밀린 tick 을 건너뛰고 다음 주기부터

**블로킹 호출은 실행기를 멈춥니다.** `std::thread::sleep`, 동기 파일 읽기, CPU 100% 계산을 async 함수 안에서 하면, 같은 워커의 다른 작업이 진행되지 못합니다. CPU 작업은 `spawn_blocking` 이나 rayon 으로 넘깁니다.

```rust
let sum = tokio::task::spawn_blocking(|| heavy_compute()).await??;
```

`spawn_blocking` 은 tokio 의 블로킹 스레드 풀에서 실행합니다. 스레드 풀 크기는 제한되어 있으므로, 대량의 블로킹 작업을 무제한으로 던지면 대기열이 길어집니다. 진짜 CPU 병렬성이 필요하면 rayon 을 별도로 쓰는 편이 낫습니다.

## 핵심 개념 5: 구조적 동시성과 graceful shutdown

서버는 종료 신호를 받으면 새 작업을 멈추고, 진행 중인 작업을 정리한 뒤 종료해야 합니다. tokio 에는 `CancellationToken`(tokio-util) 같은 도구가 있지만, 이 코스의 크레이트 목록에는 tokio-util 이 없으므로 `watch` 로 같은 패턴을 구현합니다.

```rust
let (shutdown_tx, shutdown_rx) = watch::channel(false);

let mut set = JoinSet::new();
for _ in 0..4 {
    let mut rx = shutdown_rx.clone();
    set.spawn(async move {
        loop {
            tokio::select! {
                biased;
                _ = rx.changed() => break,
                Some(job) = next_job().await => process(job).await,
            }
        }
    });
}

shutdown_tx.send(true)?;
while set.join_next().await.is_some() {}
```

핵심 원칙은 다음과 같습니다.

- **소유권이 명확한 작업 단위**: `JoinSet` 이 작업을 소유하고, 종료 시 모두 join 합니다.
- **취소 신호는 watch/broadcast**: 여러 작업에 동시에 알립니다.
- **진행 중 작업의 정리**: 취소되더라도 파일 핸들·트랜잭션·임시 파일이 일관적이어야 합니다.
- **타임아웃 있는 종료**: 작업이 영원히 안 끝나면 강제 abort 후 로그를 남깁니다.

```mermaid
sequenceDiagram
    participant Main as main
    participant Sig as 종료 신호
    participant W as worker tasks
    Main->>Sig: SIGTERM / send(true)
    Sig-->>W: watch changed
    W->>W: 새 작업 중단, 진행 중 작업 완료
    Main->>W: JoinSet::join_next
    W-->>Main: 종료
    Main->>Main: 리소스 정리 후 종료
```

`JoinSet` 을 drop 하면 안의 작업들이 abort 됩니다. 이것도 하나의 종료 방법이지만, 정리 코드가 실행될 기회를 주지 않으므로 graceful shutdown 에는 join 을 명시합니다.

▶ 오른쪽 IDE의 `examples/03_timeout_shutdown.rs` 를 실행해 보세요. timeout, abort, watch 기반 종료 신호, `spawn_blocking`, 비동기 sleep 을 확인할 수 있습니다.

## 핵심 개념 6: 흔한 함정

- **`std::sync::Mutex` 를 `.await` 너머로 들고 있기**: 잠금을 잡은 채 await 하면 다른 작업이 잠금을 기다리며 멈출 수 있습니다. `tokio::sync::Mutex` 는 async 잠금이지만, 임계 구역이 짧으면 `std::sync::Mutex` 를 await 없이 쓰는 편이 빠릅니다. 어느 쪽이든 await 전에 guard 를 drop 합니다.
- **`Rc`/`RefCell` 를 spawn 경계로**: `Send` 가 아니므로 컴파일 오류가 납니다. `Arc`/`tokio::sync` 로 바꿉니다.
- **무제한 채널**: `unbounded_channel` 은 생산자 폭주 시 메모리가 늘어납니다. 기본은 bounded 를 씁니다.
- **spawn 한 작업의 에러 무시**: `JoinHandle` 을 버리거나 `let _ =` 로 결과를 버리면 실패가 묻힙니다. 로그·메트릭으로 남깁니다.
- **select! 안의 긴 작업**: 다른 이벤트 처리를 막습니다. 별도 task 로 분리합니다.
- **취소 안전하지 않은 I/O**: `read_exact` 등은 중간 취소 시 데이터가 유실될 수 있습니다. 취소 안전한 API 를 쓰거나, 취소를 직접 처리합니다.
- **런타임 중첩**: async 함수 안에서 새 런타임을 만들면 패닉하거나 자원을 낭비합니다. 런타임은 진입점에서 한 번만.

## 실무에서는

- **작업 경계를 명확히 합니다.** 요청 하나가 여러 하위 작업을 spawn 하면 `JoinSet` 으로 소유하고, 요청이 끝날 때 모두 정리합니다. "떠 있는 task"를 남기지 않습니다.
- **타임아웃·재시도·서킷 브레이커를 겁니다.** 외부 I/O 는 느려질 수 있습니다. `timeout` 으로 상한을 두고, 재시도는 멱등한 작업에만.
- **채널 용량을 업무 특성에 맞춥니다.** 로그·메트릭은 드롭을 허용할 수 있고, 주문·결제는 배압으로 유실을 막아야 합니다. `try_send` 로 가득 찼을 때 정책을 정합니다.
- **종료를 테스트합니다.** SIGTERM 후 진행 중 작업이 정리되는지, 새 요청이 거부되는지, 타임아웃 후 강제 종료되는지 시나리오를 만듭니다.
- **블로킹을 관측합니다.** tokio 의 `blocking_queue_depth`, 작업 지연, poll 시간을 메트릭으로 남깁니다. `tokio-console` 은 작업·자원 상태를 보는 데 유용합니다.
- **테스트에서 시간을 제어합니다.** `#[tokio::test(start_paused = true)]` 로 `sleep`/`timeout` 을 즉시 진행시켜 결정적이고 빠른 테스트를 만듭니다.
- **버전과 기능 플래그를 확인합니다.** tokio 는 feature 로 기능을 켭니다(`rt-multi-thread`, `macros`, `sync`, `time`, `net`). 필요한 것만 켜 빌드 시간과 바이너리를 줄입니다.
- **런타임을 라이브러리에 숨기지 않습니다.** 라이브러리는 런타임을 만들지 말고, 호출자가 제공한 런타임에서 동작하게 설계합니다.

## 정리

- `#[tokio::main]` 은 런타임을 만들고, `tokio::spawn` 은 `Send + 'static` Future 를 작업으로 등록합니다. `JoinSet` 은 작업을 모아 완료·패닉·취소를 관리합니다.
- mpsc 는 다수→하나 작업 큐, oneshot 은 요청-응답, broadcast 는 다수 팬아웃, watch 는 최신 값 공유입니다.
- `select!` 는 먼저 완료된 분기 하나를 실행하고 나머지를 취소합니다. 취소 안전성을 분기별로 판단하고, 긴 작업은 분리합니다.
- `timeout`/`sleep`/`interval` 은 실행기를 블록하지 않습니다. 블로킹·CPU 작업은 `spawn_blocking`/rayon 으로 격리합니다.
- graceful shutdown 은 watch 신호 + JoinSet join + 정리 + 타임아웃으로 설계합니다.
- `std::sync::Mutex` 를 await 너머로 들지 않고, 무제한 채널·떠 있는 task·무시된 JoinHandle 을 피합니다.
- tokio 는 도구이고, async 의 원리(Future·poll·취소)를 알아야 안전하게 쓸 수 있습니다.

## 다음 강의 예고

다음 모듈 [생태계와 실무](/courses/rust/07-ecosystem/01-testing-docs)에서는 언어를 넘어 프로젝트를 완성하는 도구를 다룹니다. 단위·통합·문서 테스트, serde, clap CLI, axum 웹 서비스, 데이터베이스, 관측, 매크로, 워크스페이스와 릴리스까지 이어집니다. 지금까지 만든 동시성·async 지식이 실제 서비스 코드에서 어떻게 쓰이는지 확인하게 됩니다.

## 더 읽을거리

- [Tokio tutorial](https://tokio.rs/tokio/tutorial)
- [tokio::spawn 문서](https://docs.rs/tokio/latest/tokio/fn.spawn.html)
- [tokio::task::JoinSet 문서](https://docs.rs/tokio/latest/tokio/task/struct.JoinSet.html)
- [tokio::select! 문서](https://docs.rs/tokio/latest/tokio/macro.select.html)
- [Tokio — Graceful Shutdown](https://tokio.rs/tokio/topics/shutdown)
- [Tokio — Shared State](https://tokio.rs/tokio/tutorial/shared-state)
