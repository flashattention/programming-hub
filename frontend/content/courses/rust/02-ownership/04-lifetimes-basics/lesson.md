---
title: "라이프타임 기초: 참조가 유효한 범위를 타입으로 표현하기"
summary: "참조가 원본보다 오래 살 수 없다는 규칙을 라이프타임으로 표현합니다. `'a` 애너테이션, 함수 시그니처에서의 생략 규칙, 여러 입력 중 어느 것을 반환하는지 표시하는 법, 구조체가 참조를 담을 때의 라이프타임, `'static`의 의미, E0106·E0597·E0515를 읽고 고치는 법을 다룹니다."
duration: 60
level: 중급
tags: [rust, lifetimes, borrow-checker, references, lifetime-elision, static, E0106, E0597]
requiresKey: false
objectives:
  - 라이프타임이 참조의 유효 범위를 타입으로 표현한다는 것을 설명할 수 있다
  - 함수 시그니처에 필요한 라이프타임 애너테이션을 붙이고 생략 규칙을 적용할 수 있다
  - 여러 입력 중 어느 것을 반환하는지 라이프타임으로 표시할 수 있다
  - 구조체가 참조를 담을 때 라이프타임 매개변수를 선언할 수 있다
  - E0106·E0597·E0515 오류를 읽고 소유권·범위·반환 타입을 고칠 수 있다
---

## 왜 필요한가요?

러스트의 빌림 검사기는 참조가 원본보다 오래 살지 못하게 합니다. 그런데 함수가 참조를 반환할 때 컴파일러는 "이 반환값이 어느 입력에서 왔는가"를 항상 알 수 없습니다. 입력이 여러 개라면 결과가 어느 쪽을 빌렸는지 시그니처만으로는 모호합니다. 이때 **라이프타임(lifetime)** 으로 관계를 표시합니다.

라이프타임은 런타임 값이 아니라 **타입 수준의 주석**입니다. `'a`는 "이 참조가 유효한 구간"을 나타내며, 컴파일러가 호출 지점마다 검사합니다. 라이프타임을 붙인다고 참조가 더 오래 살게 되는 것은 아닙니다. 유효 범위를 정확히 표현해 **컴파일러가 거부해야 할 코드를 거부**하게 할 뿐입니다.

이 강의는 라이프타임 문법을 외우는 대신, **어떤 관계를 표현하는지**와 **오류 메시지를 어떻게 읽는지**에 초점을 둡니다.

## 핵심 개념 1: 라이프타임이 필요한 순간

```rust
fn longer(a: &str, b: &str) -> &str {
    if a.len() >= b.len() { a } else { b }
}
```

이 코드는 컴파일되지 않습니다.

```text
error[E0106]: missing lifetime specifier
 --> src/main.rs:1:36
  |
1 | fn longer(a: &str, b: &str) -> &str {
  |              ----     ----     ^ expected named lifetime parameter
```

컴파일러는 반환된 `&str`이 `a`에서 왔는지 `b`에서 왔는지 알 수 없습니다. 둘 중 더 오래 사는 쪽을 반환한다고 가정할 수 없기 때문입니다. 라이프타임으로 "반환값은 두 입력이 모두 유효한 동안만 유효하다"를 표시합니다.

```rust
fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}
```

- `<'a>`는 함수의 라이프타임 매개변수 선언입니다.
- `&'a str`은 "최소한 `'a` 동안 유효한 `str` 참조"입니다.
- 반환 `&'a str`은 두 입력의 **공통 유효 구간**을 넘지 않습니다.
- 호출자는 두 입력이 모두 살아 있는 동안만 결과를 쓸 수 있습니다.

> [!IMPORTANT]
> `'a`는 "더 긴 쪽"을 자동으로 고르는 마법이 아닙니다. 컴파일러는 호출 지점에서 두 입력의 교집합 구간을 `'a`로 추론합니다. 둘 중 하나가 먼저 사라지면 결과도 그 전까지만 유효합니다.

## 핵심 개념 2: 생략 규칙(elision)

모든 참조에 라이프타임을 붙여야 하는 것은 아닙니다. 컴파일러는 정해진 규칙으로 생략된 라이프타임을 추론합니다.

1. 입력 참조마다 서로 다른 라이프타임 매개변수가 부여됩니다.
2. 입력 라이프타임이 하나뿐이면 출력에도 그 라이프타임이 부여됩니다.
3. `&self`·`&mut self`가 있으면 출력은 `self`의 라이프타임을 받습니다.
4. 그 외 출력에 라이프타임이 남아 있으면 오류입니다.

