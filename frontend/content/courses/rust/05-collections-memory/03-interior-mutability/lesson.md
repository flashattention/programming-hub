---
title: "내부 가변성"
summary: "공유 참조만 있어도 값을 고칠 수 있게 해 주는 내부 가변성(interior mutability)을 배웁니다. Cell·RefCell 의 런타임 빌림 검사, Mutex·RwLock 의 스레드 조율, OnceLock·LazyLock 의 일회성 초기화를 비용과 함께 비교합니다."
duration: 55
level: 중급
tags: [rust, interior-mutability, cell, refcell, mutex, rwlock, onceLock, lazyLock]
requiresKey: false
objectives:
  - "Cell<T> 로 &self 메서드에서 Copy 값을 갱신하는 카운터·통계 구조를 작성할 수 있다"
  - "RefCell<T> 의 borrow/borrow_mut 규칙과 런타임 패닉 조건을 설명하고 try_borrow 로 안전하게 처리할 수 있다"
  - "Mutex·RwLock 을 Arc 와 조합해 여러 스레드의 공유 상태를 보호하고, 잠금 범위와 데드락 위험을 관리할 수 있다"
  - "OnceLock·LazyLock 으로 전역 설정을 한 번만 초기화하고 이후 참조를 공유할 수 있다"
  - "Cell·RefCell·Mutex·RwLock·OnceLock 의 비용과 제약을 비교해 상황에 맞는 도구를 고를 수 있다"
---

## 왜 필요한가요?

Rust 의 기본 규칙은 단순합니다. 값을 고치려면 `&mut T` 가 필요하고, `&mut T` 가 있는 동안에는 다른 참조를 만들 수 없습니다. 이 규칙 덕분에 데이터 레이스와 반복자 무효화를 컴파일 시간에 막을 수 있습니다.

그런데 실제 코드에서는 **`&self` 밖에 없는데 값을 고쳐야 하는** 순간이 자주 생깁니다.

- 캐시 객체의 `get(&self, key)` 는 조회할 때마다 히트·미스 통계를 올려야 합니다.
- 여러 컴포넌트가 같은 감사 로그를 공유하며 각자 메시지를 추가합니다.
- 그래프의 노드가 부모를 가리키는 링크를 생성 후에 한 번 설정합니다.
- 전역 설정을 프로그램 시작 시 한 번만 읽고, 이후 모든 스레드가 공유합니다.
- 웹 서버의 공용 카운터를 요청 처리 스레드들이 함께 증가시킵니다.

이때 `&mut self` 를 요구하면 호출자는 객체를 독점적으로 빌려야 하고, 공유가 불가능해집니다. 그래서 Rust 는 **내부 가변성(interior mutability)** 이라는 우회로를 제공합니다. 겉으로는 `&self` 인데, 내부적으로는 안전한 장치를 통해 값을 바꿉니다. 장치마다 검사 시점과 비용이 다르므로, 무엇을 쓰느냐가 곧 안전성과 성능의 균형입니다.

## 핵심 개념 1: Cell — 값을 통째로 읽고 쓰는 칸

`Cell<T>` 는 가장 단순한 내부 가변성입니다. `get()` 으로 값을 복사해 오고, `set()` 으로 통째로 갈아 끼웁니다. 내부 값에 대한 참조는 줄 수 없습니다. 참조를 주면 다른 곳에서 동시에 바꿀 수 있기 때문입니다.

```rust
use std::cell::Cell;

struct Metrics {
    requests: Cell<u64>,
    errors: Cell<u64>,
}

impl Metrics {
    fn record(&self, ok: bool) {
        self.requests.set(self.requests.get() + 1);
        if !ok {
            self.errors.set(self.errors.get() + 1);
        }
    }
}
```

`record` 가 `&self` 인 점이 핵심입니다. 호출자는 `Metrics` 를 공유 참조로 들고 있어도 통계를 갱신할 수 있습니다. `get`/`set` 은 `T: Copy` 일 때 가장 자연스럽고, `Cell<T>` 는 `T: Default` 이면 `take()` 로 값을 꺼내 기본값을 남길 수 있습니다. `replace()` 는 새 값을 넣고 옛 값을 돌려줍니다.

`Cell` 은 컴파일러가 특별히 최적화하기도 합니다. 단일 스레드에서 `Cell<u64>` 의 읽기·쓰기는 일반 변수 접근과 거의 같은 비용입니다. 다만 `Cell<T>` 는 `Sync` 가 아닙니다. 여러 스레드가 동시에 `set` 하면 경합이 생기므로, 컴파일러가 스레드 간 공유를 막습니다.

