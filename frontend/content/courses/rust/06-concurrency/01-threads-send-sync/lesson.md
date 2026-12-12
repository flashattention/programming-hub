---
title: "스레드와 Send/Sync"
summary: "thread::spawn 과 join 으로 OS 스레드를 만들고, 스택 데이터를 빌리는 scoped thread 를 사용합니다. Send·Sync 가 무엇을 보장하며 컴파일러가 데이터 레이스를 어떻게 막는지, 스레드 수와 패닉 처리까지 실습으로 익힙니다."
duration: 55
level: 중급
tags: [rust, threads, concurrency, send, sync, scoped-threads, data-race]
requiresKey: false
objectives:
  - "thread::spawn 과 join 으로 작업을 병렬로 실행하고 결과를 안전하게 모을 수 있다"
  - "thread::scope 로 스택 데이터를 빌리는 스레드를 만들고, 'static 요구를 피할 수 있다"
  - "Send 와 Sync 의 의미를 설명하고, 어떤 타입이 스레드 사이에서 이동·공유될 수 있는지 판단할 수 있다"
  - "컴파일러가 데이터 레이스를 막는 방식과 E0277 오류를 읽고 고치는 방법을 설명할 수 있다"
  - "작업 크기와 스레드 수를 고려해 과도한 스레드 생성과 경합을 피하는 설계를 할 수 있다"
---

## 왜 필요한가요?

CPU 코어는 여러 개인데 프로그램이 한 코어만 쓴다면 자원을 낭비하고 있습니다. 이미지 처리, 로그 집계, 대량 주문 계산처럼 **CPU 를 오래 쓰는 작업**은 여러 스레드로 나누면 거의 코어 수에 비례해 빨라질 수 있습니다.

다른 언어에서 스레드는 늘 불안한 존재였습니다. 두 스레드가 같은 변수를 동시에 고치면 데이터 레이스가 생기고, 결과는 실행할 때마다 달라집니다. 락을 잊거나 순서를 잘못 잡으면 데드락이 생깁니다. 이런 버그는 재현이 어려워 "가끔 터지는" 장애로 남습니다.

Rust 의 접근은 다릅니다. **데이터 레이스를 컴파일 시간에 막습니다.** 값을 스레드로 보내려면 소유권을 넘기거나, `Arc` 같은 공유 소유권을 써야 합니다. 공유 참조를 넘기려면 타입이 `Sync` 여야 합니다. 이 규칙을 만족하지 않는 코드는 실행 전에 거부됩니다. 그래서 Rust 는 "두려움 없는 동시성(fearless concurrency)"이라는 표현을 씁니다.

물론 컴파일러가 모든 것을 해결하지는 않습니다. 데드락, 기아, 논리적 경합, 과도한 스레드 생성은 여전히 프로그래머의 책임입니다. 이번 강의에서는 스레드의 기본 생명주기와 `Send`/`Sync` 라는 타입 시스템의 언어를 익힙니다.

## 핵심 개념 1: spawn 과 join

`std::thread::spawn` 은 새 OS 스레드를 만들고 `JoinHandle<T>` 를 돌려줍니다. 클로저는 `move` 로 필요한 값을 소유해야 합니다. 스레드는 호출자의 스택보다 오래 살 수 있으므로, 빌린 참조를 넘기면 수명이 맞지 않기 때문입니다.

```rust
use std::thread;

let message = String::from("주문 처리");
let handle = thread::spawn(move || {
    println!("{message}");
    message.len()
});

let len = handle.join().expect("스레드 패닉");
println!("반환값 = {len}");
```

`join()` 은 스레드가 끝날 때까지 기다리고 `Result<T, Box<dyn Any + Send>>` 를 돌려줍니다. 스레드가 정상 종료하면 `Ok(반환값)`, 패닉하면 `Err(패닉 값)` 입니다. `join` 을 호출하지 않고 `JoinHandle` 을 버리면 스레드는 계속 실행되지만, 결과를 받거나 패닉을 관찰할 수 없습니다. 프로세스가 끝나면 함께 종료됩니다.

