---
title: "Option과 Result"
summary: "값이 없을 수 있음을 타입으로 표현하는 Option 과 실패할 수 있음을 표현하는 Result 를 배웁니다. map·and_then·filter·ok_or 같은 콤비네이터로 unwrap 없이 흐름을 잇고, 언제 Option 을 쓰고 언제 Result 를 써야 하는지 판단하는 기준을 세웁니다."
duration: 60
level: 초급
tags: [rust, option, result, combinators, error-handling, null-safety]
requiresKey: false
objectives:
  - "Option<T> 로 값의 부재를 표현하고 Some/None 을 패턴으로 처리할 수 있다"
  - "map·and_then·filter·unwrap_or 계열 콤비네이터를 상황에 맞게 조합할 수 있다"
  - "Result<T, E> 로 실패를 전달하고 ? 연산자로 이른 반환을 작성할 수 있다"
  - "Option 을 Result 로(ok_or), Result 를 Option 으로(ok) 바꿔야 하는 지점을 판단할 수 있다"
  - "unwrap/expect 를 써도 되는 경우와 피해야 하는 경우를 구분해 안전한 API 를 설계할 수 있다"
---

## 왜 필요한가요?

1965년에 null 참조를 발명한 토니 호어는 나중에 그것을 "10억 달러짜리 실수"라고 불렀습니다. null 은 "값이 없음"과 "값이 있음"을 같은 타입 안에 섞습니다. 그래서 컴파일러는 이 값이 null 일 수 있는지 알려 주지 않고, 런타임에 `NullPointerException` 이나 세그멘테이션 오류로 터집니다.

설정 파일에서 타임아웃을 읽는 코드를 봅시다.

```rust
let timeout = config.get("timeout"); // 없으면? null? 빈 문자열?
let seconds: u64 = timeout.parse()?;  // timeout 이 없으면 여기서 터짐
```

"설정이 없다"는 정상적인 상황일 수도 있고, "설정이 있는데 숫자가 아니다"는 사용자 오류일 수도 있습니다. 이 둘을 같은 방식으로 처리하면 메시지가 엉키고, 호출자는 무엇을 대비해야 할지 모릅니다.

Rust 에는 null 이 없습니다. 대신 두 개의 enum 이 있습니다.

- `Option<T>`: 값이 있을 수도, 없을 수도 있다. **부재가 정상**인 경우.
- `Result<T, E>`: 성공하거나, 실패 이유와 함께 실패한다. **실패를 호출자가 알아야 하는** 경우.

두 타입 모두 컴파일러가 "처리했는가"를 확인합니다. `Option<T>` 에서 값을 꺼내려면 `Some`/`None` 을 다루거나, 명시적으로 "없으면 이 값"이라고 정해야 합니다. 실수로 빠뜨릴 수 없습니다.

이번 강의의 목표는 두 타입의 사용법을 외우는 것이 아니라, **어떤 상황에 어느 쪽을 선택하고, `unwrap` 없이 어떻게 흐름을 잇는가**를 체득하는 것입니다.

## 핵심 개념 1: Option — 값이 없을 수 있음

`Option<T>` 는 `Some(T)` 또는 `None` 입니다.

```rust
fn find_customer(customers: &[Customer], id: u64) -> Option<&Customer> {
    customers.iter().find(|c| c.id == id)
}

let found = find_customer(&customers, 42);
match found {
    Some(customer) => println!("찾음: {}", customer.name),
    None => println!("고객 42 없음"),
}
```

`find` 는 "없을 수 있음"을 타입으로 돌려줍니다. 호출자는 `None` 을 반드시 처리해야 하므로, "고객이 없는데 이름을 출력"하는 코드는 컴파일되지 않습니다.

Option 은 다음과 같은 곳에서 자연스럽습니다.

