---
title: "함수와 제어 흐름"
summary: "함수를 정의하고 값을 돌려주는 법, 그리고 if·loop·while·for 로 흐름을 제어하는 법을 배웁니다. Rust 가 '표현식 지향 언어'라는 말의 의미를 이해하면 if 와 블록과 loop 가 모두 값을 만든다는 사실이 자연스러워지고, 세미콜론 하나 때문에 생기는 타입 오류도 스스로 읽고 고칠 수 있게 됩니다."
duration: 45
level: 입문
tags: [rust, functions, expressions, if, loop, while, for, range]
requiresKey: false
objectives:
  - 매개변수·반환 타입을 갖춘 함수를 정의하고 마지막 표현식이나 return 으로 값을 돌려줄 수 있다
  - 문장(statement)과 표현식(expression)을 구분하고, 세미콜론이 반환값에 미치는 영향을 설명할 수 있다
  - if·블록·loop 를 값을 만드는 표현식으로 활용할 수 있다
  - 상황에 따라 for·while·loop 중 알맞은 반복문을 고르고 범위(a..b, a..=b)와 break·continue·라벨을 쓸 수 있다
  - E0308 계열 오류(세미콜론 함정, if/else 타입 불일치, bool 이 아닌 조건)를 읽고 고칠 수 있다
---

## 왜 필요한가요?

쇼핑몰의 배송비 규칙은 처음에는 단순합니다. "5만 원 이상 무료." 그러다 회원 등급이 생기고, 제주·도서 산간 추가 요금이 붙고, 매장 수령이 추가되고, 무게 구간이 나뉩니다. 이 규칙들이 코드 여기저기에 `if` 로 흩어져 있으면, 하나를 바꿀 때 다른 곳이 깨집니다. 규칙을 **이름 붙은 함수**로 모으고, 분기와 반복을 읽기 쉽게 쓰는 능력은 어떤 언어에서든 현업 코드의 기본기입니다.

Rust 의 함수와 제어 흐름은 겉보기에 C·Java·JavaScript 와 비슷합니다. 하지만 결정적인 차이가 하나 있습니다. Rust 에서는 `if` 도, 블록도, `loop` 도 **값을 만드는 표현식**입니다. 이 차이를 이해하면 삼항 연산자 없이도 간결한 코드를 쓸 수 있고, 이해하지 못하면 "세미콜론 하나 붙였을 뿐인데 타입 오류"라는 당황스러운 상황을 만나게 됩니다. 이번 강의에서 둘 다 경험해 봅니다.

## 핵심 개념 1: 함수 정의

```rust
fn shipping_fee(order_total: u32, is_member: bool) -> u32 {
    if is_member || order_total >= 50_000 {
        0
    } else {
        3_000
    }
}
```

- `fn 이름(매개변수: 타입, ...) -> 반환 타입 { 본문 }` 이 기본 모양입니다.
- **매개변수의 타입은 반드시 적어야 합니다.** 변수 선언(`let`)은 타입을 추론해 주지만, 함수 시그니처는 추론하지 않습니다. 시그니처는 함수와 호출하는 쪽 사이의 "계약"이라, 본문을 바꿨다고 계약이 몰래 바뀌면 안 되기 때문입니다. 덕분에 함수 시그니처만 읽어도 무엇을 받아 무엇을 주는지 알 수 있습니다.
- 반환값이 없으면 `-> ...` 을 생략합니다. 이때 실제 반환 타입은 빈 튜플 `()`(유닛)입니다.
- 함수 이름과 변수 이름은 `snake_case` 가 관례입니다. `shippingFee` 처럼 쓰면 컴파일러가 경고를 냅니다.
- 함수는 파일 안 어디에 정의해도 됩니다. `main` 보다 아래에 있어도 호출할 수 있습니다.

### 반환값: 마지막 표현식, 또는 return

함수 본문의 **마지막 표현식**이 반환값이 됩니다. 위 `shipping_fee` 에는 `return` 이 없지만, `if` 표현식 전체가 마지막 표현식이라 그 값(0 또는 3000)이 반환됩니다. 중간에 빠져나가야 할 때는 `return` 을 씁니다.

