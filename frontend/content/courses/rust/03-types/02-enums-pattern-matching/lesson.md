---
title: "열거형과 패턴 매칭"
summary: "서로 다른 데이터를 담는 enum 변형(variant)으로 '여러 모양 중 하나'인 상태를 표현하고, match 로 빠짐없이 처리하는 법을 배웁니다. if let·while let·let else, 범위·가드·@ 바인딩·or 패턴·구조 분해까지 익혀 주문 이벤트와 CLI 명령 파서를 안전하게 작성합니다."
duration: 60
level: 초급
tags: [rust, enum, match, pattern-matching, if-let, let-else]
requiresKey: false
objectives:
  - "데이터를 담는 enum 을 정의하고 변형마다 다른 필드를 갖게 할 수 있다"
  - "match 로 모든 변형을 처리하고, 컴파일러의 비망라성 오류를 읽고 고칠 수 있다"
  - "구조 분해·범위·가드·@ 바인딩·or 패턴을 조합해 복잡한 조건을 표현할 수 있다"
  - "if let·while let·let else 를 상황에 맞게 골라 조기 반환과 반복 처리를 작성할 수 있다"
  - "문자열 상태 코드 대신 enum 으로 상태 기계를 설계하고 파싱 경계에서 검증할 수 있다"
---

## 왜 필요한가요?

주문 상태를 문자열로 관리하는 코드를 생각해 봅시다.

```rust
let status = String::from("paid");
if status == "paid" {
    ship(&order);
} else if status == "shipped" {
    // ...
}
```

`"payed"`, `"PAID"`, `"completed"` 같은 오타가 들어와도 컴파일러는 막지 못합니다. 상태마다 필요한 데이터도 제각각입니다. 결제 완료 상태에는 결제 수단과 승인 번호가 필요하고, 배송 중 상태에는 운송장 번호가 필요하며, 취소 상태에는 사유가 필요합니다. 문자열 하나와 `HashMap<String, String>` 으로 이 모두를 담으면 "배송 중인데 결제 수단이 없는" 상태도 만들 수 있습니다.

**열거형(enum)** 은 값이 가질 수 있는 모양을 타입으로 못 박습니다.

```rust
enum OrderEvent {
    Placed { id: u64, total: u32 },
    Paid { id: u64, method: String },
    Shipped { id: u64, carrier: String, tracking: String },
    Cancelled { id: u64, reason: String },
}
```

이 타입의 값은 네 모양 중 정확히 하나입니다. `Shipped` 라면 `carrier` 와 `tracking` 이 반드시 있고, `Placed` 에는 `method` 가 없습니다. 다른 언어의 enum 이 정수 상수에 이름을 붙이는 수준이라면, Rust 의 enum 은 **각 변형이 서로 다른 데이터를 가질 수 있는 태그가 붙은 공용체(tagged union)** 입니다.

그리고 이 모양을 꺼내는 도구가 **패턴 매칭(pattern matching)** 입니다. `match` 는 모든 변형을 다뤘는지 컴파일 시간에 확인합니다. 나중에 `Refunded` 변형을 추가하면, 그것을 처리하지 않은 모든 `match` 가 컴파일 오류로 바뀝니다. 문자열 상태 코드에서는 절대 얻을 수 없는 안전망입니다.

## 핵심 개념 1: 데이터를 담는 enum

enum 은 변형 이름과 함께 각 변형이 담을 데이터를 선언합니다.

```rust
#[derive(Debug, Clone, PartialEq)]
enum PaymentMethod {
    Card { last4: String },
    BankTransfer { bank: String },
    Points(u32),
}

#[derive(Debug, Clone, PartialEq)]
enum OrderEvent {
    Placed { id: u64, total: u32 },
    Paid { id: u64, method: PaymentMethod },
    Shipped { id: u64, carrier: String },
    Cancelled { id: u64, reason: String },
}
```

변형은 세 가지 모양을 섞어 쓸 수 있습니다.

| 모양 | 예 | 꺼낼 때 |
|---|---|---|
| 유닛 변형 | `Cancelled` | 이름만 매칭 |
| 튜플 변형 | `Points(u32)` | `Points(p)` |
| 구조체 변형 | `Card { last4 }` | `Card { last4 }` |

메모리에서는 **태그(tag)** 와 **가장 큰 변형의 payload** 를 합친 크기로 표현됩니다. 태그는 "지금 어떤 변형인가"를 나타내는 정수입니다. `OrderEvent` 의 크기는 가장 큰 변형을 담을 수 있는 만큼이고, 작은 변형도 같은 크기를 차지합니다. 이 점은 나중에 메모리 레이아웃 강의에서 자세히 봅니다.