| 상황 | 예 | 없는 것이 정상인가 |
|---|---|---|
| 조회 결과 | `HashMap::get`, `iter().find` | 예 |
| 선택적 설정 | `timeout: Option<u64>` | 예 |
| 아직 정해지지 않은 값 | `shipped_at: Option<Instant>` | 예 |
| 파싱 실패 | `"abc".parse::<u32>()` | 아니오 — `Result` 가 맞음 |

`Option<T>` 의 크기는 특별한 경우 작아집니다. `Option<&T>`, `Option<Box<T>>`, `Option<NonZeroU32>` 처럼 내부 타입에 "불가능한 비트 패턴"이 있으면, 컴파일러가 그 패턴을 `None` 으로 써서 크기를 늘리지 않습니다. 이를 **널 포인터 최적화(niche optimization)** 라고 합니다. 반면 `Option<u32>` 는 `None` 을 표현할 비트가 없어서 8바이트가 됩니다(4바이트 값 + 태그).

`?` 연산자는 `Option` 을 반환하는 함수 안에서도 쓸 수 있습니다.

```rust
fn first_admin_email(users: &[User]) -> Option<&str> {
    let admin = users.iter().find(|u| u.is_admin)?; // None 이면 즉시 None 반환
    admin.email.as_deref()                          // email: Option<String>
}
```

`?` 는 `Some` 이면 값을 꺼내 계속 진행하고, `None` 이면 함수 전체를 `None` 으로 끝냅니다. `Result` 의 `?` 와 모양은 같지만, 반환 타입이 `Option` 이어야 합니다.

## 핵심 개념 2: Option 콤비네이터

`match` 로 매번 `Some`/`None` 을 쓰면 코드가 깊어집니다. Option 에는 흐름을 이어 주는 메서드가 있습니다.

```rust
let timeout = config.timeout
    .filter(|ms| *ms > 0)          // 0 이하는 없는 것으로 취급
    .map(|ms| ms / 1000)            // 밀리초 → 초
    .unwrap_or(30);                 // 없으면 기본 30초
```

| 메서드 | 하는 일 | 언제 |
|---|---|---|
| `map(f)` | `Some(x)` → `Some(f(x))` | 값 변환. `f` 는 `Option` 을 돌려주지 않음 |
| `and_then(f)` | `Some(x)` → `f(x)` (평평하게) | `f` 가 `Option` 을 돌려줄 때 |
| `filter(p)` | 조건을 만족하지 않으면 `None` | 유효성 검사 |
| `or(other)` | `None` 이면 다른 Option | 대체 값 |
| `or_else(f)` | `None` 이면 `f()` | 대체 값을 지연 계산 |
| `unwrap_or(v)` | `None` 이면 `v` | 기본값 |
| `unwrap_or_else(f)` | `None` 이면 `f()` | 기본값을 지연 계산 |
| `unwrap_or_default()` | `None` 이면 `Default` | 기본값이 명확할 때 |
| `ok_or(err)` | `Option` → `Result` | 부재를 에러로 바꿀 때 |
| `as_ref()` | `Option<T>` → `Option<&T>` | 소유권을 유지한 채 빌리기 |
| `as_deref()` | `Option<String>` → `Option<&str>` | 역참조 변환 |
| `take()` | 값을 꺼내고 `None` 으로 | 상태를 비우며 이동 |
| `flatten()` | `Option<Option<T>>` → `Option<T>` | 중첩 평탄화 |

가장 자주 헷갈리는 것이 `map` 과 `and_then` 입니다.

```rust
let raw: Option<&str> = Some("42");

let parsed = raw.map(|s| s.parse::<u32>());        // Option<Result<u32, _>>
let parsed = raw.and_then(|s| s.parse::<u32>().ok()); // Option<u32>
```

`map` 은 반환값을 그대로 `Some` 으로 감쌉니다. 그래서 안쪽이 `Result` 나 `Option` 이면 중첩됩니다. `and_then` 은 반환값이 이미 `Option` 이라고 보고 감싸지 않습니다. "다음 단계도 실패할 수 있는가?"를 기준으로 고르세요.