```rust
fn first_word(s: &str) -> &str {       // 입력 하나 → 출력에 자동 부여
    s.split_whitespace().next().unwrap_or("")
}

fn split_kv(pair: &str) -> Option<(&str, &str)> {  // 입력 하나 → 두 출력 모두
    let (k, v) = pair.split_once('=')?;
    Some((k.trim(), v.trim()))
}
```

반면 입력이 둘 이상이고 출력이 참조라면 명시해야 합니다.

```rust
fn pick<'a>(a: &'a str, b: &'a str, use_a: bool) -> &'a str {
    if use_a { a } else { b }
}
```

## 핵심 개념 3: 어느 입력을 빌리는지 표시하기

모든 입력에 같은 라이프타임을 붙이면 제약이 과해질 수 있습니다. 결과가 특정 입력에서만 온다면 그 입력에만 붙입니다.

```rust
fn find_field<'a>(record: &'a str, key: &str) -> Option<&'a str> {
    for pair in record.split(';') {
        if let Some((k, v)) = pair.split_once('=') {
            if k == key {
                return Some(v);
            }
        }
    }
    None
}
```

- 결과는 `record`의 조각이므로 `'a`는 `record`에만 붙입니다.
- `key`는 비교에만 쓰이고 결과에 포함되지 않으므로 별도 라이프타임(생략)입니다.
- `key`가 `record`보다 먼저 사라져도 결과는 유효합니다.

```rust
let record = String::from("id=1042;plan=pro");
let value;
{
    let key = String::from("plan");
    value = find_field(&record, &key);
}   // key는 여기서 사라짐
println!("{value}");   // record는 살아 있으므로 OK
```

모든 입력에 `'a`를 붙였다면 `key`가 사라질 때 결과도 무효가 되어 컴파일 오류가 납니다. **관계를 정확히 표현하는 것**이 라이프타임의 핵심입니다.

## 핵심 개념 4: 구조체의 라이프타임

구조체가 참조를 담으면 라이프타임 매개변수를 선언합니다.

```rust
struct Excerpt<'a> {
    part: &'a str,
}

impl<'a> Excerpt<'a> {
    fn announce(&self) -> &str {
        self.part
    }
}

fn main() {
    let text = String::from("안녕하세요, 한빛입니다");
    let excerpt = Excerpt { part: &text[0..5] };
    println!("{}", excerpt.announce());
}
```

- `Excerpt<'a>`는 "`'a` 동안 유효한 참조를 담는 구조체"입니다.
- 구조체 인스턴스는 참조 대상보다 오래 살 수 없습니다.
- `impl<'a> Excerpt<'a>`로 메서드를 구현합니다.
- `&self` 메서드의 반환 참조는 생략 규칙으로 `self`의 라이프타임을 받습니다.
- 구조체가 여러 참조를 담으면 각각의 관계를 라이프타임으로 표시합니다.

```rust
struct Pair<'a> {
    left: &'a str,
    right: &'a str,
}
```

두 필드가 같은 `'a`를 쓰면 "둘 다 유효한 동안"만 구조체가 유효합니다. 서로 다른 라이프타임이 필요하면 `<'a, 'b>`로 나눕니다.

## 핵심 개념 5: 'static

`'static`은 "프로그램 전체 동안 유효한" 라이프타임입니다.

```rust
let s: &'static str = "문자열 리터럴은 정적 메모리에 있습니다";
```

- 문자열 리터럴은 `&'static str`입니다.
- `Box::leak`으로 런타임에 만든 값을 `'static`으로 만들 수 있지만 메모리를 회수하지 않습니다.
- 대부분의 참조를 `'static`으로 만들려 하면 소유권 설계가 잘못된 신호입니다.
- `T: 'static`은 "T가 정적 참조만 담는다"는 뜻이지, 값이 영원히 산다는 뜻은 아닙니다.

> [!WARNING]
> 컴파일 오류를 없애려고 `'static`을 붙이지 마세요. 호출자가 정적 데이터만 넘길 수 있게 되어 API가 불필요하게 제한됩니다. 먼저 소유 타입(`String`)이나 라이프타임 관계를 검토합니다.

## 핵심 개념 6: 자주 만나는 오류

### E0106: missing lifetime specifier

반환 참조의 출처를 표시하지 않았습니다. 입력 중 어느 것을 빌리는지 `'a`로 표시합니다.

### E0597: borrowed value does not live long enough

참조 대상이 참조보다 먼저 사라집니다. 범위를 늘리거나, 소유 값을 반환하거나, 빌린 범위를 줄입니다.

```rust
fn bad() -> &str {
    let s = String::from("hello");
    &s   // E0106/E0515: s는 함수 끝에서 사라짐
}
```

### E0515: cannot return reference to local variable