`move` 클로저는 값의 소유권을 스레드로 옮깁니다. `String`, `Vec` 처럼 힙 데이터를 가진 값은 이동이 싸고, 원본은 더 이상 쓸 수 없습니다. 복사가 필요하면 `clone()` 을 명시합니다. 이 규칙 덕분에 두 스레드가 같은 값을 동시에 소유하는 상황이 언어 차원에서 사라집니다.

```rust
let values = vec![1, 2, 3];
let handle = thread::spawn(move || values.iter().sum::<i32>());
// println!("{values:?}"); // 컴파일 오류: values 는 이동됨
```

`thread::Builder` 로 스레드 이름과 스택 크기를 지정할 수 있습니다. 이름은 로그·프로파일러에서 큰 도움이 됩니다.

```rust
thread::Builder::new()
    .name("order-worker".into())
    .stack_size(2 * 1024 * 1024)
    .spawn(|| { /* ... */ })?;
```

> [!NOTE]
> `spawn` 은 OS 스레드를 만듭니다. 스레드 하나당 스택(기본 2MB 안팎)과 커널 자원이 필요합니다. 수만 개를 만드는 설계는 스레드 풀이나 async 로 바꿔야 합니다.

## 핵심 개념 2: scoped thread — 스택을 빌리는 스레드

`spawn` 의 `'static` 요구는 때때로 불편합니다. 함수 안의 슬라이스를 여러 스레드가 나눠 읽기만 하면 되는데, 매번 `Arc` 로 감싸거나 복사하고 싶지 않습니다. `thread::scope` 는 이 문제를 해결합니다.

```rust
let values = vec![1, 2, 3, 4];
thread::scope(|scope| {
    let (left, right) = values.split_at(2);
    scope.spawn(move || println!("{left:?}"));
    scope.spawn(move || println!("{right:?}"));
});
```

`scope` 안에서 만든 스레드는 바깥 지역 변수를 빌릴 수 있습니다. scope 는 모든 스레드가 끝날 때까지 기다린 뒤 반환하므로, 빌린 데이터가 스레드보다 오래 산다는 것을 컴파일러가 알 수 있습니다. `'static` 이 필요 없고, `Arc` 없이도 안전합니다.

`scope.spawn` 도 `JoinHandle` 을 돌려주므로 결과를 받을 수 있습니다. join 을 호출하지 않아도 scope 종료 시 자동으로 join 되지만, 패닉을 직접 처리하려면 join 을 호출합니다. scope 안의 스레드가 패닉하면 scope 자체도 패닉을 전파합니다. `join` 으로 `Err` 를 받아 처리하면 전파를 막을 수 있습니다.

```rust
let total = thread::scope(|scope| {
    let a = scope.spawn(|| 10);
    let b = scope.spawn(|| 32);
    a.join().unwrap() + b.join().unwrap()
});
```

scoped thread 는 "함수 안에서만 유효한 병렬 작업"에 적합합니다. 요청 하나를 처리할 때 여러 조각을 병렬로 계산하고, 함수가 끝나면 모두 정리되는 구조입니다. 스레드가 함수보다 오래 살아남지 않으므로 수명 관리가 단순합니다.

스레드마다 스택도 따로 있습니다. 기본 스택 크기는 플랫폼마다 다르지만 보통 2MB 안팎이고, `Builder::stack_size` 로 조절할 수 있습니다. 재귀가 깊은 작업을 스레드에서 실행하면 스택 오버플로가 날 수 있으므로, 재귀 깊이를 제한하거나 스택 크기를 늘립니다. 반대로 스택 크기를 과도하게 잡으면 스레드 수에 비례해 메모리가 늘어납니다.

> [!TIP]
> `chunks`/`chunks_mut` 와 `thread::scope` 를 조합하면 슬라이스를 복사 없이 나눌 수 있습니다. `chunks_mut` 는 겹치지 않는 가변 슬라이스를 돌려주므로, 각 스레드가 자기 구간만 고치는 패턴이 안전합니다.

▶ 오른쪽 IDE의 `examples/02_scoped_borrow.rs` 를 실행해 보세요. 문자열을 빌리는 스레드, `split_at_mut` 로 나눈 가변 구간, scope 의 반환값, 중첩 scope, 패닉 감지를 확인할 수 있습니다.

## 핵심 개념 3: Send 와 Sync