`Cell` 이 적합한 경우는 다음과 같습니다.

- 숫자 카운터, 플래그, 작은 상태 값
- `Option<T>` 를 잠깐 꺼내는 슬롯 (`take`)
- 이미 계산한 값을 캐시하는 `Cell<Option<u64>>`
- `Rc` 와 조합해 부모 링크를 한 번 설정 (`OnceCell`)

> [!NOTE]
> `Cell<T>` 에서 `&T` 를 얻으려면 `as_ptr` 같은 unsafe 를 써야 합니다. 안전한 API 만으로는 값의 복사본만 다룰 수 있습니다. "참조가 필요하면 RefCell, 값 복사로 충분하면 Cell"이 첫 번째 판단 기준입니다.

## 핵심 개념 2: RefCell — 빌림 검사를 런타임으로

`RefCell<T>` 는 `&T` 와 `&mut T` 를 모두 제공하지만, 빌림 규칙을 **런타임에** 검사합니다. `borrow()` 는 공유 참조를, `borrow_mut()` 는 가변 참조를 돌려줍니다. 규칙을 어기면 컴파일 오류가 아니라 **패닉**이 납니다.

```rust
use std::cell::RefCell;

let log = RefCell::new(vec!["시작".to_string()]);
log.borrow_mut().push("주문 생성".to_string());
{
    let read = log.borrow();
    assert_eq!(read.len(), 2);
    // let write = log.borrow_mut(); // 여기서 패닉: 공유 빌림이 살아 있음
}
log.borrow_mut().push("종료".to_string());
```

규칙은 컴파일 타임과 같습니다. "공유 여럿 또는 가변 하나". 다만 검사 시점이 실행 중이고, 위반 시 복구할 수 없는 패닉이 기본 동작입니다. `try_borrow()` / `try_borrow_mut()` 는 `Result` 를 돌려주므로, 겹칠 가능성이 있는 코드에서는 이쪽을 씁니다.

`RefCell` 의 진짜 힘은 `Rc` 와의 조합에서 나옵니다.

```rust
let log = Rc::new(RefCell::new(Vec::new()));
let a = Rc::clone(&log);
let b = Rc::clone(&log);
a.borrow_mut().push("A");
b.borrow_mut().push("B");
```

여러 소유자가 같은 데이터를 공유하면서, 각자 필요할 때 잠깐씩 고칩니다. 부모-자식 그래프, 옵저버 목록, 공유 설정 캐시가 이 패턴을 씁니다.

하지만 `Rc<RefCell<T>>` 는 남용하기 쉽습니다. 빌림 검사를 런타임으로 미루면 다음과 같은 문제가 생깁니다.

- **패닉 지점이 숨는다.** 함수 깊은 곳에서 `borrow_mut` 이 겹치면 프로그램이 죽습니다. 컴파일러가 미리 알려 주지 않습니다.
- **빌림 범위를 관리해야 한다.** `borrow_mut()` 의 결과를 변수에 담아 두고 다른 함수를 호출하면, 그 함수 안의 `borrow` 와 충돌할 수 있습니다.
- **비용이 있다.** 빌림 횟수를 세는 런타임 오버헤드와, `Ref`/`RefMut` 가드의 drop 처리가 있습니다.

> [!WARNING]
> `RefCell` 을 빌린 상태에서 같은 `RefCell` 을 다시 빌리는 함수를 호출하지 마세요. `let mut v = cell.borrow_mut(); v.push(compute(&cell));` 같은 코드는 `compute` 안의 `borrow()` 에서 패닉합니다. 빌림을 짧게 잡고, 필요한 값을 먼저 복사해 두는 습관이 중요합니다.

▶ 오른쪽 IDE의 `examples/01_cell_refcell.rs` 를 실행해 보세요. `Cell` 카운터, `Rc<RefCell<Vec>>` 공유 로그, `try_borrow_mut` 의 거부 결과, `Cell::take` 를 한 번에 확인할 수 있습니다.

## 핵심 개념 3: Mutex — 스레드 사이의 한 번에 하나

단일 스레드에서는 `RefCell` 로 충분하지만, 여러 스레드가 같은 값을 고치면 이야기가 달라집니다. `RefCell` 은 `Sync` 가 아니므로 스레드 간 공유가 컴파일 단계에서 막힙니다. 이때 쓰는 것이 `Mutex<T>`(상호 배제, mutual exclusion)입니다.