```rust
fn validate_quantity(qty: u32) -> u32 {
    if qty == 0 {
        return 1;   // 조기 반환(early return)
    }
    if qty > 99 {
        return 99;
    }
    qty             // 마지막 표현식: 세미콜론 없음
}
```

관례는 "평소에는 마지막 표현식, 예외적인 조기 탈출에만 `return`" 입니다. 함수 끝에서 `return qty;` 라고 써도 동작은 같지만, clippy 는 `needless_return` 경고로 마지막 표현식을 쓰라고 권합니다.

## 핵심 개념 2: 문장과 표현식, 그리고 세미콜론

Rust 코드의 줄은 두 종류입니다.

- **표현식(expression)**: 값을 만듭니다. `5`, `a + b`, `shipping_fee(1, true)`, `if ... { } else { }`, `{ ... }` 블록.
- **문장(statement)**: 동작을 할 뿐 값을 만들지 않습니다. `let x = 5;` 처럼 변수를 선언하거나, 표현식 뒤에 `;` 를 붙인 것.

핵심은 이것입니다. **표현식 끝에 세미콜론을 붙이면 문장이 되고, 그 값은 버려집니다.** 그래서 함수의 마지막 줄에 습관처럼 세미콜론을 붙이면 반환값이 사라집니다.

```rust
fn discount_price(price: u32, percent: u32) -> u32 {
    price * (100 - percent) / 100;
}
```

```text
error[E0308]: mismatched types
  --> 02_semicolon_trap.rs:11:48
   |
11 | fn discount_price(price: u32, percent: u32) -> u32 {
   |    --------------                              ^^^ expected `u32`, found `()`
   |    |
   |    implicitly returns `()` as its body has no tail or `return` expression
12 |     price * (100 - percent) / 100;
   |                                  - help: remove this semicolon to return this value
```

이 메시지를 차근차근 읽어 봅시다.

1. `E0308 mismatched types` — 타입이 맞지 않습니다. 2강에서 본 그 오류 코드입니다.
2. `^^^ expected u32, found ()` — 반환 타입 `u32` 를 약속했는데, 실제로는 `()` 가 나옵니다.
3. `implicitly returns () as its body has no tail or return expression` — 본문에 마지막 표현식(tail expression)도 `return` 도 없어서 암묵적으로 `()` 를 돌려준다는 설명입니다.
4. `help: remove this semicolon to return this value` — 12번째 줄 끝의 `;` 을 정확히 가리키며 지우라고 합니다.

`found ()` 가 보이면 "어딘가에서 값이 버려졌다", 특히 "세미콜론이 붙었다"를 가장 먼저 의심하세요. 초보자가 가장 자주 만나는 오류 중 하나입니다.

▶ 오른쪽 IDE의 `examples/02_semicolon_trap.rs` 를 실행해 위 오류를 직접 확인하고, 세미콜론을 지워 고쳐 보세요.

```mermaid
flowchart LR
    A["price * 85 / 100"] -->|세미콜론 없음| B["표현식: 값 17000"]
    A -->|"세미콜론 ; 붙임"| C["문장: 값 버려짐 → ()"]
    B --> D["함수 반환값 u32 ✔"]
    C --> E["E0308 expected u32, found ()"]
```

> [!NOTE]
> `let` 은 문장이므로 `let a = (let b = 5);` 같은 코드는 쓸 수 없습니다. C 나 JavaScript 의 `a = b = 5` 같은 연쇄 대입도 Rust 에서는 의도대로 동작하지 않습니다(대입 표현식의 값이 `()` 이기 때문). 이런 제약 덕분에 `if (x = 5)` 처럼 비교를 대입으로 잘못 쓰는 고전적인 버그가 생기지 않습니다.

## 핵심 개념 3: if 는 값을 만듭니다

```rust
let fee = if total >= 50_000 { 0 } else { 3_000 };
```