`Send` 와 `Sync` 는 스레드 안전성을 나타내는 **자동 트레이트(auto trait)** 입니다. 직접 구현하는 일은 드물고, 컴파일러가 필드 구성을 보고 자동으로 판단합니다.

- **`Send`**: 값의 소유권을 다른 스레드로 **이동**해도 안전하다.
- **`Sync`**: `&T` 를 여러 스레드가 **공유**해도 안전하다. 즉 `T: Sync` 는 `&T: Send` 와 같습니다.

대부분의 타입은 둘 다 만족합니다. `u64`, `String`, `Vec<T>`, `HashMap<K, V>` 는 내부 구성 요소가 Send/Sync 이면 자동으로 그렇습니다. 문제가 되는 타입은 내부에 공유 가변 상태나 단일 스레드 최적화를 가진 타입입니다.

| 타입 | Send | Sync | 이유 |
|---|---|---|---|
| `u64`, `String`, `Vec<T>` | 예 | 예 | 값이 독립적이고 스레드 간 이동·공유 안전 |
| `Rc<T>` | 아니오 | 아니오 | 참조 카운트가 원자적이지 않음 |
| `Cell<T>`, `RefCell<T>` | 예 | 아니오 | 내부 가변성이 스레드 간 동기화를 보장하지 않음 |
| `Mutex<T>` | 예 | 예 | 잠금으로 한 번에 하나만 접근 |
| `Arc<T>` | `T: Send + Sync` | `T: Send + Sync` | 원자적 카운트 + 내부 타입 조건 |
| `*const T`, `*mut T` | 아니오 | 아니오 | 원시 포인터의 안전성을 컴파일러가 모름 |
| `&T` | `T: Sync` | `T: Sync` | 공유 참조의 대상이 Sync 여야 함 |
| `&mut T` | `T: Send` | `T: Sync` | 이동·공유 조건 |

```rust
fn assert_send<T: Send>() {}
fn assert_sync<T: Sync>() {}

assert_send::<String>();
assert_sync::<std::sync::Mutex<Vec<u64>>>();
// assert_send::<std::rc::Rc<u64>>(); // E0277
// assert_sync::<std::cell::Cell<u64>>(); // E0277
```

`Rc` 는 카운트를 비원자적으로 조작하므로 두 스레드가 동시에 clone 하면 카운트가 깨질 수 있습니다. `RefCell` 은 빌림 플래그를 원자적으로 관리하지 않아 두 스레드가 동시에 `borrow_mut` 하면 데이터 레이스가 됩니다. 그래서 둘 다 `Send`/`Sync` 가 아닙니다. 스레드 간 공유가 필요하면 `Arc` 와 `Mutex` 를 씁니다.

`Send`/`Sync` 는 **unsafe 트레이트**입니다. 컴파일러가 자동으로 구현하지만, 직접 구현하려면 내부 불변식을 보증해야 합니다. "내 타입은 괜찮아"라고 `unsafe impl Send` 를 붙이는 것은 컴파일러의 검사를 끄는 것과 같으니, 정말 필요한 경우가 아니면 피합니다.

```mermaid
flowchart TD
    A["값을 다른 스레드로"] --> B{"이동인가 공유인가?"}
    B -- "이동 (move)" --> C{"T: Send?"}
    B -- "공유 (&T)" --> D{"T: Sync?"}
    C -- 예 --> E["가능"]
    C -- 아니오 --> F["E0277: Rc, 원시 포인터 등"]
    D -- 예 --> G["가능"]
    D -- 아니오 --> H["E0277: Cell, RefCell 등"]
    F --> I["Arc<Mutex<T>> 또는 소유권 재설계"]
    H --> I
```

## 핵심 개념 4: 컴파일러는 데이터 레이스를 어떻게 막나

데이터 레이스의 조건은 세 가지가 동시에 성립하는 것입니다.

1. 두 스레드가 같은 메모리에 접근한다.
2. 적어도 하나가 쓰기다.
3. 동기화 없이 동시에 일어난다.

Rust 는 소유권과 빌림 규칙으로 이 조합을 막습니다. 값을 `move` 로 넘기면 원래 스레드는 더 이상 접근할 수 없으므로 "같은 메모리에 둘이 접근"이 성립하지 않습니다. 공유하려면 `&T` 를 넘겨야 하는데, `&mut T` 는 한 번에 하나만 존재할 수 있고, `&T` 를 여러 스레드에 넘기려면 `T: Sync` 여야 합니다. `Sync` 가 아닌 타입은 컴파일 단계에서 거부됩니다.