```rust
use std::sync::{Arc, Mutex};

let counter = Arc::new(Mutex::new(0u64));
let shared = Arc::clone(&counter);
std::thread::spawn(move || {
    let mut guard = shared.lock().unwrap();
    *guard += 1;
}).join().unwrap();
```

`lock()` 은 잠금을 잡고 `MutexGuard<T>` 를 돌려줍니다. 가드는 `Deref`/`DerefMut` 로 내부 값에 접근하게 해 주고, **drop 될 때 자동으로 잠금을 해제**합니다. 그래서 잠금 범위는 가드 변수의 수명과 정확히 일치합니다.

```rust
{
    let mut guard = shared.lock().unwrap();
    *guard += 1;
} // 여기서 잠금 해제
```

잠금을 잡은 채 오래 머물면 다른 스레드가 모두 기다립니다. 파일 I/O, 네트워크 호출, 긴 계산을 가드 안에서 하지 말고, 필요한 값만 복사해 나와서 처리합니다.

`Mutex` 의 또 다른 특징은 **독(poisoning)** 입니다. 잠금을 잡은 스레드가 패닉하면, `Mutex` 는 "데이터가 일관되지 않을 수 있다"고 표시합니다. 이후 `lock()` 은 `Err(PoisonError)` 를 돌려줍니다. `unwrap()` 을 쓰면 연쇄 패닉이 나고, `into_inner()` 로 값을 꺼내 복구할 수도 있습니다.

```rust
let value = match mutex.lock() {
    Ok(guard) => *guard,
    Err(poisoned) => *poisoned.into_inner(),
};
```

데드락은 `Mutex` 의 가장 흔한 사고입니다. 스레드 A 가 X 를 잡고 Y 를 기다리는 동안, 스레드 B 가 Y 를 잡고 X 를 기다리면 둘 다 영원히 멈춥니다.

```mermaid
sequenceDiagram
    participant A as 스레드 A
    participant B as 스레드 B
    A->>A: lock(X) 성공
    B->>B: lock(Y) 성공
    A->>B: lock(Y) 대기
    B->>A: lock(X) 대기
    Note over A,B: 서로가 가진 잠금을 기다려 영원히 멈춤
```

예방법은 규칙입니다. 여러 잠금을 잡아야 하면 **항상 같은 순서**로 잡고, 가능하면 잠금 하나로 상태를 묶습니다. `try_lock` 으로 실패 시 다른 일을 하게 하는 방법도 있지만, 근본적인 해결은 임계 구역을 줄이고 잠금 수를 줄이는 것입니다.

## 핵심 개념 4: RwLock — 읽기는 여럿, 쓰기는 하나

`RwLock<T>` 는 읽기와 쓰기를 구분합니다. `read()` 는 여러 스레드가 동시에 잡을 수 있고, `write()` 는 혼자만 잡습니다. 읽기가 압도적으로 많은 설정·캐시에 적합합니다.

| 구분 | Mutex | RwLock |
|---|---|---|
| 동시 읽기 | 불가(하나) | 가능(여럿) |
| 쓰기 | 하나 | 하나 |
| 구현 비용 | 낮음 | 상대적으로 높음 |
| 적합한 곳 | 쓰기가 잦거나 임계 구역이 짧음 | 읽기가 많고 쓰기가 드묾 |
| 기아(starvation) | 드묾 | 쓰기 기아 가능 |

`RwLock` 이 항상 `Mutex` 보다 빠르지는 않습니다. 읽기 잠금도 카운터를 조작하고, 쓰기 대기열을 관리합니다. 읽기와 쓰기가 비슷하게 섞이면 `Mutex` 가 더 단순하고 예측 가능합니다. "읽기가 90% 이상" 같은 근거가 있을 때 `RwLock` 을 고려하고, 실제 부하로 측정합니다.

`RwLock` 도 독성(poisoning)이 있고, `read()`/`write()` 가 `Result` 를 돌려줍니다. 또 쓰기 기아가 발생할 수 있습니다. 읽기 요청이 계속 들어오면 쓰기가 무한정 기다릴 수 있으므로, 쓰기가 중요한 시스템에서는 공정성 정책을 확인해야 합니다.

▶ 오른쪽 IDE의 `examples/02_mutex_rwlock.rs` 를 실행해 보세요. `Arc<Mutex<u64>>` 로 4개 스레드가 카운터를 증가시키고, `RwLock` 으로 동시 읽기와 단일 쓰기를 수행하며, 패닉 후 독이 든 잠금에서 값을 복구하는 모습을 볼 수 있습니다.

