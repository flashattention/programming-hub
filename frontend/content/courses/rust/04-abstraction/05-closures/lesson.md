---
title: "클로저"
summary: "환경을 캡처하는 익명 함수인 클로저를 배웁니다. 참조·가변 참조·move 캡처, Fn/FnMut/FnOnce 의 차이, 클로저를 반환하는 방법, 함수 포인터와의 관계를 익혀 이터레이터·콜백·설정 주입 코드를 간결하게 작성합니다."
duration: 60
level: 중급
tags: [rust, closures, fn-traits, capture, move, function-pointers]
requiresKey: false
objectives:
  - "클로저가 환경을 캡처하는 세 가지 방식(참조·가변 참조·이동)을 구분할 수 있다"
  - "Fn/FnMut/FnOnce 바운드를 읽고 함수가 클로저를 몇 번 호출할 수 있는지 판단할 수 있다"
  - "move 클로저로 소유권을 넘기고 클로저를 반환하는 함수를 작성할 수 있다"
  - "함수 포인터 fn 과 클로저의 차이를 설명하고 적절히 선택할 수 있다"
  - "이터레이터·정렬·기본값 계산에 클로저를 활용해 반복 코드를 줄일 수 있다"
---

## 왜 필요한가요?

정렬 기준을 바꾸고 싶을 때마다 비교 함수를 새로 만든다고 합시다.

```rust
fn by_price(a: &Item, b: &Item) -> std::cmp::Ordering { a.price.cmp(&b.price) }
fn by_name(a: &Item, b: &Item) -> std::cmp::Ordering { a.name.cmp(&b.name) }

items.sort_by(by_price);
items.sort_by(by_name);
```

기준이 열 개면 함수도 열 개입니다. 게다가 "현재 할인율"이나 "사용자 설정"처럼 주변 값을 함께 써야 하면 함수만으로는 부족합니다. 인자를 더 넘기거나 전역 상태를 만들어야 합니다.

**클로저(closure)** 는 주변 환경을 캡처하는 익명 함수입니다.

```rust
let discount = 0.9;
let final_price = |price: u32| (price as f64 * discount) as u32;

items.sort_by_key(|item| item.price);
let names: Vec<&str> = items.iter().map(|item| item.name.as_str()).collect();
```

`|price: u32| ...` 가 클로저입니다. `discount` 를 따로 인자로 받지 않아도 함수 안에서 사용합니다. 정렬 기준, 필터 조건, 기본값 계산, 콜백을 그 자리에서 짧게 표현할 수 있습니다.

클로저는 단순한 문법 설탕이 아닙니다. **환경을 어떻게 캡처하는가**에 따라 `Fn`, `FnMut`, `FnOnce` 세 가지 트레이트로 분류되고, 이 분류가 함수 시그니처와 소유권에 직접 영향을 줍니다. 이번 강의에서는 캡처 방식부터 반환·저장·함수 포인터까지 차례로 봅니다.

## 핵심 개념 1: 클로저 문법과 캡처

클로저는 `|매개변수| 표현식` 형태입니다.

```rust
let add = |a: i32, b: i32| a + b;
let double = |x| x * 2; // 타입 추론
let log = || println!("시작");
```

한 줄이면 중괄호를 생략할 수 있고, 여러 문장이면 블록을 씁니다. 반환 타입은 대부분 추론되지만, 복잡하면 명시합니다.

```rust
let parse = |raw: &str| -> Option<u32> { raw.trim().parse().ok() };
```

클로저는 정의된 범위의 변수를 자동으로 캡처합니다.

```rust
let rate = 0.9;
let apply = |price: u32| (price as f64 * rate) as u32;
println!("{}", apply(10_000)); // rate 를 공유 참조로 캡처
```

캡처 방식은 클로저가 변수를 어떻게 사용하는지에 따라 정해집니다.

| 사용 방식 | 캡처 | 필요한 트레이트 |
|---|---|---|
| 읽기만 | `&T` | `Fn` |
| 값을 바꿈 | `&mut T` | `FnMut` |
| 소유권을 가져감(이동/소비) | `T` | `FnOnce` |

```rust
let name = String::from("kim");
let greet = || println!("안녕 {name}"); // &name 캡처
greet();
greet(); // 여러 번 호출 가능
println!("{name}"); // 원본 여전히 사용 가능

let mut count = 0;
let mut increment = || {
    count += 1;
    count
};
println!("{}", increment()); // 1
println!("{}", increment()); // 2
```

`increment` 는 `count` 를 가변으로 빌립니다. 그래서 `count` 를 직접 읽거나 다른 클로저가 동시에 빌리면 빌림 충돌이 납니다.

