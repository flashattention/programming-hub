---
title: "표준 트레이트"
summary: "Debug/Display, From/Into/TryFrom, AsRef/Borrow, Default, PartialEq/Ord/Hash, Deref/Drop 처럼 표준 라이브러리가 정의한 트레이트를 정리합니다. 각 트레이트가 만드는 암묵적 동작과 구현할 때 지켜야 할 계약, API 설계에서의 선택 기준을 익힙니다."
duration: 65
level: 중급
tags: [rust, std-traits, debug, display, from, tryfrom, asref, borrow, ord, hash, deref, drop]
requiresKey: false
objectives:
  - "Debug 와 Display 의 용도를 구분하고 각각 derive 또는 직접 구현할 수 있다"
  - "From/Into 와 TryFrom/TryInto 로 실패 가능한 변환과 불가능한 변환을 구분할 수 있다"
  - "AsRef 와 Borrow 의 차이를 이해하고 함수 인자·해시 키 조회에 적용할 수 있다"
  - "PartialEq/Eq/PartialOrd/Ord/Hash 의 일관성 규칙을 지켜 정렬·해시 컬렉션에 쓸 수 있다"
  - "Deref/DerefMut 와 Drop 의 동작·주의점을 설명하고 뉴타입에 적용할 수 있다"
---

## 왜 필요한가요?

Rust 에서 `println!("{}", value)` 가 컴파일되려면 `value` 가 `Display` 를 구현해야 합니다. `#[derive(Debug)]` 를 붙이면 `{:?}` 를 쓸 수 있습니다. `HashMap` 의 키로 쓰려면 `Hash + Eq` 가, `sort()` 를 쓰려면 `Ord` 가 필요합니다. 표준 트레이트는 언어 문법만큼 자주 등장합니다.

문제는 이 트레이트들이 **암묵적인 동작**을 만든다는 점입니다.

- `From` 을 구현하면 `Into` 가 공짜로 생기고, `?` 의 자동 변환에도 참여합니다.
- `Deref` 를 구현하면 메서드 호출과 역참조가 자동으로 동작합니다.
- `Drop` 을 구현하면 스코프를 벗어날 때 코드가 실행됩니다.
- `PartialEq`/`Eq`/`Hash` 는 서로 일관되어야 하며, 어기면 `HashMap` 이 조용히 망가집니다.

이번 강의는 "이 트레이트를 붙이면 무엇이 가능해지고, 무엇을 약속하는가"를 중심으로 정리합니다. 표준 라이브러리 문서를 읽을 때 각 트레이트의 계약을 빠르게 파악하는 힘을 기르는 것이 목표입니다.

## 핵심 개념 1: Debug 와 Display

두 트레이트 모두 값을 문자열로 만듭니다. 대상이 다릅니다.

- `Debug`: 개발자용. 구조를 그대로 보여 줍니다. `{:?}`, `{:#?}`.
- `Display`: 사용자용. 읽기 좋은 형식을 직접 정합니다. `{}`.

```rust
#[derive(Debug)]
struct Money(u32);

impl std::fmt::Display for Money {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        let won = self.0;
        let text = won.to_string();
        let mut out = String::new();
        for (index, ch) in text.chars().rev().enumerate() {
            if index > 0 && index % 3 == 0 {
                out.push(',');
            }
            out.push(ch);
        }
        let grouped: String = out.chars().rev().collect();
        write!(f, "{grouped}원")
    }
}

let price = Money(1_234_000);
println!("{price}");        // 1,234,000원
println!("{price:?}");      // Money(1234000)
println!("{price:>15}");    // 오른쪽 정렬
```

`Display` 는 `write!` 로 `Formatter` 에 씁니다. 폭·정렬·채우기 같은 서식은 `Formatter` 가 처리하므로, `write!(f, "{grouped}원")` 처럼 안쪽 값을 쓰면 `{:>15}` 같은 지정이 전체 출력에 적용됩니다.

`Debug` 는 거의 항상 derive 합니다. 테스트 실패 메시지, 로그, `assert_eq!` 가 모두 `Debug` 를 요구합니다. 반면 `Display` 는 derive 할 수 없고 직접 구현해야 합니다. 비밀번호·토큰처럼 로그에 남으면 안 되는 필드는 `Debug` 를 직접 구현해 가립니다.