`Option<T>` 도 enum 입니다.

```rust
enum Option<T> {
    Some(T),
    None,
}
```

`Result<T, E>` 도 `Ok(T)` 와 `Err(E)` 두 변형을 가진 enum 입니다. 다음 강의에서 이 둘을 집중적으로 다룹니다. 지금은 "값이 없을 수 있음"과 "실패할 수 있음"이 모두 enum 으로 표현된다는 사실만 기억하면 됩니다.

> [!NOTE]
> enum 의 변형 이름은 타입 이름과 같은 공간에 있지 않습니다. `PaymentMethod::Card` 처럼 타입을 붙여야 합니다. `use PaymentMethod::*;` 로 줄일 수 있지만, 이름 충돌을 피하려고 보통은 붙여 씁니다.

## 핵심 개념 2: match — 빠짐없이 꺼내기

`match` 는 값의 모양을 검사하고, 맞는 갈래(arm)의 코드를 실행합니다.

```rust
fn describe(event: &OrderEvent) -> String {
    match event {
        OrderEvent::Placed { id, total } => format!("주문 {id} 접수: {total}원"),
        OrderEvent::Paid { id, method } => match method {
            PaymentMethod::Card { last4 } => format!("주문 {id} 카드 결제 (끝자리 {last4})"),
            PaymentMethod::BankTransfer { bank } => format!("주문 {id} {bank} 이체"),
            PaymentMethod::Points(points) => format!("주문 {id} 포인트 {points}P 결제"),
        },
        OrderEvent::Shipped { id, carrier } => format!("주문 {id} {carrier} 배송 시작"),
        OrderEvent::Cancelled { id, reason } => format!("주문 {id} 취소: {reason}"),
    }
}
```

몇 가지 성질이 있습니다.

- **match 는 표현식입니다.** 각 arm 의 값이 전체 값이 되므로, 위처럼 `String` 을 돌려주는 함수에서 바로 반환할 수 있습니다.
- **모든 경우를 다뤄야 합니다.** `Cancelled` arm 을 빼면 E0004(non-exhaustive patterns)가 납니다. 컴파일러는 빠진 변형 이름까지 알려 줍니다.
- **바인딩은 참조를 꺼냅니다.** `event: &OrderEvent` 를 매칭하면 `id` 는 `&u64`, `method` 는 `&PaymentMethod` 가 됩니다. 복사 없이 안을 들여다봅니다.
- **arm 은 위에서부터 검사합니다.** 겹치는 패턴이 있으면 먼저 맞는 것이 이깁니다. 그래서 구체적인 패턴을 위에, 포괄적인 패턴을 아래에 둡니다.

```text
error[E0004]: non-exhaustive patterns: `Cancelled { .. }` not covered
  --> main.rs:8:11
   |
 8 |     match event {
   |           ^^^^^ pattern `Cancelled { .. }` not covered
```

이 오류는 "실수"가 아니라 "새 상태를 처리할 기회"입니다. `_ => ...` 로 뭉개면 새 변형이 추가되어도 컴파일러가 알려 주지 않으므로, 도메인 enum 에서는 가급적 모든 변형을 명시합니다. `_` 는 정말로 나머지가 모두 같을 때만 씁니다.

match 로 값을 소비할 수도 있습니다. `match event` (참조 아님)로 매칭하면 `String` 필드가 이동할 수 있습니다. 출력만 할 거라면 `&event` 로 매칭하거나, `match &event` 처럼 참조를 넘기세요. 소유권을 가져가야 하는 변환은 `match event` 가 자연스럽습니다.

## 핵심 개념 3: 패턴 문법 — 범위, 가드, @, or

패턴은 변형 이름만 쓰는 것이 아닙니다. 조건을 정교하게 표현하는 도구가 있습니다.

```rust
enum Command {
    Quit,
    Move { x: i32, y: i32 },
    Write(String),
    ChangeColor(u8, u8, u8),
}

fn run(cmd: Command) {
    match cmd {
        Command::Quit => println!("종료"),
        Command::Move { x: 0, y: 0 } => println!("제자리"),
        Command::Move { x, y } if x.abs() > 100 || y.abs() > 100 => {
            println!("범위 밖 이동 ({x}, {y})");
        }
        Command::Move { x, y } => println!("이동 ({x}, {y})"),
        Command::Write(text) => println!("쓰기: {text}"),
        Command::ChangeColor(r, g, b) => println!("색상 #{r:02X}{g:02X}{b:02X}"),
    }
}
```