`as_ref` 는 소유한 Option 을 빌린 Option 으로 바꿉니다.

```rust
let name: Option<String> = Some(String::from("kim"));
let borrowed: Option<&String> = name.as_ref();
println!("{}", borrowed.unwrap()); // 빌린 채로 읽기
println!("{}", name.unwrap());     // 그 뒤 소유권 이동
```

`take()` 는 `&mut Option<T>` 에서 값을 꺼내고 자리에 `None` 을 남깁니다. `&mut` 뒤에서 값을 이동해야 할 때 유용합니다.

```rust
let mut pending: Option<Order> = Some(order);
if let Some(order) = pending.take() {
    process(order);
}
assert!(pending.is_none());
```

## 핵심 개념 3: Result — 실패 이유를 전달

`Result<T, E>` 는 `Ok(T)` 또는 `Err(E)` 입니다. Option 과 달리 실패했을 때 **이유**를 담습니다.

```rust
#[derive(Debug, PartialEq)]
enum QtyError {
    NotANumber(String),
    Zero,
    TooLarge(u32),
}

fn parse_qty(raw: &str) -> Result<u32, QtyError> {
    let value: u32 = raw
        .trim()
        .parse()
        .map_err(|_| QtyError::NotANumber(raw.to_string()))?;

    if value == 0 {
        return Err(QtyError::Zero);
    }
    if value > 100 {
        return Err(QtyError::TooLarge(value));
    }
    Ok(value)
}
```

`?` 연산자는 `Ok` 면 값을 꺼내고, `Err` 면 그 에러를 반환하면서 함수를 끝냅니다. `map_err` 는 에러 타입을 바꿉니다. `parse` 의 에러는 `ParseIntError` 인데, 도메인 에러 `QtyError` 로 바꿔 호출자가 내부 라이브러리에 의존하지 않게 합니다.

`Result` 는 **복구 가능한 실패**에 씁니다. 파일이 없음, 네트워크 시간 초과, 입력 형식 오류처럼 호출자가 대안을 선택할 수 있는 경우입니다. 반면 "이 상태는 절대 일어나면 안 된다"는 프로그래머의 실수는 `panic!` 이나 `assert!` 로 처리합니다(다음 강의에서 자세히).

Result 에도 콤비네이터가 있습니다.

| 메서드 | 하는 일 |
|---|---|
| `map(f)` | `Ok(x)` → `Ok(f(x))`, `Err` 는 그대로 |
| `map_err(f)` | `Err(e)` → `Err(f(e))` |
| `and_then(f)` | `Ok(x)` → `f(x)` (f 도 Result 반환) |
| `or_else(f)` | `Err(e)` → `f(e)` |
| `unwrap_or(v)` | `Err` 이면 `v` |
| `unwrap_or_else(f)` | `Err(e)` 이면 `f(e)` |
| `ok()` | `Result<T, E>` → `Option<T>` (에러 버림) |
| `err()` | `Err` 만 `Option<E>` 로 |
| `is_ok()` / `is_err()` | 성공/실패 여부 |
| `collect()` | `Iterator<Item=Result<T,E>>` → `Result<Vec<T>, E>` |

`collect` 는 여러 결과를 한 번에 모을 때 강력합니다.

```rust
let rows = ["3", "5", "x"];
let total: Result<Vec<u32>, _> = rows.iter().map(|s| s.parse::<u32>()).collect();
// Err(ParseIntError) — 하나라도 실패하면 전체가 Err
```

성공한 것만 모으고 싶다면 `filter_map(|r| r.ok())` 를 씁니다. 다만 실패를 조용히 버리는 것이므로, 로그를 남기거나 별도로 집계해야 합니다.

`transpose()` 는 `Option<Result<T,E>>` 와 `Result<Option<T>, E>` 를 서로 바꿉니다. "값이 없으면 `Ok(None)`, 있는데 실패하면 `Err`" 같은 의미를 표현할 때 유용합니다.