## 핵심 개념 5: OnceLock·LazyLock — 한 번만 초기화

전역 설정은 "프로그램 전체에서 하나, 처음 필요할 때 초기화, 이후 불변"이라는 요구를 가집니다. 예전에는 `lazy_static` 이나 `once_cell` 크레이트를 썼지만, 지금은 표준 라이브러리에 `OnceLock`(1.70)과 `LazyLock`(1.80)이 있습니다.

```rust
use std::sync::OnceLock;

static CONFIG: OnceLock<Config> = OnceLock::new();

fn config() -> &'static Config {
    CONFIG.get_or_init(|| load_config())
}
```

`get_or_init` 은 값이 없을 때만 클로저를 실행합니다. 여러 스레드가 동시에 호출해도 초기화는 한 번만 일어나고, 모두 같은 참조를 받습니다. `set` 은 직접 한 번만 설정할 수 있고, 두 번째 호출은 `Err` 를 돌려줍니다.

`LazyLock` 은 선언과 초기화 식을 함께 적습니다.

```rust
use std::sync::LazyLock;

static ROUTES: LazyLock<HashMap<&'static str, &'static str>> = LazyLock::new(|| {
    HashMap::from([("/orders", "order-service"), ("/health", "ops")])
});
```

`LazyLock` 은 `Deref` 로 내부 값에 접근합니다. 첫 접근에서 초기화되고, 이후에는 `&'static` 처럼 공유됩니다. `OnceLock` 은 "값을 나중에 주입할 수 있다"는 유연함이, `LazyLock` 은 "선언 위치에서 초기화 식이 보인다"는 가독성이 장점입니다.

주의할 점은 전역 상태 자체입니다. 전역은 테스트 간에 상태를 공유해 순서 의존성을 만들고, 의존성을 숨깁니다. 정말 프로세스 전역이어야 하는 설정·라우팅·빌드 정보에만 쓰고, 가능하면 함수 인자로 주입하는 편이 좋습니다.

## 핵심 개념 6: 무엇을 언제 — 비용과 제약

도구 선택은 "스레드 경계를 넘는가"와 "참조가 필요한가"로 갈립니다.

```mermaid
flowchart TD
    A["공유 상태를 고쳐야 함"] --> B{"스레드 경계를 넘나?"}
    B -- 아니오 --> C{"참조가 필요한가?"}
    C -- 아니오 --> D["Cell / OnceCell"]
    C -- 예 --> E["RefCell / Rc&lt;RefCell&gt;"]
    B -- 예 --> F{"읽기가 압도적인가?"}
    F -- 예 --> G["RwLock"]
    F -- 아니오 --> H["Mutex"]
    E --> I{"초기화만 한 번?"}
    H --> I
    G --> I
    I -- 예 --> J["OnceLock / LazyLock 고려"]
```

| 도구 | 검사 시점 | 스레드 공유 | 참조 제공 | 대표 비용 |
|---|---|---|---|---|
| `Cell<T>` | 없음(값 복사) | 불가(!Sync) | 불가 | 거의 없음 |
| `RefCell<T>` | 런타임 | 불가(!Sync) | 가능 | 빌림 카운트, 패닉 위험 |
| `Mutex<T>` | 런타임(잠금) | 가능 | 가능(가드) | 잠금 경합, 독성 |
| `RwLock<T>` | 런타임(잠금) | 가능 | 가능(가드) | 잠금 경합, 기아 |
| `OnceLock<T>` | 초기화 1회 | 가능 | `&T` | 초기화 후 없음 |
| `LazyLock<T>` | 초기화 1회 | 가능 | `&T` | 초기화 후 없음 |
| `AtomicUsize` | CPU 원자 연산 | 가능 | 값 | 경합 시 캐시 라인 |

`RefCell` 과 `Mutex` 는 둘 다 "빌림 검사를 런타임으로" 미루지만, `RefCell` 은 패닉, `Mutex` 는 대기(블로킹)라는 차이가 있습니다. `Mutex` 는 다른 스레드가 잠금을 놓을 때까지 기다리므로 교착이 가능하고, `RefCell` 은 같은 스레드 안에서 겹치면 즉시 패닉합니다.

## 실무에서는