`if` 가 표현식이라서 삼항 연산자(`cond ? a : b`)가 따로 없습니다. 필요하지 않기 때문입니다. 여러 갈래도 마찬가지입니다.

```rust
let grade = if points >= 100 {
    "GOLD"
} else if points >= 30 {
    "SILVER"
} else {
    "BASIC"
};
```

여기에는 두 가지 규칙이 따릅니다.

**규칙 1: 모든 갈래의 타입이 같아야 합니다.** 변수 `fee` 의 타입은 하나여야 하므로, 한쪽이 숫자이고 다른 쪽이 문자열이면 안 됩니다.

```text
error[E0308]: `if` and `else` have incompatible types
 --> i.rs:3:47
  |
3 |     let fee = if total >= 50_000 { 0 } else { "3000원" };
  |                                    -          ^^^^^^^^ expected integer, found `&str`
  |                                    |
  |                                    expected because of this
```

`expected because of this` 가 가리키는 첫 갈래의 `0` 이 기준이 되었고, `else` 갈래가 그 기준과 다르다는 뜻입니다. 앞 강의에서 본 "두 종류의 밑줄" 형식이 여기서도 나옵니다.

**규칙 2: 값으로 쓰는 `if` 에는 `else` 가 있어야 합니다.** `else` 가 없으면 조건이 거짓일 때 값이 없기 때문입니다. 값으로 쓰지 않는 `if`(그냥 동작만 하는 `if`)는 `else` 가 없어도 됩니다.

그리고 조건은 반드시 `bool` 이어야 합니다. 많은 언어가 `0`·빈 문자열을 거짓으로 취급하지만 Rust 는 그러지 않습니다.

```text
error[E0308]: mismatched types
 --> i.rs:5:8
  |
5 |     if n { println!("x"); }
  |        ^ expected `bool`, found integer
```

`if n != 0` 처럼 의도를 직접 쓰면 됩니다. 조건을 괄호로 감쌀 필요는 없고, 감싸면 오히려 컴파일러가 불필요한 괄호라고 경고합니다. 반대로 본문의 중괄호는 한 줄이어도 생략할 수 없습니다.

### 블록도 값을 만듭니다

중괄호 블록 `{ }` 도 표현식입니다. 블록의 마지막 표현식이 블록의 값이 됩니다.

```rust
let grade = {
    let points = total / 1_000;  // 블록 안에서만 쓰는 임시 변수
    if points >= 100 { "GOLD" } else { "BASIC" }
};
```

계산에 필요한 임시 변수를 블록 안에 가둬서, 바깥 범위를 어지럽히지 않게 할 때 유용합니다. 함수 본문이 마지막 표현식을 돌려주는 것도 사실 같은 규칙입니다. 함수 본문이 곧 블록이니까요.

▶ 오른쪽 IDE의 `examples/01_expressions_blocks.rs` 를 실행해 보세요. if 표현식, 블록 값, 조기 반환, 그리고 반환값이 없는 함수가 실제로 `()` 를 돌려주는 모습까지 확인할 수 있습니다.

## 핵심 개념 4: 반복 — loop, while, for

Rust 의 반복문은 세 가지입니다. 언제 무엇을 쓰는지가 분명합니다.

| 반복문 | 쓰는 상황 | 예 |
|---|---|---|
| `for x in 모음` | 정해진 모음·범위를 차례로 돌 때. **가장 자주 씀** | 배열 원소, `0..n` |
| `while 조건` | 조건이 참인 동안 반복, 횟수를 미리 모를 때 | 지수 백오프, 큐가 빌 때까지 |
| `loop` | 명시적으로 `break` 할 때까지 무한 반복 | 서버 이벤트 루프, 찾을 때까지 탐색 |

### for 와 범위

```rust
let status_codes = [200, 404, 500, 503];
for code in status_codes {
    if code >= 500 {
        println!("서버 오류: {code}");
    }
}

for i in 0..5 { }       // 0, 1, 2, 3, 4      (끝 미포함)
for i in 1..=5 { }      // 1, 2, 3, 4, 5      (끝 포함)
for i in (1..=3).rev() { } // 3, 2, 1
```