## 핵심 개념 4: unwrap 을 피하는 법

`unwrap()` 은 `Some`/`Ok` 면 값을 꺼내고, 아니면 패닉합니다. `expect("메시지")` 는 패닉 메시지를 지정합니다. 둘 다 **프로그램을 죽이는** 연산입니다.

```rust
let port = config.port.unwrap(); // None 이면 프로세스 종료
```

프로덕션 코드에서 외부 입력에 `unwrap` 을 쓰면, 사용자가 잘못된 값을 넣는 순간 서비스가 죽습니다. 다음 순서로 대체하세요.

1. **기본값이 자연스러우면** `unwrap_or`, `unwrap_or_else`, `unwrap_or_default`.
2. **부재가 에러라면** `ok_or` / `ok_or_else` 로 `Result` 로 바꾸고 `?`.
3. **여러 단계를 잇는다면** `and_then`, `?`.
4. **한 경우만 처리한다면** `if let`, `let else`.
5. **정말로 불가능한 상태라면** `expect("왜 불가능한지")` 로 의도를 남깁니다.

```rust
fn load_port(config: &Config) -> Result<u16, String> {
    let raw = config.port.ok_or("port 설정이 없습니다")?;
    let port: u16 = raw.parse().map_err(|_| format!("port 가 숫자가 아닙니다: {raw}"))?;
    if port == 0 {
        return Err(String::from("port 는 1 이상이어야 합니다"));
    }
    Ok(port)
}
```

`ok_or` 는 `Option<T>` 를 `Result<T, E>` 로 바꿉니다. `ok_or_else(|| ...)` 는 에러 값을 필요할 때만 만듭니다. 문자열 리터럴 에러는 간단한 예제에는 좋지만, 라이브러리 API 에서는 구조화된 에러 타입을 쓰는 편이 좋습니다(다음 강의).

`unwrap` 을 써도 되는 경우는 **불변식이 코드 구조상 보장될 때**입니다. 예를 들어 바로 위에서 `if map.contains_key(k)` 로 확인했고 그 사이에 map 을 바꾸지 않았다면 `map.get(k).unwrap()` 은 안전합니다. 하지만 이런 코드는 나중에 수정되면서 불변식이 깨지기 쉽습니다. `expect` 로 이유를 적어 두면 최소한 패닉 메시지가 단서를 줍니다.

> [!CAUTION]
> `Result::ok()` 는 에러를 버립니다. 로그 없이 `ok()` 만 쓰면 실패 원인을 영원히 잃습니다. "실패해도 괜찮다"는 판단이 섰을 때만 쓰고, 가능하면 `inspect_err` 로 로그를 남기세요.

## 핵심 개념 5: Option 과 Result 사이의 변환

두 타입은 자주 오갑니다. 변환의 의미를 정확히 알아야 에러를 잃지 않습니다.

| 변환 | 코드 | 의미 |
|---|---|---|
| Option → Result | `opt.ok_or(err)` | 부재를 에러로 승격 |
| Result → Option | `res.ok()` | 에러를 버리고 성공 값만 |
| Result → Option(에러) | `res.err()` | 성공 값을 버리고 에러만 |
| Option<Option> → Option | `opt.flatten()` | 중첩 평탄화 |
| Option<Result> → Result<Option> | `opt.transpose()` | 위치 교환 |
| Result<Option> → Option<Result> | `res.transpose()` | 위치 교환 |

```rust
fn find_price(prices: &HashMap<String, u32>, sku: &str) -> Result<u32, String> {
    prices.get(sku).copied().ok_or_else(|| format!("가격이 없습니다: {sku}"))
}
```

`prices.get(sku)` 는 `Option<&u32>` 입니다. `.copied()` 는 `Option<u32>` 로, `.ok_or_else` 는 `Result<u32, String>` 으로 바꿉니다. `copied()` 대신 `.cloned()` 을 쓰면 `Option<String>` 같은 소유 타입에도 쓸 수 있습니다.