- **리터럴 패턴**: `x: 0` 처럼 특정 값과 비교합니다.
- **가드(guard)**: `if x.abs() > 100` 처럼 패턴이 맞은 뒤 추가 조건을 검사합니다. 가드가 거짓이면 다음 arm 으로 넘어갑니다.
- **범위 패턴**: `1..=5`, `'a'..='z'` 처럼 범위를 매칭합니다. `..=` 는 양 끝을 포함합니다.
- **@ 바인딩**: `n @ 1..=5` 는 "1~5 범위이면서 그 값을 `n` 에 담는다"는 뜻입니다.
- **or 패턴**: `Command::Quit | Command::Write(_)` 처럼 여러 패턴을 하나의 arm 으로 묶습니다.

```rust
fn severity_label(level: u8) -> &'static str {
    match level {
        0 => "없음",
        n @ 1..=3 => {
            println!("낮은 단계 {n}");
            "낮음"
        }
        4..=6 => "보통",
        7 | 8 => "높음",
        9 | 10 => "치명적",
        _ => "범위 밖",
    }
}
```

구조 분해도 강력합니다. 튜플, 구조체, 중첩된 enum, 슬라이스를 한 번에 펼칠 수 있습니다.

```rust
struct Point { x: i32, y: i32 }

let p = Point { x: 3, y: -2 };
let Point { x, y } = p;

let pair = (1, "둘");
let (number, word) = pair;

let values = [10, 20, 30, 40];
match values {
    [first, .., last] => println!("처음 {first}, 끝 {last}"),
    [] => println!("비어 있음"),
}
```

`..` 는 "나머지"를 뜻합니다. 구조체에서는 `Point { x, .. }`, 튜플에서는 `(first, ..)`, 슬라이스에서는 `[first, .., last]` 처럼 씁니다. `..` 를 쓰면 나머지 필드를 무시합니다.

> [!WARNING]
> match arm 의 순서가 결과를 바꿉니다. `n @ 1..=3` 을 `4..=6` 뒤에 두면 1~3은 앞 arm 에서 이미 처리되어 도달하지 않습니다. 컴파일러는 도달 불가능한 arm 을 경고(unreachable pattern)로 알려 주지만, 경고를 무시하면 논리가 조용히 틀어집니다.

## 핵심 개념 4: if let, while let, let else

모든 경우를 다룰 필요가 없을 때는 `match` 가 과합니다. 이때 쓰는 축약 문법이 있습니다.

**if let** 은 한 가지 모양만 처리합니다.

```rust
let event = OrderEvent::Paid {
    id: 7,
    method: PaymentMethod::Card { last4: String::from("4242") },
};

if let OrderEvent::Paid { id, method } = &event {
    println!("결제 이벤트 {id}: {method:?}");
}
```

`else` 를 붙일 수는 있지만, 모든 경우를 강제하지는 않습니다. 나머지 변형은 조용히 무시됩니다. 그래서 if let 은 "관심 있는 경우 하나"를 처리할 때만 쓰고, 도메인 상태 전이처럼 빠짐이 있으면 안 되는 곳에는 match 를 씁니다.

**while let** 은 패턴이 맞는 동안 반복합니다.

```rust
let mut stack = vec![1, 2, 3];
while let Some(top) = stack.pop() {
    println!("꺼냄 {top}");
}
```

`Vec::pop()` 은 `Option<T>` 를 돌려주므로, 비면 `None` 이 되어 루프가 끝납니다. 반복자로 표현할 수 있는 일은 다음 모듈의 이터레이터가 더 간결하지만, 큐·스택을 소비하는 루프에는 while let 이 잘 맞습니다.

**let else** 는 "맞지 않으면 여기서 빠져나간다"를 표현합니다.

```rust
fn parse_port(raw: &str) -> u16 {
    let Ok(port) = raw.parse::<u16>() else {
        eprintln!("포트가 숫자가 아닙니다: {raw}");
        return 0;
    };
    port
}
```

`let Ok(port) = ... else { ... };` 에서 else 블록은 **반드시 발산(return, break, panic 등)해야** 합니다. 그래서 성공한 뒤의 코드는 `port` 가 유효하다고 믿고 쓸 수 있습니다. 중첩된 if let 보다 읽기 쉽고, 조기 반환이 많은 파서에서 특히 유용합니다.

**matches!** 는 패턴 일치 여부만 `bool` 로 알고 싶을 때 씁니다.

```rust
let is_critical = matches!(event, OrderEvent::Cancelled { .. });
println!("취소 이벤트? {is_critical}");
```

`matches!(value, pattern)` 은 `match value { pattern => true, _ => false }` 의 축약입니다. 패턴에 가드를 붙일 수도 있습니다.