```rust
struct Token(String);

impl std::fmt::Debug for Token {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "Token(***)")
    }
}
```

> [!NOTE]
> `Display` 를 구현하면 `ToString` 이 자동으로 생깁니다. `.to_string()` 은 `Display` 기반입니다. 그래서 `Display` 만 잘 구현해도 문자열 변환이 자연스럽게 따라옵니다.

## 핵심 개념 2: From/Into 와 TryFrom/TryInto

`From` 은 **실패할 수 없는 변환**입니다.

```rust
struct UserId(u64);

impl From<u64> for UserId {
    fn from(value: u64) -> Self {
        UserId(value)
    }
}

let id: UserId = 42u64.into(); // From 이 Into 를 만들어 줍니다.
```

`From<T> for U` 를 구현하면 `Into<U> for T` 가 자동으로 생깁니다. 둘 중 하나만 구현하면 됩니다. 관례는 `From` 을 구현하는 것입니다. `?` 연산자도 `From` 을 사용합니다.

```rust
fn load(raw: &str) -> Result<u32, MyError> {
    let value: u32 = raw.parse()?; // ParseIntError → MyError via From
    Ok(value)
}
```

`TryFrom` 은 **실패할 수 있는 변환**입니다.

```rust
#[derive(Debug, PartialEq)]
struct Temperature(i32);

#[derive(Debug, PartialEq)]
struct BelowAbsoluteZero(i32);

impl TryFrom<i32> for Temperature {
    type Error = BelowAbsoluteZero;

    fn try_from(value: i32) -> Result<Self, Self::Error> {
        if value < -273 {
            Err(BelowAbsoluteZero(value))
        } else {
            Ok(Temperature(value))
        }
    }
}
```

`TryFrom` 을 구현하면 `TryInto` 가 자동으로 생깁니다. `?` 와 함께 쓰면 검증된 타입을 만들 수 있습니다.

```rust
let temp = Temperature::try_from(-300)?; // Err(BelowAbsoluteZero(-300))
```

`FromStr` 은 문자열 파싱의 표준 트레이트입니다.

```rust
#[derive(Debug)]
enum TempError {
    Parse(std::num::ParseIntError),
    TooCold(i32),
}

impl std::str::FromStr for Temperature {
    type Err = TempError;

    fn from_str(raw: &str) -> Result<Self, Self::Err> {
        let value: i32 = raw.trim().parse().map_err(TempError::Parse)?;
        Temperature::try_from(value).map_err(|error| TempError::TooCold(error.0))
    }
}
```

`"21".parse::<Temperature>()` 처럼 쓸 수 있습니다. 에러 타입은 파싱 실패와 범위 실패를 모두 표현할 수 있는 enum 으로 만드는 편이 좋습니다.

| 트레이트 | 실패 가능성 | 자동 파생 | 용도 |
|---|---|---|---|
| `From<T> for U` | 없음 | `Into<U> for T` | 값 변환, `?` 변환 |
| `TryFrom<T> for U` | 있음 | `TryInto<U> for T` | 검증된 타입 생성 |
| `FromStr` | 있음 | 없음 | 문자열 파싱 |
| `AsRef<T>` | 없음 | 없음 | 싼 참조 변환 |
| `Borrow<T>` | 없음 | 없음 | 키 조회, 동등성 보존 |

## 핵심 개념 3: AsRef 와 Borrow

`AsRef<T>` 는 "`&self` 를 `&T` 로 빌릴 수 있다"는 트레이트입니다. 함수 인자를 유연하게 받을 때 씁니다.

```rust
fn print_name(name: impl AsRef<str>) {
    println!("{}", name.as_ref());
}

print_name("kim");                 // &str
print_name(String::from("kim"));   // String
print_name(std::path::Path::new("kim")); // Path → str? (플랫폼에 따라)
```

`AsRef<str>` 을 받으면 `&str`, `String`, `Cow<str>` 등 다양한 타입을 넘길 수 있습니다. 호출자가 `.to_string()` 으로 복사할 필요가 없습니다. 라이브러리 API 에서 `&str` 대신 `impl AsRef<str>` 을 쓰는 이유입니다. 다만 타입 추론이 어려워질 수 있으므로, 단순한 경우에는 `&str` 이 더 명확합니다.