반대로 "실패해도 그냥 없다고 치자"는 곳에서는 `.ok()` 를 씁니다. 하지만 이때 에러를 로그로 남기지 않으면 디버깅이 어려워집니다.

```rust
let value = raw.parse::<u32>()
    .inspect_err(|e| eprintln!("설정 파싱 실패: {e}"))
    .ok();
```

`inspect_err` 는 `Result` 를 그대로 두고 에러만 엿봅니다. `Result` 를 `Option` 으로 바꾸기 전에 원인을 기록하는 습관이 좋습니다.

```mermaid
flowchart TD
    A["값이 없을 수 있는가?"] -->|"아니오"| B["T"]
    A -->|"예"| C{"없는 것이 정상인가?"}
    C -->|"예"| D["Option<T>"]
    C -->|"아니오, 이유를 전달해야 함"| E["Result<T, E>"]
    D -->|"부재가 에러인 지점"| F["ok_or / ok_or_else"]
    F --> E
    E -->|"에러를 버려도 되는 지점"| G["ok()"]
    G --> D
```

## 핵심 개념 6: API 설계 — 어느 쪽을 반환할까

함수의 반환 타입은 호출자와의 계약입니다. 같은 상황에서도 선택이 달라집니다.

- `HashMap::get` → `Option<&V>`: 키가 없는 것은 정상적인 조회 결과입니다.
- `str::parse` → `Result<T, ParseIntError>`: 입력이 숫자가 아닌 것은 실패이며, 이유를 알려 줘야 합니다.
- `Vec::first` → `Option<&T>`: 빈 벡터는 오류가 아닙니다.
- `File::open` → `Result<File, io::Error>`: 파일이 없는 것은 호출자가 대처해야 하는 실패입니다.

**부재가 정상이면 Option, 실패가 예외적이거나 이유가 필요하면 Result** 입니다. "호출자가 이 상황에서 무엇을 해야 하는가?"를 자문하면 답이 나옵니다. 아무것도 할 수 없고 그냥 없다고 치면 Option, 로그를 남기거나 사용자에게 알려야 하면 Result 입니다.

에러 타입도 설계 대상입니다. `Result<T, String>` 은 시작하기에는 편하지만, 호출자가 문자열을 비교해 분기하기 시작하면 취약해집니다. `Result<T, ()>` 는 이유를 완전히 버리므로 거의 쓰지 않습니다. 도메인 에러 enum 을 만들고 `Display` 를 구현하면, 호출자는 변형으로 분기하고 사용자에게는 메시지를 보여 줄 수 있습니다.

```rust
#[derive(Debug, PartialEq)]
enum LookupError {
    NotFound(String),
    InvalidSku(String),
}
```

또 하나의 함정은 `Option<Result<T, E>>` 입니다. "값이 없을 수도 있고, 값이 있는데 실패할 수도 있다"는 두 단계 의미입니다. `Result<Option<T>, E>` 와 다릅니다. 전자는 "없음"과 "실패"를 구분하지만, 후자는 "성공했지만 값이 없음"과 "실패"를 구분합니다. API 문서에 이 차이를 명시하세요.

▶ 오른쪽 IDE의 `examples/01_option_basics.rs` 를 실행해 보세요. Option 의 map·and_then·filter·take 와 `?` 를 한 번에 볼 수 있습니다.

▶ `examples/02_result_basics.rs` 에서는 Result 의 `?`, `map_err`, `collect`, `transpose` 를 연습합니다.

▶ `examples/03_avoid_unwrap.rs` 에서는 unwrap 대신 `ok_or`·`let else`·`unwrap_or_else` 로 실패를 다루는 코드를 봅니다.

## 실무에서는