`for` 는 모음의 원소를 직접 꺼내 주기 때문에 인덱스를 손으로 관리하지 않아도 됩니다. `while i < arr.len()` 으로 인덱스를 돌리는 방식은 경계 실수(`<=` 로 써서 범위 초과)가 생기기 쉽고, 매번 범위 검사 비용도 듭니다. Rust 에서는 **`for` 를 기본으로 쓰고**, 인덱스가 정말 필요하면 `for (i, code) in arr.iter().enumerate()` 로 함께 받습니다. `.iter()`·`.enumerate()` 같은 이터레이터는 4모듈에서 깊게 다룹니다.

범위 `a..b` 는 끝을 포함하지 않는다는 점을 꼭 기억하세요. `0..arr.len()` 이 정확히 모든 인덱스를 도는 것도 이 때문입니다. 값이 범위 안에 있는지 검사하는 `(500..=599).contains(&code)` 같은 쓰임도 있는데, `&` 의 의미는 4강과 2모듈에서 배우니 지금은 `code >= 500 && code <= 599` 로 써도 충분합니다.

### while

```rust
let mut delay_ms = 100;
while delay_ms < 2_000 {
    println!("{delay_ms}ms 대기 후 재시도");
    delay_ms *= 2;
}
```

조건을 매 회차 시작 전에 검사합니다. 조건에 쓰이는 변수는 반복 안에서 바뀌어야 하므로 대개 `mut` 입니다. 바뀌지 않으면 무한 반복이 됩니다.

### loop 와 break 값

`loop` 는 `break` 를 만날 때까지 돕니다. 특이한 점은 **`break` 에 값을 실어 `loop` 전체의 값으로 돌려줄 수 있다**는 것입니다. 이것도 표현식 지향 설계의 일부입니다.

```rust
let mut seq = 0;
let first_error = loop {
    if seq == codes.len() {
        break None;          // 끝까지 못 찾음
    }
    if codes[seq] >= 500 {
        break Some(seq);     // 찾은 위치를 값으로 돌려줌
    }
    seq += 1;
};
```

`Some`·`None` 은 "값이 있을 수도, 없을 수도 있음"을 나타내는 `Option` 타입입니다. 3모듈에서 자세히 배우니, 지금은 "찾았으면 `Some(위치)`, 못 찾았으면 `None`" 정도로 읽으면 됩니다.

### break·continue 와 라벨

`continue` 는 이번 회차의 나머지를 건너뛰고 다음 회차로 갑니다. 반복문이 중첩되어 있을 때 `break` 는 가장 안쪽 반복만 빠져나오는데, 바깥까지 한 번에 나오고 싶으면 **라벨(label)** 을 붙입니다. 라벨은 작은따옴표로 시작합니다.

```rust
'search: for shelf in shelves {
    for qty in shelf {
        if qty == 9 {
            break 'search;   // 바깥 for 까지 한 번에 탈출
        }
    }
}
```

"찾았다" 플래그 변수를 두고 두 번 `break` 하는 코드보다 의도가 훨씬 잘 드러납니다.

▶ 오른쪽 IDE의 `examples/03_loops_ranges.rs` 를 실행해 보세요. 서버 로그의 상태 코드를 for·while·loop 로 분석하고, 범위·break 값·라벨·continue 를 한 번에 볼 수 있습니다.

### 흔한 실수 모음

| 실수 | 증상 | 고치는 법 |
|---|---|---|
| 함수 마지막 줄에 `;` | `E0308 expected u32, found ()` | 세미콜론 제거 |
| `if` 갈래마다 다른 타입 | `` E0308 `if` and `else` have incompatible types `` | 갈래의 타입을 통일 |
| 정수를 조건으로 사용 | `E0308 expected bool, found integer` | `n != 0` 처럼 비교식으로 |
| `0..n` 이 n 을 포함한다고 착각 | 마지막 하나가 빠짐 | 포함이 필요하면 `0..=n` |
| 반복 안에서 넘치는 계산 | 디버그 빌드 패닉 `attempt to multiply with overflow` | 상한 검사로 일찍 멈추거나 `saturating_mul` |