`Borrow<T>` 는 `AsRef` 와 비슷하지만 **동등성·해시가 일치해야** 한다는 추가 계약이 있습니다.

```rust
use std::borrow::Borrow;
use std::collections::HashMap;

let mut scores: HashMap<String, u32> = HashMap::new();
scores.insert(String::from("kim"), 10);

let key: &str = "kim";
let value = scores.get(key); // String: Borrow<str>
```

`HashMap<String, V>::get` 은 `Q: ?Sized` 에 대해 `String: Borrow<Q>` 를 요구합니다. `String` 은 `Borrow<str>` 을 구현하므로 `&str` 로 조회할 수 있습니다. 이때 `str` 의 해시와 `String` 의 해시가 같아야 하므로 `Borrow` 는 "빌림 + 동등성 보존"을 약속합니다.

| 트레이트 | 계약 | 주 용도 |
|---|---|---|
| `AsRef<T>` | `&self` → `&T` 변환 | 함수 인자 유연화 |
| `Borrow<T>` | 변환 + `Eq`/`Hash`/`Ord` 일치 | 해시 키·정렬 키 조회 |
| `Deref<Target=T>` | 역참조 연산자, 메서드 해석 | 스마트 포인터, 뉴타입 |

`Borrow` 를 직접 구현할 때는 `Hash`, `Eq`, `Ord` 가 원본과 빌린 타입에서 일치하는지 반드시 확인하세요. 어기면 `HashMap` 에 넣은 키를 찾지 못하는 조용한 버그가 생깁니다.

## 핵심 개념 4: Default

`Default` 는 "합리적인 기본값"을 만듭니다.

```rust
#[derive(Debug, Default)]
struct Config {
    host: String,
    port: u16,
    verbose: bool,
}

let config = Config::default();
println!("{:?}", config); // Config { host: "", port: 0, verbose: false }
```

구조체 갱신 문법과 함께 쓰면 일부만 바꿀 수 있습니다.

```rust
let custom = Config { port: 8080, ..Config::default() };
```

`Option<T>` 의 기본값은 `None`, `Vec<T>` 는 빈 벡터, `String` 은 빈 문자열, 숫자는 0입니다. `Default` 를 derive 하려면 모든 필드가 `Default` 여야 합니다.

`new()` 생성자를 제공하는 타입은 `Default` 도 제공하는 것이 관례입니다. clippy 의 `new_without_default` 경고가 이를 알려 줍니다.

```rust
impl Config {
    pub fn new() -> Self {
        Self::default()
    }
}
```

단, `new` 가 검증이나 필수 인자를 요구하면 `Default` 가 부적절할 수 있습니다. "인자 없이 만들어도 유효한가?"를 기준으로 판단하세요.

## 핵심 개념 5: PartialEq, Eq, PartialOrd, Ord, Hash

이 다섯 트레이트는 값의 비교와 컬렉션 동작을 결정합니다.

| 트레이트 | 의미 | 요구 |
|---|---|---|
| `PartialEq` | `==`, `!=` | 동등성 |
| `Eq` | 동등성의 완전성(반사성 등) | `PartialEq` |
| `PartialOrd` | `<`, `>`, 부분 순서 | `PartialEq` |
| `Ord` | 전체 순서, 정렬 가능 | `Eq` + `PartialOrd` |
| `Hash` | 해시 값 | `Eq` |

`f64` 는 `PartialEq`/`PartialOrd` 만 구현합니다. NaN 때문에 `x == x` 가 거짓일 수 있어 `Eq` 와 `Ord` 가 성립하지 않습니다. 그래서 `f64` 를 `HashMap` 키나 `BTreeMap` 키로 쓸 수 없습니다.

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
struct Priority(u8);

let mut values = vec![Priority(3), Priority(1), Priority(2)];
values.sort();
assert_eq!(values, vec![Priority(1), Priority(2), Priority(3)]);
```

derive 된 `Ord` 는 **필드 선언 순서**대로 비교합니다. `struct Version { major: u8, minor: u8 }` 는 major → minor 순으로 비교되므로 자연스럽습니다. 반대로 `struct Task { priority: u8, created: u64 }` 에서 `Ord` 를 derive 하면 priority 가 같을 때 created 로 비교합니다. 의도한 정렬 기준과 다르면 `sort_by_key` 를 쓰거나 `Ord` 를 직접 구현하세요.

`Hash` 와 `Eq` 는 일관되어야 합니다. `a == b` 이면 `hash(a) == hash(b)` 여야 합니다. derive 는 이를 자동으로 지키지만, 직접 구현할 때는 주의하세요.

```rust
use std::collections::HashSet;