지역 변수의 참조를 반환하려 했습니다. `String`을 반환하거나, 호출자가 소유한 데이터를 빌리도록 시그니처를 바꿉니다.

```rust
fn good() -> String {
    let s = String::from("hello");
    s
}
```

### E0505/E0502: 빌림 충돌

참조가 살아 있는 동안 원본을 이동·가변 빌림하려 했습니다. 참조 사용을 먼저 끝내거나, 소유 사본을 만듭니다.

## 핵심 개념 7: 라이프타임을 줄이는 설계

라이프타임이 복잡해지면 소유권 설계를 단순화합니다.

- 참조를 오래 보관하지 말고 필요한 시점에 빌립니다.
- 구조체에 참조를 담기보다 `String`·`Arc` 같은 소유 타입을 검토합니다.
- 함수는 가능하면 입력을 빌리고 출력은 소유 값으로 만듭니다.
- 여러 참조를 한 구조체에 담을 때는 실제 수명 관계를 확인합니다.
- `Cow<'a, str>`로 빌림/소유를 유연하게 표현할 수 있습니다.

```rust
use std::borrow::Cow;

fn normalize(input: &str) -> Cow<'_, str> {
    if input.contains(' ') {
        Cow::Owned(input.replace(' ', "_"))
    } else {
        Cow::Borrowed(input)
    }
}
```

`Cow`는 변환이 필요 없으면 빌리고, 필요하면 소유 값을 만듭니다. 라이프타임을 API에 드러내면서 불필요한 복사를 줄입니다.

## 핵심 개념 8: impl과 라이프타임

```rust
struct Parser<'a> {
    input: &'a str,
    pos: usize,
}

impl<'a> Parser<'a> {
    fn new(input: &'a str) -> Self {
        Self { input, pos: 0 }
    }

    fn rest(&self) -> &'a str {
        &self.input[self.pos..]
    }
}
```

- `impl<'a> Parser<'a>`는 구조체의 라이프타임 매개변수를 그대로 받습니다.
- `rest`는 `&self`가 아니라 `&'a str`을 반환합니다. `self`의 수명이 아니라 **원본 입력의 수명**을 반환하기 때문입니다.
- `fn rest(&self) -> &str`로 쓰면 생략 규칙이 `&self`의 수명을 붙여, `Parser`가 사라진 뒤 결과를 쓸 수 없습니다.
- 반환 참조의 출처를 정확히 표시하는 것이 API 품질을 결정합니다.

```rust
let text = String::from("a,b,c");
let token;
{
    let mut parser = Parser::new(&text);
    parser.pos = 2;
    token = parser.rest();
}   // parser는 사라지지만 text는 살아 있음
println!("{token}");   // &'a str이므로 OK
```

## 핵심 개념 9: 여러 라이프타임

필드마다 수명이 다르면 매개변수를 나눕니다.

```rust
struct Context<'cfg, 'req> {
    config: &'cfg str,
    request: &'req str,
}

impl<'cfg, 'req> Context<'cfg, 'req> {
    fn request_line(&self) -> &'req str {
        self.request
    }
}
```

- 설정은 오래 살고 요청은 짧게 사는 경우, 하나의 `'a`로 묶으면 불필요하게 제약됩니다.
- 반환 참조가 어느 필드에서 오는지에 맞는 라이프타임을 고릅니다.
- 라이프타임 매개변수가 많아지면 구조체가 너무 많은 것을 빌리고 있다는 신호일 수 있습니다.

## 핵심 개념 10: 재빌림과 수명 단축

가변 참조는 더 짧은 수명으로 **재빌림(reborrow)** 될 수 있습니다.

```rust
fn takes(_: &str) {}

let mut s = String::from("hello");
let r = &mut s;
takes(&*r);       // r을 잠시 &str로 재빌림
r.push('!');      // 재빌림이 끝난 뒤 다시 사용 가능
```

- `&mut T`를 함수에 넘기면 암묵적으로 재빌림이 일어납니다.
- 재빌림 덕분에 소유권을 이동하지 않고 여러 번 빌릴 수 있습니다.
- 참조를 오래 보관하면 재빌림 범위가 줄어 충돌이 생깁니다. 사용을 끝낸 뒤 빌립니다.

## 핵심 개념 11: 제네릭과 라이프타임

```rust
fn longest<'a, T>(a: &'a T, b: &'a T) -> &'a T
where
    T: PartialOrd,
{
    if a >= b { a } else { b }
}
```

- 제네릭 타입 매개변수와 라이프타임 매개변수는 함께 선언합니다.
- `T: 'a`는 "T가 `'a`보다 오래 산다"는 뜻입니다.
- 참조를 담는 제네릭 구조체는 `T: 'a` 제약이 필요할 수 있습니다.
- 제약이 복잡해지면 소유 타입으로 바꾸는 것이 낫습니다.