캡처는 클로저를 정의하는 순간의 환경을 기준으로 정해집니다. 같은 변수라도 읽기만 하는 클로저와 값을 바꾸는 클로저를 동시에 만들면, 가변 빌림과 공유 빌림이 겹쳐 E0502 가 납니다. 이런 경우에는 두 클로저를 하나로 합치거나, 값을 복사해 각자 소유하게 하거나, `RefCell` 같은 내부 가변성 도구를 고려합니다. 대부분은 클로저의 범위를 좁히고 필요한 값을 인자로 넘기는 편이 더 단순합니다.

> [!NOTE]
> 클로저의 타입은 이름이 없습니다. 컴파일러가 내부적으로 고유한 타입을 만들기 때문에 `let f: ??? = |x| x;` 처럼 타입을 직접 쓸 수 없습니다. 그래서 함수 인자·반환에서는 `impl Fn(...)` 이나 `Box<dyn Fn(...)>` 을 씁니다.

## 핵심 개념 2: Fn, FnMut, FnOnce

클로저를 받는 함수는 트레이트 바운드로 "몇 번, 어떻게 호출할 수 있는가"를 표현합니다.

```rust
fn call_once<F: FnOnce() -> String>(f: F) -> String {
    f()
}

fn call_twice<F: Fn() -> u32>(f: F) -> (u32, u32) {
    (f(), f())
}

fn call_mut<F: FnMut() -> u32>(mut f: F) -> u32 {
    f();
    f()
}
```

| 트레이트 | 호출 방식 | 예 |
|---|---|---|
| `Fn` | 여러 번, `&self` | 읽기만 하는 클로저 |
| `FnMut` | 여러 번, `&mut self` | 카운터, 누적기 |
| `FnOnce` | 한 번, `self` | 값을 소비하는 클로저 |

관계는 포함 관계입니다. `Fn` 은 `FnMut` 이고, `FnMut` 은 `FnOnce` 입니다. 그래서 `FnOnce` 를 요구하는 함수에 `Fn` 클로저를 넘길 수 있지만, 반대는 안 됩니다.

```rust
fn consume<F: FnOnce()>(f: F) { f(); }

let text = String::from("hello");
let closure = move || drop(text); // text 를 소비 → FnOnce
consume(closure);
```

`move` 클로저가 캡처한 값을 소비하면 `FnOnce` 가 됩니다. 한 번만 호출할 수 있으므로 `call_twice` 에는 넘길 수 없습니다.

함수 인자에서 `impl Fn` 을 쓰면 간결합니다.

```rust
fn apply_twice(f: impl Fn(i32) -> i32, value: i32) -> i32 {
    f(f(value))
}
```

`FnMut` 이 필요하면 `mut f: impl FnMut(...)` 처럼 매개변수를 `mut` 로 받아야 합니다. 클로저 내부 상태를 바꾸려면 호출하는 쪽에서 가변 접근이 필요하기 때문입니다.

## 핵심 개념 3: move 캡처

`move` 를 붙이면 클로저가 환경을 소유권째 가져갑니다.

```rust
let message = String::from("배포 완료");
let notify = move || println!("{message}");
notify();
// println!("{message}"); // E0382: message 가 move 됨
```

`move` 는 클로저가 다른 스레드로 이동하거나, 함수에서 반환되어 원본보다 오래 살아야 할 때 필요합니다. `String` 같은 소유 타입을 참조로 캡처하면 원본이 먼저 사라질 수 있기 때문입니다.

```rust
fn make_greeter(name: String) -> impl Fn() -> String {
    move || format!("안녕하세요, {name}님")
}

let greet = make_greeter(String::from("kim"));
println!("{}", greet());
```

`move` 없이 `name` 을 빌리면 `name` 은 함수가 끝날 때 사라지므로 반환된 클로저가 댕글링 참조를 갖게 됩니다. 컴파일러는 이를 허용하지 않습니다.

`move` 는 모든 변수를 이동시키지만, `Copy` 타입은 복사됩니다.

```rust
let limit = 10; // i32: Copy
let check = move |value: i32| value < limit;
```

`limit` 은 복사되므로 원본을 계속 쓸 수 있습니다. 반면 `String` 은 이동합니다.

> [!WARNING]
> `move` 클로저가 참조를 캡처하면 그 참조 자체를 이동합니다. 참조가 가리키는 값의 라이프타임은 여전히 중요합니다. `'static` 이 필요한 곳에 짧은 참조를 담으면 컴파일 오류가 납니다.