```mermaid
flowchart TD
    A["값의 모양을 검사"] --> B{"모든 경우를<br/>다뤄야 하나?"}
    B -->|"예"| C["match<br/>빠진 변형은 컴파일 오류"]
    B -->|"아니오"| D{"한 가지만<br/>처리하면 되나?"}
    D -->|"예"| E["if let"]
    D -->|"반복"| F["while let"]
    D -->|"실패 시 조기 종료"| G["let else"]
    C --> H["패턴: 리터럴·범위·가드·@·or"]
    H --> I["구조 분해로 필드 꺼내기"]
```

## 핵심 개념 5: 참조 매칭과 소유권

패턴 매칭은 값를 이동시킬 수 있습니다. 이 점이 초보자를 가장 자주 놀라게 합니다.

```rust
let event = OrderEvent::Paid {
    id: 1,
    method: PaymentMethod::Points(500),
};

match event {
    OrderEvent::Paid { method, .. } => {
        println!("{method:?}");
    }
    _ => {}
}
// println!("{event:?}"); // E0382: event 가 이동됨
```

`match event` 는 `event` 를 소비하고, `method` 가 `PaymentMethod` 를 이동시킵니다. 이후 `event` 를 쓰면 오류가 납니다. 출력만 하고 원본을 유지하려면 `match &event` 로 참조를 매칭하세요. 그러면 `method` 는 `&PaymentMethod` 가 되고 이동이 없습니다.

```rust
match &event {
    OrderEvent::Paid { method, .. } => println!("{method:?}"),
    _ => {}
}
println!("{event:?}"); // OK
```

`ref` 키워드로 필드만 빌릴 수도 있습니다. `OrderEvent::Paid { ref method, .. }` 는 `method` 를 참조로 묶습니다. 요즘 Rust 에서는 `match &event` 가 더 흔하지만, 기존 코드를 읽을 때 `ref` 를 만날 수 있습니다. 반대로 `ref mut` 은 가변 참조를 묶습니다.

Copy 타입은 이동 대신 복사되므로 이런 걱정이 없습니다. `u64`, `bool`, `Severity` 같은 작은 enum 은 Copy 로 만들 수 있습니다. `String` 이나 `Vec` 을 담은 변형은 Copy 가 될 수 없습니다.

## 핵심 개념 6: 상태 기계와 파싱 경계

enum 의 진짜 힘은 **잘못된 상태를 표현할 수 없게 만드는 것**입니다.

```rust
enum OrderState {
    Placed,
    Paid { approval: String },
    Shipped { tracking: String },
    Delivered { signed_by: String },
    Cancelled { reason: String },
}

enum Transition {
    Pay { approval: String },
    Ship { tracking: String },
    Deliver { signed_by: String },
    Cancel { reason: String },
}

fn apply(state: OrderState, transition: Transition) -> Result<OrderState, String> {
    match (state, transition) {
        (OrderState::Placed, Transition::Pay { approval }) => Ok(OrderState::Paid { approval }),
        (OrderState::Paid { .. }, Transition::Ship { tracking }) => Ok(OrderState::Shipped { tracking }),
        (OrderState::Shipped { .. }, Transition::Deliver { signed_by }) => Ok(OrderState::Delivered { signed_by }),
        (OrderState::Placed | OrderState::Paid { .. }, Transition::Cancel { reason }) => {
            Ok(OrderState::Cancelled { reason })
        }
        (state, transition) => Err(format!("허용되지 않는 전이: {state:?} → {transition:?}")),
    }
}
```

이 함수는 "배송 완료에서 결제" 같은 전이를 타입으로 막지는 않지만, 모든 조합을 한곳에서 검사하고 허용되지 않은 조합을 명시적으로 거부합니다. 상태와 전이를 각각 enum 으로 두면 경우의 수가 표로 보이고, 테스트해야 할 조합도 명확해집니다.

외부 입력은 문자열입니다. 문자열을 enum 으로 바꾸는 **파싱 경계**에서 한 번만 검증하면, 안쪽 코드는 유효한 상태만 다룹니다.

```rust
fn parse_status(raw: &str) -> Option<OrderState> {
    match raw.trim().to_ascii_lowercase().as_str() {
        "placed" => Some(OrderState::Placed),
        "cancelled" => Some(OrderState::Cancelled { reason: String::from("사유 미기재") }),
        _ => None,
    }
}
```

`to_ascii_lowercase()` 는 새 String 을 만들므로, 성능이 중요한 파서에서는 `eq_ignore_ascii_case` 를 쓰거나 바이트 단위로 비교합니다. 어쨌든 "문자열 → enum" 변환은 경계에서 끝내고, 내부 함수는 enum 만 받게 하세요.