let mut set = HashSet::new();
set.insert(Priority(1));
set.insert(Priority(1));
assert_eq!(set.len(), 1);
```

`BTreeMap`/`BTreeSet` 은 `Ord` 를, `HashMap`/`HashSet` 은 `Hash + Eq` 를 요구합니다. 정렬 순회가 필요하면 BTree, 평균 조회 속도가 중요하면 Hash 를 고릅니다.

> [!WARNING]
> `PartialEq` 를 직접 구현하면서 `Hash` 는 derive 하면 계약이 깨질 수 있습니다. 예를 들어 대소문자를 무시하는 `PartialEq` 를 만들었다면 `Hash` 도 대소문자를 무시해야 합니다. 가능하면 두 트레이트를 함께 derive 하거나 함께 직접 구현하세요.

## 핵심 개념 6: Deref, DerefMut, Drop

`Deref` 는 역참조 연산자 `*` 와 메서드 해석에 관여합니다.

```rust
struct Meters(f64);

impl std::ops::Deref for Meters {
    type Target = f64;

    fn deref(&self) -> &Self::Target {
        &self.0
    }
}

let distance = Meters(12.5);
println!("{}", *distance);       // 12.5
println!("{}", distance.abs());  // 메서드 해석이 f64 로 이어짐
```

`String` 이 `Deref<Target = str>` 을 구현하기 때문에 `String` 에서 `str` 메서드를 바로 쓸 수 있습니다. `Vec<T>` 는 `Deref<Target = [T]>` 입니다. 뉴타입에 `Deref` 를 붙이면 내부 타입의 메서드가 모두 노출되므로, 캡슐화를 원하면 붙이지 마세요. `Deref` 는 "스마트 포인터처럼 동작한다"는 강한 의미이므로, 단순한 편의를 위해 남용하지 않습니다.

`Drop` 은 값이 스코프를 벗어날 때 실행됩니다.

```rust
struct Guard(&'static str);

impl Drop for Guard {
    fn drop(&mut self) {
        println!("drop: {}", self.0);
    }
}

{
    let _outer = Guard("outer");
    {
        let _inner = Guard("inner");
    } // inner drop
} // outer drop
```

지역 변수는 선언의 역순으로 드롭됩니다. 구조체 필드는 선언 순서대로 드롭됩니다. `Drop` 은 파일 핸들·락·연결을 정리할 때 유용합니다.

주의할 점이 있습니다.

- `Drop` 을 구현한 타입은 필드를 부분적으로 이동할 수 없습니다. `Drop` 이 실행될 때 모든 필드가 유효해야 하기 때문입니다. 필요하면 `Option` 으로 감싸 `take()` 하거나 `ManuallyDrop` 을 씁니다.
- `Drop` 안에서 panic 하면 unwind 중 다시 panic 이 되어 프로세스가 abort 될 수 있습니다. 정리 코드에서는 panic 을 피하세요.
- `Copy` 와 `Drop` 은 함께 구현할 수 없습니다. 복사본이 둘 생기면 드롭이 두 번 일어나기 때문입니다.
- `mem::forget` 은 `Drop` 을 실행하지 않고 값을 잊습니다. 안전하지만 자원이 새는 것과 같으므로 의도적으로만 사용합니다.

```mermaid
flowchart TD
    A["From T for U"] --> B["Into U for T 자동"]
    C["TryFrom T for U"] --> D["TryInto U for T 자동"]
    B --> E["? 연산자의 From 변환"]
    D --> F["실패 가능한 검증"]
    G["PartialEq"] --> H["Eq"]
    H --> I["Ord"]
    G --> J["PartialOrd"]
    J --> I
    H --> K["Hash 와 함께<br/>HashMap 키"]
    I --> L["BTreeMap 키, sort"]
```

▶ 오른쪽 IDE의 `examples/01_debug_display.rs` 를 실행해 보세요. `Debug` 와 `Display`, 정렬·폭 지정을 함께 확인합니다.

▶ `examples/02_conversions.rs` 에서는 `From`/`TryFrom`/`FromStr`/`AsRef`/`Borrow` 를 사용합니다.

▶ `examples/03_ord_deref_drop.rs` 에서는 정렬·해시·`Deref`·`Drop` 순서를 확인합니다.

## 실무에서는

- **공개 타입에는 `Debug` 를 반드시.** 테스트와 로그에서 값를 볼 수 있어야 합니다. 민감 정보는 가리는 `Debug` 를 직접 구현합니다.
- **`Display` 는 사용자 메시지에만.** 로그에는 `Debug` 를 쓰고, 사용자에게 보여 줄 형식은 `Display` 로 통일합니다.
- **`From` 은 손실 없는 변환에만.** 실패할 수 있으면 `TryFrom`, 파싱이면 `FromStr` 을 씁니다. `From<i32> for u8` 처럼 값을 잘라내는 변환은 만들지 않습니다.
- **`AsRef<str>` 은 라이브러리 API 에 유용하지만, 남용하면 추론이 어려워집니다.** 공개 함수에서 편의를 줄 때만 쓰고, 내부 코드는 `&str` 로 단순하게.
- **`Borrow` 는 키 타입에만.** `HashMap<String, V>` 를 `&str` 로 조회하는 것은 안전하지만, 임의의 타입에 `Borrow` 를 구현하면 해시 계약을 깨기 쉽습니다.
- **`Eq`/`Hash` 는 함께.** 커스텀 동등성을 만들면 해시도 같은 기준으로 구현합니다. `f64` 가 들어간 타입은 해시 키로 쓰지 않습니다.
- **`Deref` 는 스마트 포인터에만.** 뉴타입 캡슐화를 유지하려면 `Deref` 대신 필요한 메서드만 노출합니다.
- **`Drop` 은 자원 정리에.** 로그를 남기는 용도로 남용하면 드롭 순서에 의존하는 테스트가 깨지기 쉽습니다. 정리에는 `Result` 를 반환할 수 없으므로 실패는 로그로 남깁니다.

## 정리

- `Debug` 는 개발자용 구조 출력, `Display` 는 사용자용 형식입니다. `Debug` 는 derive, `Display` 는 직접 구현합니다.
- `From` 은 실패 없는 변환이고 `Into` 가 자동 파생됩니다. 실패 가능하면 `TryFrom`/`TryInto`, 문자열은 `FromStr` 을 씁니다.
- `AsRef` 는 싼 참조 변환으로 함수 인자를 유연하게 하고, `Borrow` 는 동등성·해시 보존을 약속해 키 조회에 쓰입니다.
- `Default` 는 합리적인 기본값입니다. `new` 와 함께 제공하는 것이 관례이지만, 필수 인자가 있으면 만들지 않습니다.
- `PartialEq`/`Eq`/`PartialOrd`/`Ord`/`Hash` 는 서로 일관되어야 합니다. `f64` 는 `Eq`/`Ord`/`Hash` 가 없어 키로 쓸 수 없습니다.
- `Deref` 는 스마트 포인터·뉴타입의 역참조와 메서드 해석을 담당하고, `Drop` 은 스코프 종료 시 자원을 정리합니다. 둘 다 남용하지 않습니다.

## 다음 강의 예고

다음 강의 [클로저](/courses/rust/04-abstraction/05-closures)에서는 환경을 캡처하는 익명 함수를 배웁니다. `Fn`/`FnMut`/`FnOnce` 의 차이, `move` 캡처, 클로저를 반환하는 방법, 함수 포인터와의 관계를 확인하고, 표준 트레이트 바운드가 클로저에서 어떻게 쓰이는지 이어서 봅니다.

## 더 읽을거리

- [The Rust Programming Language — 10.2 Traits](https://doc.rust-lang.org/book/ch10-02-traits.html)
- [std::fmt — Formatting traits](https://doc.rust-lang.org/std/fmt/)
- [std::convert — From, Into, TryFrom, TryInto](https://doc.rust-lang.org/std/convert/)
- [std::borrow::Borrow](https://doc.rust-lang.org/std/borrow/trait.Borrow.html)
- [Rust API Guidelines — Conversions](https://rust-lang.github.io/api-guidelines/conversions.html)