## 핵심 개념 4: 클로저를 반환하고 저장하기

클로저를 반환하는 함수는 `impl Fn` 을 씁니다.

```rust
fn make_adder(delta: i32) -> impl Fn(i32) -> i32 {
    move |value| value + delta
}

let add_three = make_adder(3);
println!("{}", add_three(4)); // 7
```

`impl Fn(i32) -> i32` 는 "이 트레이트를 구현한 어떤 타입"을 뜻합니다. 호출자는 구체 타입을 모르지만 호출할 수 있습니다. 클로저가 캡처한 값이 있으면 `move` 가 거의 필수입니다.

서로 다른 클로저를 한 컬렉션에 담으려면 타입을 지워야 합니다.

```rust
let operations: Vec<Box<dyn Fn(i32) -> i32>> = vec![
    Box::new(|x| x + 1),
    Box::new(|x| x * 2),
    Box::new(|x| x - 3),
];
for op in &operations {
    println!("{}", op(10));
}
```

`impl Fn` 은 하나의 구체 타입으로 고정되므로 `Vec<impl Fn>` 에 서로 다른 클로저를 담을 수 없습니다. `Box<dyn Fn>` 는 각 클로저를 힙에 두고 트레이트 객체로 담습니다.

구조체 필드에 저장할 때는 제네릭을 쓸 수 있습니다.

```rust
struct Retry<F: Fn(u32) -> bool> {
    should_retry: F,
    max_attempts: u32,
}

impl<F: Fn(u32) -> bool> Retry<F> {
    fn run(&self) -> Option<u32> {
        (1..=self.max_attempts).find(|attempt| !(self.should_retry)(*attempt))
    }
}
```

제네릭 필드는 정적 디스패치이고, `Box<dyn Fn>` 필드는 동적 디스패치입니다. 설정·플러그인처럼 런타임에 바뀌면 `Box<dyn Fn>`, 핫패스면 제네릭을 고릅니다.

## 핵심 개념 5: 함수 포인터와 클로저

환경을 캡처하지 않는 클로저는 함수 포인터 `fn` 으로 변환될 수 있습니다.

```rust
fn double(value: i32) -> i32 {
    value * 2
}

let pointer: fn(i32) -> i32 = double;
let closure: fn(i32) -> i32 = |value| value * 2; // 캡처 없음

println!("{} {}", pointer(3), closure(4));
```

`fn` 타입은 크기가 8바이트이고, 캡처 환경이 없습니다. 반면 캡처하는 클로저는 환경 크기만큼 커집니다.

```rust
let offset = 10;
let add = |value| value + offset;
println!("{}B vs {}B", std::mem::size_of_val(&double), std::mem::size_of_val(&add));
```

`Option::map`, `Iterator::map` 같은 함수는 `FnOnce`/`FnMut` 를 받으므로 함수 포인터와 클로저를 모두 넘길 수 있습니다.

```rust
let values = [1, 2, 3];
let doubled: Vec<i32> = values.iter().map(|v| v * 2).collect();
let via_fn: Vec<i32> = values.iter().map(|v| double(*v)).collect();
```

함수 포인터가 필요한 API(예: C 콜백, `fn` 타입 필드)가 아니라면, 보통은 제네릭 `impl Fn` 이 더 유연하고 빠릅니다. `fn` 은 "캡처가 없다"는 사실을 타입으로 못 박고 싶을 때 유용합니다.

```mermaid
flowchart TD
    A["클로저가 환경을 쓰는가?"] -->|"아니오"| B["fn 포인터로 변환 가능"]
    A -->|"예"| C{"값을 바꾸는가?"}
    C -->|"아니오, 읽기만"| D["Fn"]
    C -->|"예"| E["FnMut"]
    D --> F["FnMut ⊂ FnOnce"]
    E --> F
    F --> G["한 번만 호출하거나 소비하면 FnOnce"]
```

## 핵심 개념 6: 클로저를 잘 쓰는 법

- **작게 유지합니다.** 클로저가 20줄을 넘으면 이름 있는 함수로 추출하세요. 디버거 스택과 로그에서 이름이 보입니다.
- **캡처 범위를 좁힙니다.** 필요한 값만 캡처하면 빌림 충돌이 줄고, `move` 로 넘기는 데이터도 작아집니다.
- **`move` 는 필요할 때만.** 반환·스레드·저장이 아니면 참조 캡처가 더 유연합니다.
- **`FnMut` 매개변수는 `mut` 로 받습니다.** `f: impl FnMut()` 만 쓰고 내부에서 호출하면 컴파일 오류가 납니다.
- **`Box<dyn Fn>` 의 할당을 의식합니다.** 콜백을 수천 개 등록하면 힙 할당이 누적됩니다.
- **이터레이터 체인과 궁합이 좋습니다.** `map`, `filter`, `sort_by_key`, `unwrap_or_else` 에 짧은 클로저를 넘기세요.