```rust
let mut data = vec![1, 2, 3];
let handle = thread::spawn(|| data.push(4)); // E0373/E0277: 빌린 데이터와 Send 문제
```

이 코드는 두 가지 이유로 거부됩니다. 클로저가 `data` 를 빌리는데 스레드가 호출자보다 오래 살 수 있고(`'static` 요구), `&mut Vec` 를 스레드로 보내는 것은 `Sync`/수명 규칙에 맞지 않습니다. `move` 를 붙이면 소유권은 넘어가지만, 원본을 더 쓸 수 없습니다.

```rust
let mut data = vec![1, 2, 3];
let handle = thread::spawn(move || {
    data.push(4);
    data
});
let data = handle.join().unwrap();
```

이렇게 소유권을 넘기고 돌려받으면 안전합니다. 공유가 정말 필요하면 `Arc<Mutex<Vec<T>>>` 를 씁니다. 이 조합은 다음 강의에서 자세히 다룹니다.

E0277 오류 메시지는 "trait bound `Rc<u64>: Send` is not satisfied"처럼 어떤 타입이 어떤 트레이트를 만족하지 않는지 알려 줍니다. 이때 `Rc` 를 `Arc` 로 바꾸거나, 공유를 포기하고 소유권을 이동하거나, `Mutex` 로 감싸는 방향으로 고칩니다. `unsafe impl Send` 로 오류를 끄는 것은 마지막 수단이며, 정당한 불변식이 있을 때만입니다.

## 핵심 개념 5: 스레드 수와 작업 분할

스레드를 많이 만들수록 좋은 것은 아닙니다. CPU 코어보다 훨씬 많은 CPU-bound 스레드를 만들면 컨텍스트 스위치와 캐시 경합으로 오히려 느려집니다. `available_parallelism()` 은 논리 코어 수를 알려 주는 힌트입니다.

```rust
let workers = std::thread::available_parallelism()
    .map(|n| n.get())
    .unwrap_or(1);
```

작업을 나누는 기준은 다음과 같습니다.

- **CPU-bound**: 코어 수 안팎의 스레드. 작업을 균등한 덩어리로 나눕니다.
- **I/O-bound**: 스레드가 대기하는 시간이 길어 코어 수보다 많을 수 있지만, 수천 개는 async 가 낫습니다.
- **작업 크기**: 덩어리가 너무 작으면 스레드 생성·join 오버헤드가 계산보다 커집니다. 한 덩어리에 최소 수천 번의 연산이 있도록 합니다.
- **부하 불균형**: `chunks` 는 균등 분할이지만, 작업 시간이 원소마다 다르면 한 스레드가 늦게 끝납니다. 이때는 작업 큐(채널)나 rayon 의 work stealing 이 낫습니다.

```mermaid
sequenceDiagram
    participant Main as 메인 스레드
    participant W1 as worker 1
    participant W2 as worker 2
    Main->>W1: spawn(chunk 1)
    Main->>W2: spawn(chunk 2)
    Main->>Main: 다른 작업 또는 join 대기
    W1-->>Main: join → 결과 1
    W2-->>Main: join → 결과 2
    Main->>Main: 결과 병합
```

스레드 생성 자체도 비쌉니다. 요청마다 스레드를 만들지 말고, 스레드 풀을 재사용하거나 scoped thread 로 요청 범위에서만 만듭니다. 웹 서버라면 런타임(예: tokio)의 워커 풀이 이 역할을 합니다.

또 하나의 숨은 비용은 **거짓 공유(false sharing)** 입니다. 서로 다른 변수라도 같은 64바이트 캐시 라인에 있으면, 한 코어의 쓰기가 다른 코어의 캐시를 무효화합니다. 스레드별 카운터를 하나의 배열에 붙여 두면 성능이 떨어질 수 있습니다. 카운터를 캐시 라인 크기만큼 떨어뜨리거나, 스레드별로 따로 모은 뒤 마지막에 합치는 편이 좋습니다. 이런 문제는 코드만 봐서는 보이지 않으므로 프로파일링으로 확인합니다.