## 핵심 개념 12: 라이프타임이 드러나는 패턴

```mermaid
flowchart TB
    A["입력 참조"] --> B{"결과가 입력을 빌리는가?"}
    B -->|"예"| C["출력에 'a 표시"]
    B -->|"아니오"| D["소유 값 반환"]
    C --> E["구조체에 담으면 <'a> 선언"]
    D --> F["String·Vec·Arc"]
```

- **파서·토크나이저**: 입력을 빌린 조각을 반환 → `'a`.
- **뷰·슬라이스 래퍼**: 원본을 빌림 → `'a`.
- **설정·요청 컨텍스트**: 여러 수명 → `<'cfg, 'req>`.
- **캐시·장기 보관**: 소유 값·`Arc`·ID.
- **에러 타입**: 메시지를 소유(`String`)하면 라이프타임이 사라져 단순해집니다.

## 핵심 개념 13: 컴파일 오류를 읽는 순서

1. 오류 코드(E0106·E0597·E0515·E0505)를 확인합니다.
2. "expected named lifetime parameter"가 있으면 반환 참조의 출처를 표시합니다.
3. "does not live long enough"면 참조 대상의 범위를 늘리거나 결과를 소유 값으로 바꿉니다.
4. "cannot return reference to local variable"이면 지역 변수를 반환하지 않습니다.
5. "cannot borrow as mutable because it is also borrowed as immutable"이면 빌림 사용 순서를 조정합니다.
6. 그래도 복잡하면 소유권 설계를 단순화합니다.

> [!TIP]
> 라이프타임 오류는 "컴파일러가 틀렸다"가 아니라 "내가 참조의 수명을 잘못 가정했다"는 신호인 경우가 대부분입니다. 오류가 가리키는 값의 실제 수명을 그려 보세요.

## 실무에서는

**시그니처에 관계를 정확히.** 결과가 어느 입력에서 오는지 표시합니다. 모든 입력에 같은 라이프타임을 붙이면 제약이 과해집니다.

**오류 메시지를 읽습니다.** E0106·E0597·E0515는 원인과 해결 방향을 알려 줍니다. `'static`으로 도망가지 않습니다.

**소유권을 우선 검토.** 참조를 오래 보관해야 하면 `String`·`Arc`·인덱스·ID로 바꾸는 편이 단순할 수 있습니다.

**구조체 참조는 최소화.** 설정·뷰·파서 결과처럼 짧게 사는 구조체에만 참조를 담습니다.

**테스트로 수명 경계를 확인.** 참조가 원본보다 오래 살 수 없는 경우를 컴파일 테스트(`trybuild`)로 고정할 수 있습니다.

**흔한 실수**를 정리합니다.

- 모든 참조에 `'static`을 붙입니다.
- 결과와 무관한 입력에까지 같은 라이프타임을 붙입니다.
- 지역 변수 참조를 반환합니다.
- 구조체 라이프타임과 `impl` 라이프타임을 혼동합니다.
- 생략 규칙을 무시하고 불필요한 애너테이션을 답니다.
- 라이프타임이 복잡한데 소유권 설계를 그대로 둡니다.

## 정리

- 라이프타임은 참조의 유효 범위를 타입으로 표현하며, 런타임 값을 바꾸지 않습니다.
- 함수가 참조를 반환할 때 입력과 출력의 관계를 `'a`로 표시합니다.
- 생략 규칙은 입력 하나 또는 `&self`일 때 출력 라이프타임을 자동 부여합니다.
- 구조체가 참조를 담으면 `<'a>`를 선언하고, 인스턴스는 참조 대상보다 오래 살 수 없습니다.
- `'static`은 정적 수명이며, 오류 회피용으로 남용하지 않습니다.
- E0106·E0597·E0515를 읽고 범위·소유권·반환 타입을 고칩니다.

## 다음 강의 예고

다음 강의 [라이프타임 심화](/courses/rust/02-ownership/05-lifetimes-advanced)에서는 구조체·트레이트·제네릭에서의 라이프타임, variance, `PhantomData`, 고급 elision과 API 설계를 다룹니다.

## 더 읽을거리

- [The Rust Book — Validating References with Lifetimes](https://doc.rust-lang.org/book/ch10-03-lifetime-syntax.html)
- [Rust Reference — Lifetime elision](https://doc.rust-lang.org/reference/lifetime-elision.html)
- [Rust by Example — Lifetimes](https://doc.rust-lang.org/rust-by-example/scope/lifetime.html)
- [Rustonomicon — Lifetimes](https://doc.rust-lang.org/nomicon/lifetimes.html)