```rust
let mut orders = vec![("A", 3_000), ("B", 1_000), ("C", 2_000)];
orders.sort_by_key(|(_, amount)| *amount);
let cheap_total: u32 = orders
    .iter()
    .filter(|(_, amount)| *amount < 2_500)
    .map(|(_, amount)| *amount)
    .sum();
println!("{cheap_total}");
```

▶ 오른쪽 IDE의 `examples/01_capture.rs` 를 실행해 보세요. 참조·가변 참조·move 캡처와 호출 횟수에 따른 트레이트를 확인합니다.

▶ `examples/02_fn_traits.rs` 에서는 `Fn`/`FnMut`/`FnOnce` 바운드와 클로저 반환을 연습합니다.

▶ `examples/03_fn_pointers.rs` 에서는 함수 포인터, `Option::map`, 정렬 키, 구조체 필드 클로저를 확인합니다.

## 실무에서는

- **정렬·필터 기준은 클로저로.** `sort_by_key(|item| item.price)` 는 이름 있는 함수보다 의도가 가깝습니다. 키 계산이 비싸면 `sort_by_cached_key` 를 고려합니다.
- **설정 주입은 `move` 클로저로.** 할인율·재시도 횟수·로그 함수를 캡처한 클로저를 만들어 의존성을 주입하면 테스트가 쉬워집니다.
- **콜백 목록은 `Box<dyn Fn>`.** 이벤트 핸들러를 여러 개 등록하고 런타임에 추가·제거해야 한다면 트레이트 객체가 자연스럽습니다.
- **스레드에는 `move` 와 `Send`.** `std::thread::spawn` 에 넘기는 클로저는 `'static + Send` 여야 합니다. 참조를 넘기려면 scoped thread 를 씁니다(동시성 강의).
- **클로저에서 panic 을 조심합니다.** `unwrap_or_else` 안에서 panic 하면 기본값 계산이 실패를 숨깁니다. 복구 가능한 오류는 `Result` 로.
- **`Fn` 바운드를 너무 좁히지 않습니다.** 한 번만 호출하면 `FnOnce` 로 충분한데 `Fn` 을 요구하면 소유권을 이동하는 클로저를 받을 수 없습니다.

## 정리

- 클로저는 환경을 캡처하는 익명 함수입니다. 읽기만 하면 `Fn`, 값을 바꾸면 `FnMut`, 소유권을 소비하면 `FnOnce` 가 됩니다.
- `Fn ⊂ FnMut ⊂ FnOnce` 관계이므로, 더 넓은 바운드를 요구하는 함수에 더 좁은 클로저를 넘을 수 있습니다.
- `move` 는 환경을 소유권째 캡처합니다. 클로저를 반환하거나 스레드로 보낼 때 필요합니다.
- 클로저를 반환하려면 `impl Fn(...)` 을, 이종 컬렉션에 담으려면 `Box<dyn Fn(...)>` 을 씁니다.
- 캡처가 없는 클로저는 `fn` 포인터로 변환됩니다. `fn` 은 크기가 작고 캡처가 없음을 타입으로 보장합니다.
- 클로저는 짧게, 캡처는 좁게, `move` 는 필요할 때만. 이터레이터·정렬·기본값 계산과 궁합이 좋습니다.

## 다음 강의 예고

다음 강의 [이터레이터](/courses/rust/04-abstraction/06-iterators)에서는 `Iterator` 트레이트를 직접 구현하고, 어댑터와 소비자를 조합해 지연 평가 파이프라인을 만듭니다. 클로저가 이터레이터 체인에서 어떻게 동작하는지, `collect`·`fold`·`flat_map` 의 비용은 어떤지 확인합니다.

## 더 읽을거리

- [The Rust Programming Language — 13.1 Closures](https://doc.rust-lang.org/book/ch13-01-closures.html)
- [Rust Reference — Closure expressions](https://doc.rust-lang.org/reference/expressions/closure-expr.html)
- [std::ops::Fn](https://doc.rust-lang.org/std/ops/trait.Fn.html)
- [Rust by Example — Closures](https://doc.rust-lang.org/rust-by-example/fn/closures.html)
- [Rust Performance Book — Closures](https://nnethercote.github.io/perf-book/compile-times.html)