- **`&self` 캐시에는 `Cell`/`RefCell` 을, 공유 서비스에는 `Mutex`/`RwLock` 을.** 캐시 통계처럼 작은 값은 `Cell` 로 충분합니다. `RefCell` 은 참조가 필요할 때만, `Rc<RefCell>` 은 정말 여러 소유자가 있을 때만 씁니다.
- **잠금 범위를 최소화합니다.** `let mut guard = mutex.lock().unwrap();` 를 잡은 뒤 로그 출력·직렬화·네트워크 호출을 하지 않습니다. 필요한 값을 복사해 나와서 처리하고, 쓰기는 마지막에 짧게 합니다.
- **잠금 순서를 문서화합니다.** 두 개 이상의 `Mutex` 를 잡는 코드는 순서를 주석으로 남기고, 가능하면 하나의 상태 구조체로 묶어 잠금을 하나로 만듭니다.
- **독성 정책을 정합니다.** `unwrap()` 은 패닉 전파를 의미합니다. 요청 하나의 실패로 서버 전체가 죽지 않아야 한다면 `into_inner()` 로 복구하거나, 패닉이 나지 않는 코드를 먼저 고칩니다.
- **읽기 전용 공유는 잠금 없이.** `Arc<T>` 만으로 충분한데 `Arc<Mutex<T>>` 를 쓰면 불필요한 경합이 생깁니다. 컴파일러가 `T` 의 `Sync` 를 확인해 주므로, 정말 변경이 필요할 때만 잠금을 추가합니다.
- **전역 초기화는 `OnceLock`/`LazyLock` 으로.** `static mut` 은 unsafe 이고 데이터 레이스 위험이 있습니다. 표준 도구로 대체합니다.
- **내부 가변성이 많아지면 설계를 의심합니다.** `Rc<RefCell<...>>` 가 깊게 중첩되면 소유 관계가 흐려집니다. ID 로 참조하거나, 상태를 한곳에 모아 두는 구조가 더 단순한 경우가 많습니다.

## 정리

- 내부 가변성은 `&self` 로도 값을 고치게 해 주지만, 검사를 컴파일 타임에서 런타임으로 옮기는 대가가 있습니다.
- `Cell<T>` 는 값 복사로 읽고 쓰는 가장 가벼운 도구입니다. Copy 카운터·플래그·`take` 슬롯에 적합하고, 참조는 제공하지 않습니다.
- `RefCell<T>` 는 `borrow`/`borrow_mut` 로 참조를 제공하고, 규칙 위반 시 패닉합니다. `Rc<RefCell<T>>` 는 단일 스레드 공유 가변 그래프의 표준 패턴이지만, 빌림 범위를 짧게 유지해야 합니다.
- `Mutex<T>` 는 스레드 간 상호 배제를 제공합니다. 가드가 drop 되면 잠금이 풀리며, 패닉 시 독성(poisoning)이 생깁니다. 데드락을 피하려면 잠금 순서를 통일하고 범위를 줄입니다.
- `RwLock<T>` 는 읽기 여럿·쓰기 하나입니다. 읽기가 압도적일 때만 이점이 있고, 쓰기 기아를 고려해야 합니다.
- `OnceLock`/`LazyLock` 은 전역 값을 한 번만 초기화하고 `&'static` 로 공유합니다. `static mut` 대신 사용합니다.
- 선택 기준: 스레드 경계 → 참조 필요 여부 → 읽기/쓰기 비율 → 일회성 초기화 여부.

## 다음 강의 예고

다음 강의 [메모리 레이아웃과 성능](/courses/rust/05-collections-memory/04-memory-layout-performance)에서는 눈에 보이지 않는 비용을 다룹니다. 구조체 필드 순서가 만드는 패딩, `enum` 의 태그와 크기, `Option<&T>` 의 널 포인터 최적화, `Vec` 재할당과 `Cow` 를 이용한 복사 지연, 이터레이터의 제로 코스트 추상화를 크기 측정과 할당 카운트로 확인합니다. "빠르다"를 감이 아니라 숫자로 판단하는 습관을 만듭니다.

## 더 읽을거리

- [The Rust Programming Language — 15.5 RefCell\<T\> and the Interior Mutability Pattern](https://doc.rust-lang.org/book/ch15-05-interior-mutability.html)
- [std::cell 문서](https://doc.rust-lang.org/std/cell/index.html)
- [std::sync::Mutex 문서](https://doc.rust-lang.org/std/sync/struct.Mutex.html)
- [std::sync::OnceLock 문서](https://doc.rust-lang.org/std/sync/struct.OnceLock.html)
- [std::sync::LazyLock 문서](https://doc.rust-lang.org/std/sync/struct.LazyLock.html)
- [Rust Atomics and Locks (Mara Bos)](https://marabos.nl/atomics/)