## 실무에서는

- **스레드에 이름을 붙입니다.** `thread::Builder::name` 은 로그·트레이스·프로파일러에서 어느 작업이 느린지 찾는 데 결정적입니다.
- **join 을 반드시 합니다.** 결과가 필요 없어도 `join` 으로 완료를 기다리고 패닉을 관찰합니다. `JoinHandle` 을 버리면 실패를 놓칩니다.
- **패닉 정책을 정합니다.** 스레드 패닉은 프로세스를 죽이지 않고 `join` 의 `Err` 로 돌아옵니다. 요청 하나의 실패를 전체 장애로 키우지 않으려면 `Err` 를 로그로 남기고 계속 진행합니다.
- **공유보다 이동을 먼저 고려합니다.** 데이터를 복사해 넘기거나, 결과만 돌려받으면 락이 필요 없습니다. 공유는 정말 필요할 때만.
- **`Arc<Mutex<T>>` 의 잠금 범위를 짧게.** 다음 강의에서 자세히 다루지만, 스레드 간 공유 상태는 경합의 근원입니다.
- **과도한 스레드 생성 금지.** 요청마다 `spawn` 하면 스레드 폭증으로 메모리와 스케줄러가 버티지 못합니다. 풀·scoped·async 중 하나를 선택합니다.
- **CPU-bound 와 I/O-bound 를 구분합니다.** CPU-bound 에 async 를 쓰면 코어를 오히려 낭비합니다. 계산은 스레드/rayon, 대기는 async 가 적합합니다.
- **Send/Sync 오류를 설계 신호로 읽습니다.** `Rc` 를 스레드에 넘기려다 E0277 이 나면, "이 공유가 정말 필요인가?"를 먼저 묻습니다. 대부분은 소유권을 넘기는 구조로 바꾸면 해결됩니다.

## 정리

- `thread::spawn` 은 OS 스레드를 만들고 `JoinHandle` 을 돌려줍니다. `move` 클로저로 소유권을 넘기고, `join` 으로 결과와 패닉을 받습니다.
- `thread::scope` 는 스택 데이터를 빌리는 스레드를 만들 수 있습니다. scope 가 모든 스레드를 기다리므로 `'static` 없이 안전합니다.
- `Send` 는 소유권 이동, `Sync` 는 공유 참조의 스레드 안전성을 나타내는 자동 트레이트입니다. `Rc`/`Cell`/`RefCell`/원시 포인터는 그 조건을 만족하지 않습니다.
- 컴파일러는 소유권·빌림·Send/Sync 로 데이터 레이스의 세 조건이 동시에 성립하지 않게 막습니다. E0277 은 설계를 바꾸라는 신호입니다.
- 스레드 수는 코어 수와 작업 크기를 고려합니다. CPU-bound 는 코어 안팎, I/O-bound 는 async, 작은 작업은 풀을 씁니다.
- 패닉은 `join` 의 `Err` 로 격리됩니다. 정책을 정해 로그·재시도·중단을 결정합니다.

## 다음 강의 예고

다음 강의 [채널과 공유 상태](/courses/rust/06-concurrency/02-channels-shared-state)에서는 스레드끼리 데이터를 주고받는 방법을 다룹니다. `mpsc` 채널로 소유권을 이동하고, `Arc<Mutex<T>>` 로 공유 상태를 보호하며, 원자 타입으로 가벼운 카운터를 만들고, 데드락을 피하는 설계를 배웁니다. "공유 메모리보다 메시지 전달이 낫다"는 원칙이 언제 통하는지도 확인합니다.

## 더 읽을거리

- [The Rust Programming Language — 16.1 Using Threads to Run Code Simultaneously](https://doc.rust-lang.org/book/ch16-01-threads.html)
- [std::thread 문서](https://doc.rust-lang.org/std/thread/index.html)
- [std::marker::Send 문서](https://doc.rust-lang.org/std/marker/trait.Send.html)
- [std::marker::Sync 문서](https://doc.rust-lang.org/std/marker/trait.Sync.html)
- [Rust Atomics and Locks — Chapter 1](https://marabos.nl/atomics/basics.html)