마지막 줄은 이번 과제의 함정이기도 합니다. 재시도 대기 시간을 매번 두 배로 늘리다 보면, 회차가 커질 때 `u32` 를 넘어 패닉이 납니다. 상한에 닿는 순간 반복을 멈추면 계산이 넘칠 일 자체가 없습니다.

## 실무에서는

- **조기 반환으로 들여쓰기 줄이기**: 예외 조건(`pickup` 이면 0)을 함수 맨 앞에서 `return` 으로 처리하고, 본론은 들여쓰기 없이 씁니다. "가드 절(guard clause)" 이라고 부르는 흔한 패턴입니다.
- **규칙은 함수로, 상수는 이름으로**: `5_000` 같은 숫자가 코드 곳곳에 흩어지면 정책이 바뀔 때 일부만 고치는 사고가 납니다. `const MAX_DELAY_MS: u32 = 5_000;` 처럼 이름을 붙이세요.
- **인덱스 루프보다 for**: 다른 언어 습관대로 `while i < len` 으로 짜면 Rust 에서는 더 장황하고, clippy 도 `needless_range_loop` 로 `for` 를 권합니다. 이터레이터(4모듈)를 익히면 많은 반복문이 `filter`·`count`·`sum` 같은 한 줄로 바뀝니다.
- **무한 루프는 `while true` 대신 `loop`**: 컴파일러가 `loop` 는 "break 없이는 끝나지 않는다"는 사실을 알기 때문에 흐름 분석이 더 정확해집니다. `while true` 를 쓰면 경고가 나옵니다.
- **match 예고**: 값에 따라 여러 갈래로 나뉘는 분기는 `if else` 사슬보다 `match`(3모듈)가 더 강력합니다. 빠뜨린 경우가 있으면 컴파일러가 알려 주기 때문입니다.

## 정리

- 함수는 `fn 이름(매개변수: 타입) -> 반환타입`. 매개변수 타입은 필수이고, 마지막 표현식이 반환값이며, 조기 탈출에만 `return` 을 씁니다.
- 표현식은 값을 만들고, 문장은 만들지 않습니다. **표현식 끝에 세미콜론을 붙이면 값이 버려져 `()` 가 됩니다.** `found ()` 오류는 세미콜론부터 의심합니다.
- `if`·블록·`loop` 는 모두 값을 만드는 표현식입니다. 값으로 쓰는 `if` 는 모든 갈래의 타입이 같아야 하고 `else` 가 필요하며, 조건은 반드시 `bool` 입니다.
- 반복은 `for`(기본, 모음·범위), `while`(조건), `loop`(명시적 break, 값 반환)으로 고릅니다. `a..b` 는 끝 미포함, `a..=b` 는 포함. 중첩 반복은 라벨로 한 번에 빠져나옵니다.

## 다음 강의

다음 강의 [소유권 첫 만남](/courses/rust/01-getting-started/04-ownership-first-look)에서는 드디어 Rust 의 가장 독특한 개념인 소유권을 만납니다. 스택과 힙이 무엇인지, `String` 이 정수와 무엇이 다른지, 그리고 변수를 다른 변수에 넣거나 함수에 넘기는 순간 원래 변수를 쓸 수 없게 되는 "이동(move)" 이 왜 필요한지를 컴파일러 오류와 함께 살펴봅니다.

## 더 읽을거리

- [The Rust Programming Language — 3.3 Functions](https://doc.rust-lang.org/book/ch03-03-how-functions-work.html)
- [The Rust Programming Language — 3.5 Control Flow](https://doc.rust-lang.org/book/ch03-05-control-flow.html)
- [Rust Reference — Statements and expressions](https://doc.rust-lang.org/reference/statements-and-expressions.html)