- **경계에서 검증하고 안쪽은 타입을 믿습니다.** 문자열 입력은 파서에서 `Result` 로 바꾸고, 도메인 함수는 검증된 타입만 받습니다. 그러면 안쪽에서 `unwrap` 이나 재검증이 줄어듭니다.
- **`unwrap` 은 테스트와 프로토타입에만.** 프로덕션 코드에서는 `expect` 조차 불변식이 깨졌을 때만 씁니다. clippy 의 `unwrap_used` 린트를 켜는 팀도 많습니다.
- **에러 메시지에 맥락을 넣습니다.** "파싱 실패"보다 "port 설정이 숫자가 아닙니다: abc"가 낫습니다. `anyhow::Context` 를 쓰면 호출 스택을 따라 맥락을 붙일 수 있습니다(다음 강의).
- **Option 필드는 "없음"의 의미를 문서화합니다.** `deleted_at: Option<Timestamp>` 는 "삭제되지 않음"이고, `Option<String>` 은 "빈 문자열과 없음이 다르다"는 뜻일 수 있습니다. DB 의 NULL 과 1:1로 대응시키기 전에 의미를 정하세요.
- **`collect::<Result<_, _>>()` 로 일괄 검증합니다.** 파일의 모든 줄을 파싱할 때 첫 실패에서 멈추고 싶으면 `collect`, 실패를 모아 보고하려면 `partition` 이나 직접 루프를 씁니다.
- **`is_some()`/`is_none()` 뒤의 `unwrap()` 은 냄새입니다.** `if opt.is_some() { opt.unwrap() }` 대신 `if let Some(x) = opt` 를 쓰세요. 검사와 추출 사이에 값이 바뀌는 경쟁도 막습니다.

## 정리

- `Option<T>` 는 값의 부재를, `Result<T, E>` 는 실패와 그 이유를 타입으로 표현합니다. 둘 다 enum 이며 빠짐없는 처리를 강제합니다.
- `map` 은 값을 변환하고, `and_then` 은 다음 단계도 실패할 수 있을 때 중첩 없이 잇습니다. `filter`, `or_else`, `unwrap_or_else` 로 기본값과 조건을 다룹니다.
- `?` 는 `Option` 과 `Result` 모두에서 이른 반환을 합니다. 함수의 반환 타입과 같은 종류여야 합니다.
- `ok_or`/`ok_or_else` 로 Option 을 Result 로 승격하고, `ok()` 로 Result 를 Option 으로 낮출 수 있습니다. 에러를 버릴 때는 로그를 남기세요.
- `unwrap`/`expect` 는 패닉입니다. 기본값·`?`·`if let`·`let else` 로 대체하고, 불가능한 상태에만 `expect` 를 씁니다.
- 부재가 정상이면 Option, 호출자가 대처해야 하는 실패면 Result 를 반환합니다. 에러 타입은 문자열보다 도메인 enum 이 낫습니다.

## 다음 강의 예고

다음 강의 [에러 처리](/courses/rust/03-types/04-error-handling)에서는 `Result` 를 실제 애플리케이션 구조에 맞게 확장합니다. `?` 와 `From` 변환으로 여러 에러 타입을 하나로 합치고, `thiserror` 로 라이브러리 에러를, `anyhow` 로 애플리케이션 맥락을 다루며, 어디서 `panic!` 을 허용할지 정하는 정책을 세웁니다.

## 더 읽을거리

- [The Rust Programming Language — 6.1 Defining an Enum (Option)](https://doc.rust-lang.org/book/ch06-01-defining-an-enum.html)
- [The Rust Programming Language — 9.1 Unrecoverable Errors with panic!](https://doc.rust-lang.org/book/ch09-01-unrecoverable-errors-with-panic.html)
- [The Rust Programming Language — 9.2 Recoverable Errors with Result](https://doc.rust-lang.org/book/ch09-02-recoverable-errors-with-result.html)
- [std::option::Option 문서](https://doc.rust-lang.org/std/option/enum.Option.html)
- [std::result::Result 문서](https://doc.rust-lang.org/std/result/enum.Result.html)