```mermaid
flowchart LR
    A["외부 입력<br/>paid, shipped"] --> B["파싱 경계<br/>parse_status"]
    B -->|"유효"| C["OrderState enum"]
    B -->|"무효"| D["None / Err"]
    C --> E["match 로 상태별 처리"]
    E --> F["전이 함수"]
    F --> G["새 OrderState"]
```

▶ 오른쪽 IDE의 `examples/01_enum_basics.rs` 를 실행해 보세요. 변형마다 다른 데이터를 담은 enum 과 중첩 match 를 볼 수 있습니다.

▶ `examples/02_patterns.rs` 에서는 범위·가드·@·or·슬라이스 패턴을 한 번에 연습합니다.

▶ `examples/03_if_let.rs` 에서는 if let·while let·let else·matches! 로 명령 파서를 작성합니다.

## 실무에서는

- **문자열 상태 코드를 enum 으로 바꿉니다.** DB 나 API 경계에서는 문자열을 받되, 도메인 안으로 들어오는 순간 enum 으로 변환합니다. 오타와 미지의 상태를 경계에서 걸러 낼 수 있습니다.
- **`_ =>` 를 조심합니다.** 도메인 enum 에 포괄 arm 을 두면 새 변형이 추가될 때 컴파일러가 알려 주지 않습니다. 정말로 나머지가 동일할 때만 쓰고, 그렇지 않으면 변형을 모두 나열합니다.
- **상태와 데이터를 함께 둡니다.** `status: String` 과 `tracking: Option<String>` 을 따로 두면 "배송 중인데 운송장 없음"이 가능합니다. `Shipped { tracking }` 처럼 상태 안에 데이터를 넣으면 그런 조합 자체가 만들어지지 않습니다.
- **match arm 이 길어지면 함수로 나눕니다.** arm 안에서 20줄을 처리하면 match 의 구조가 보이지 않습니다. arm 은 "어떤 경우인가"만 남기고, 처리는 이름 있는 함수로 추출합니다.
- **테스트는 조합 표로 만듭니다.** 상태 × 전이의 표를 그리고, 허용/거부를 각각 테스트합니다. enum 이면 `match` 가 빠짐을 잡아 주므로 표가 코드와 어긋나기 어렵습니다.
- **CLI 파서는 let else 로 평평하게.** 중첩 if let 은 들여쓰기가 깊어집니다. `let Some(x) = ... else { return ... };` 로 실패를 먼저 처리하면 성공 경로가 왼쪽에 곧게 남습니다.

## 정리

- enum 은 "여러 모양 중 하나"를 표현하고, 변형마다 다른 데이터를 담을 수 있습니다. `Option` 과 `Result` 도 enum 입니다.
- `match` 는 모든 변형을 다뤄야 하며, 빠진 변형은 E0004 로 알려 줍니다. match 자체가 값을 만드는 표현식입니다.
- 패턴에는 리터럴·범위·가드·@ 바인딩·or·구조 분해·슬라이스 패턴이 있습니다. arm 순서가 의미를 바꿉니다.
- if let 은 한 경우만, while let 은 반복, let else 는 실패 시 조기 종료, matches! 는 bool 판정에 씁니다.
- `match value` 는 값을 소비할 수 있고, `match &value` 는 참조를 꺼내 이동을 피합니다.
- 상태를 enum 으로 만들고 파싱 경계에서 검증하면 잘못된 상태 조합을 타입으로 막을 수 있습니다.

## 다음 강의 예고

다음 강의 [Option과 Result](/courses/rust/03-types/03-option-result)에서는 이번에 배운 enum 중 가장 자주 쓰는 둘을 정면으로 다룹니다. `Option` 으로 null 없는 설계를 하고, `Result` 의 `map`·`and_then`·`ok_or` 콤비네이터로 `unwrap` 없는 코드를 작성하는 법을 배웁니다.

## 더 읽을거리

- [The Rust Programming Language — 6.1 Defining an Enum](https://doc.rust-lang.org/book/ch06-01-defining-an-enum.html)
- [The Rust Programming Language — 6.2 The match Control Flow Construct](https://doc.rust-lang.org/book/ch06-02-match.html)
- [The Rust Programming Language — 6.3 Concise Control Flow with if let](https://doc.rust-lang.org/book/ch06-03-if-let.html)
- [Rust Reference — Patterns](https://doc.rust-lang.org/reference/patterns.html)
- [rustc --explain E0004](https://doc.rust-lang.org/error_codes/E0004.html)
