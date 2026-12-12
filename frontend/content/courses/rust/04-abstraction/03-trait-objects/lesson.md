---
title: "트레이트 객체"
summary: "서로 다른 구체 타입을 한 컬렉션에 담는 dyn Trait 를 배웁니다. &dyn·Box<dyn> 의 메모리 구조와 vtable, 객체 안전성 규칙, 정적 디스패치와 동적 디스패치의 비용을 비교해 상황에 맞는 추상화를 고릅니다."
duration: 60
level: 중급
tags: [rust, trait-objects, dyn, vtable, dynamic-dispatch, object-safety]
requiresKey: false
objectives:
  - "&dyn Trait 와 Box<dyn Trait> 로 이종 타입을 하나의 컬렉션에서 다룰 수 있다"
  - "트레이트 객체가 데이터 포인터와 vtable 포인터로 구성된 fat pointer 임을 설명할 수 있다"
  - "객체 안전성 규칙을 적용해 dyn 으로 쓸 수 있는 트레이트를 판별할 수 있다"
  - "정적 디스패치와 동적 디스패치의 성능·유연성 trade-off 를 비교해 선택할 수 있다"
  - "플러그인·전략 패턴을 트레이트 객체로 구현하고 테스트에서 대체 구현을 주입할 수 있다"
---

## 왜 필요한가요?

알림을 이메일·문자·슬랙으로 보내는 기능이 있다고 합시다. 각각을 `EmailNotifier`, `SmsNotifier`, `SlackNotifier` 타입으로 만들고 공통 트레이트 `Notifier` 를 구현했습니다.

```rust
let notifiers = vec![
    EmailNotifier::new(/* ... */),
    SmsNotifier::new(/* ... */),
    SlackNotifier::new(/* ... */),
];
```

이 코드는 컴파일되지 않습니다. `Vec` 의 원소 타입은 하나여야 하는데, 세 값의 타입이 다르기 때문입니다. 제네릭 `Vec<T>` 는 `T` 가 하나로 정해져야 합니다. `Vec<Box<dyn Notifier>>` 로 쓰면 해결됩니다.

```rust
let notifiers: Vec<Box<dyn Notifier>> = vec![
    Box::new(EmailNotifier::new(/* ... */)),
    Box::new(SmsNotifier::new(/* ... */)),
    Box::new(SlackNotifier::new(/* ... */)),
];
```

`dyn Notifier` 는 "Notifier 를 구현한 어떤 타입"을 뜻하는 **트레이트 객체(trait object)** 입니다. 구체 타입을 지우고, 공통 인터페이스로만 다룹니다. 설정 파일에서 알림 채널을 골라 런타임에 객체를 만들거나, 플러그인을 동적으로 등록하거나, 테스트에서 가짜 구현을 주입할 때 씁니다.

대가는 **동적 디스패치(dynamic dispatch)** 입니다. 어떤 구현을 호출할지 런타임에 vtable 을 통해 찾습니다. 제네릭의 정적 디스패치보다 호출이 조금 느리고, 컴파일러가 인라인하기 어렵습니다. 또한 모든 트레이트가 `dyn` 으로 만들 수 있는 것은 아닙니다. **객체 안전성(object safety)** 규칙을 만족해야 합니다.

이번 강의에서는 트레이트 객체의 메모리 구조, 객체 안전성, 정적·동적 디스패치의 선택 기준을 순서대로 봅니다.

## 핵심 개념 1: dyn Trait 와 fat pointer

트레이트 객체는 두 가지 형태로 씁니다.

```rust
trait Notifier {
    fn send(&self, message: &str) -> String;
    fn name(&self) -> &str;
}

// 빌린 트레이트 객체
fn notify_all(notifiers: &[&dyn Notifier], message: &str) {
    for notifier in notifiers {
        println!("{}: {}", notifier.name(), notifier.send(message));
    }
}

// 소유한 트레이트 객체
fn build_notifier(kind: &str) -> Box<dyn Notifier> {
    match kind {
        "email" => Box::new(EmailNotifier),
        _ => Box::new(SmsNotifier),
    }
}
```

`&dyn Notifier` 는 두 워드 크기의 **fat pointer** 입니다.

- 첫 워드: 실제 데이터를 가리키는 포인터
- 둘째 워드: 그 타입의 메서드 구현을 담은 **vtable** 포인터

```mermaid
flowchart LR
    A["&dyn Notifier (16B)"] --> B["데이터 포인터"]
    A --> C["vtable 포인터"]
    B --> D["EmailNotifier 값<br/>(스택 또는 힙)"]
    C --> E["EmailNotifier vtable"]
    E --> F["drop"]
    E --> G["size"]
    E --> H["send 구현 주소"]
    E --> I["name 구현 주소"]
```

일반 참조 `&T` 는 8바이트(64비트 기준)이지만, `&dyn Trait` 은 16바이트입니다. vtable 은 타입마다 하나씩 컴파일러가 만들어 두고, 같은 타입의 트레이트 객체들이 공유합니다. 객체마다 vtable 을 복사하지는 않습니다.

`Box<dyn Trait>` 는 힙에 데이터를 두고, 박스 자체는 fat pointer 입니다. `Box<dyn Trait>` 의 크기도 16바이트입니다. `Vec<Box<dyn Notifier>>` 는 각 원소가 fat pointer 이고, 실제 구현 값은 힙에 따로 있습니다.

```rust
println!("&dyn={}B, Box<dyn>={}B, &T={}B",
    std::mem::size_of::<&dyn Notifier>(),
    std::mem::size_of::<Box<dyn Notifier>>(),
    std::mem::size_of::<&EmailNotifier>());
```

> [!NOTE]
> `dyn Trait` 자체는 크기가 정해지지 않은 타입(unsized)이라 변수에 직접 담을 수 없습니다. 그래서 항상 참조나 `Box`, `Rc`, `Arc` 뒤에 둡니다. `Box<dyn Trait>` 는 소유권을 가지므로 컬렉션에 담기 좋습니다.

## 핵심 개념 2: vtable 과 동적 디스패치

`notifier.send("...")` 를 호출할 때 컴파일러는 직접 함수 주소를 부르지 않습니다.

1. `notifier` 의 vtable 포인터를 읽는다.
2. vtable 에서 `send` 슬롯의 함수 포인터를 읽는다.
3. 데이터 포인터를 첫 인자로 넘겨 함수를 호출한다.

이 간접 호출이 동적 디스패치입니다. 제네릭의 정적 디스패치는 컴파일 시점에 구체 타입이 정해져 직접 호출하고, 보통 인라인됩니다.

```rust
// 정적: T 마다 코드 생성, 직접 호출
fn notify_static<T: Notifier>(notifier: &T, message: &str) -> String {
    notifier.send(message)
}

// 동적: 코드 한 벌, vtable 간접 호출
fn notify_dynamic(notifier: &dyn Notifier, message: &str) -> String {
    notifier.send(message)
}
```

| 기준 | 정적 디스패치 (`T: Trait`) | 동적 디스패치 (`dyn Trait`) |
|---|---|---|
| 호출 비용 | 직접 호출, 인라인 가능 | vtable 간접 호출 |
| 코드 크기 | 타입마다 복제 | 한 벌 |
| 이종 컬렉션 | 불가능 | 가능 |
| 런타임 선택 | 불가능(컴파일 시 결정) | 가능 |
| 객체 안전성 | 무관 | 필요 |
| 디버깅 | 구체 타입이 보임 | 타입이 지워짐 |

실무에서는 대부분의 호출이 정적 디스패치로 충분합니다. 동적 디스패치는 "런타임에 구현을 고른다"는 유연성이 필요할 때 쓰고, 정말 뜨거운 루프라면 비용을 측정합니다. 간접 호출 한 번은 보통 나노초 수준이지만, 분기 예측과 인라인 기회를 잃는 비용이 더 클 수 있습니다. "dyn 이 항상 느리다"가 아니라 **측정하고 결정**하세요.

## 핵심 개념 3: 객체 안전성

모든 트레이트를 `dyn` 으로 만들 수는 없습니다. 객체 안전성(object safety)을 만족해야 합니다. 핵심 규칙은 다음과 같습니다.

- **제네릭 메서드를 가질 수 없습니다.** `fn parse<T>(&self, value: T)` 는 vtable 에 타입별 슬롯을 만들 수 없습니다.
- **`Self` 를 값으로 반환하거나 인자로 받을 수 없습니다.** `fn clone_box(&self) -> Self` 는 크기를 알 수 없습니다.
- **`Self: Sized` 바운드가 붙은 메서드는 vtable 에서 제외됩니다.** 이런 메서드는 트레이트 객체로 호출할 수 없지만, 트레이트 자체는 객체 안전해집니다.
- **연관 상수는 객체 안전성을 해칩니다.** `const` 는 값이 타입에 붙어 있어 vtable 로 꺼낼 수 없습니다.
- **연관 타입은 구체 타입을 지정하면 사용할 수 있습니다.** `dyn Iterator<Item = u32>` 처럼 씁니다.

```rust
trait Formatter {
    fn format(&self, value: &str) -> String;

    // Self: Sized 가 있으므로 vtable 에 들어가지 않고, dyn 에서는 호출 불가
    fn boxed(self) -> Box<dyn Formatter>
    where
        Self: Sized + 'static,
    {
        Box::new(self)
    }
}

fn render(formatter: &dyn Formatter, value: &str) -> String {
    formatter.format(value)
}
```

`boxed` 는 `self` 를 소비하지만 `Self: Sized` 덕분에 객체 안전성이 유지됩니다. `formatter.boxed()` 는 `&dyn Formatter` 에서 호출할 수 없습니다. 필요하면 `Box<dyn Formatter>` 를 반환하는 별도 함수를 씁니다.

```rust
// 객체 안전성을 해치는 예 (컴파일 오류)
trait Bad {
    fn generic<T>(&self, value: T);
    fn clone_self(&self) -> Self;
    const LIMIT: usize;
}
```

`dyn Bad` 를 만들려 하면 E0038 이 납니다. 컴파일러는 어떤 메서드가 문제인지 알려 줍니다. 해결 방법은 제네릭 메서드를 별도 트레이트로 분리하거나, `where Self: Sized` 를 붙이거나, 연관 상수를 메서드로 바꾸는 것입니다.

> [!WARNING]
> 객체 안전성은 트레이트 정의 전체의 성질입니다. 한 메서드라도 위반하면 그 트레이트는 `dyn` 으로 쓸 수 없습니다. 나중에 `dyn` 이 필요할 수 있다면 처음부터 객체 안전하게 설계하세요.

## 핵심 개념 4: 트레이트 객체의 라이프타임

`Box<dyn Trait>` 의 기본 라이프타임은 `'static` 입니다. 즉, 박스 안의 값이 참조를 담고 있다면 그 참조는 `'static` 이어야 합니다.

```rust
// 'static 이 아닌 참조를 담으면 명시해야 합니다.
fn make<'a>(text: &'a str) -> Box<dyn Fn() -> usize + 'a> {
    Box::new(move || text.len())
}
```

`Box<dyn Trait + 'a>` 는 "이 트레이트 객체가 최대 `'a` 까지 살 수 있다"는 뜻입니다. `&'a dyn Trait` 는 참조 자체의 라이프타임이 `'a` 입니다. 컴파일러가 추론할 수 있으면 생략해도 되지만, 구조체 필드에 저장할 때는 명시가 필요할 수 있습니다.

```rust
struct Pipeline {
    steps: Vec<Box<dyn Fn(&str) -> String>>, // 기본 'static
}
```

클로저가 외부 값을 빌리면 `+ 'a` 를 붙여야 합니다. 이때 구조체에도 라이프타임 매개변수가 전파됩니다. 복잡해지면 소유한 값으로 바꾸거나 `move` 클로저를 써서 `'static` 으로 만드는 편이 단순합니다.

## 핵심 개념 5: 언제 dyn 을 쓰고 언제 제네릭을 쓰나

선택 기준을 정리하면 다음과 같습니다.

**dyn 을 쓰는 경우**

- 서로 다른 타입을 한 컬렉션에 담아야 한다.
- 런타임 설정·플러그인으로 구현을 고른다.
- 공개 API 에서 구체 타입을 숨기고 싶다.
- 코드 크기를 줄이고 싶다(많은 타입으로 인스턴스화되는 제네릭).

**제네릭을 쓰는 경우**

- 타입이 컴파일 시점에 정해진다.
- 핫패스에서 인라인과 최적화가 중요하다.
- 제네릭 메서드나 `Self` 반환 등 객체 안전성 밖의 기능이 필요하다.
- 컴파일러가 구체 타입을 알아야 하는 연산(연산자, 상수)을 쓴다.

```rust
// 전략 패턴: 런타임에 교체
struct Checkout {
    discount: Box<dyn Discount>,
}

impl Checkout {
    fn total(&self, cents: u32) -> u32 {
        self.discount.apply(cents)
    }
}
```

`Checkout` 은 할인 규칙의 구체 타입을 모릅니다. 테스트에서는 고정 할인, 운영에서는 비율 할인을 주입할 수 있습니다. `Box<dyn Discount>` 대신 제네릭 `Checkout<D: Discount>` 로 만들면 정적 디스패치가 되지만, `Checkout` 의 타입이 할인 규칙마다 달라져 컬렉션에 담기 어려워집니다.

## 핵심 개념 6: 플러그인 파이프라인 만들기

트레이트 객체의 대표적인 실무 패턴은 플러그인 레지스트리입니다.

```rust
trait Formatter {
    fn name(&self) -> &str;
    fn format(&self, row: &[&str]) -> String;
}

struct Registry {
    formatters: Vec<Box<dyn Formatter>>,
}

impl Registry {
    fn new() -> Self {
        Self { formatters: Vec::new() }
    }

    fn register(&mut self, formatter: Box<dyn Formatter>) {
        self.formatters.push(formatter);
    }

    fn render_all(&self, row: &[&str]) -> Vec<String> {
        self.formatters.iter().map(|f| f.format(row)).collect()
    }

    fn find(&self, name: &str) -> Option<&dyn Formatter> {
        self.formatters
            .iter()
            .find(|f| f.name() == name)
            .map(|f| f.as_ref())
    }
}
```

`Vec<Box<dyn Formatter>>` 덕분에 새로운 포맷터를 추가해도 `Registry` 코드를 고치지 않습니다. `find` 는 `&dyn Formatter` 를 돌려주어 호출자가 구체 타입을 몰라도 메서드를 쓸 수 있습니다.

```rust
let mut registry = Registry::new();
registry.register(Box::new(CsvFormatter));
registry.register(Box::new(JsonFormatter));

for line in registry.render_all(&["A-1", "2"]) {
    println!("{line}");
}
```

테스트에서는 `CountingFormatter` 같은 가짜 구현을 등록해 호출 횟수를 셀 수 있습니다. 트레이트 객체는 "테스트 가능한 경계"를 만드는 데도 유용합니다.

```mermaid
flowchart TD
    R["Registry<br/>여러 Formatter 객체"] --> C["CsvFormatter"]
    R --> J["JsonFormatter"]
    R --> T["TestFormatter"]
    C --> V["vtable Csv"]
    J --> V2["vtable Json"]
    T --> V3["vtable Test"]
    V --> D["format() 동적 호출"]
    V2 --> D
    V3 --> D
```

▶ 오른쪽 IDE의 `examples/01_dyn_basics.rs` 를 실행해 보세요. `Vec<Box<dyn Notifier>>` 에 서로 다른 타입을 담고 순회하는 모습을 볼 수 있습니다.

▶ `examples/02_dispatch.rs` 에서는 정적·동적 디스패치의 크기와 호출 방식을 비교합니다.

▶ `examples/03_object_safety.rs` 에서는 `Self: Sized` 메서드와 연관 타입을 가진 트레이트 객체를 확인합니다.

## 실무에서는

- **공개 API 에서 `Box<dyn Error>` 는 신중히.** 에러 타입을 지우면 호출자가 downcast 해야 합니다. 라이브러리라면 구체 에러를, 애플리케이션 최상위라면 `anyhow` 를 고려하세요.
- **핫패스에는 dyn 을 피합니다.** 초당 수백만 번 호출되는 파서·직렬화 경로에서 vtable 간접 호출은 누적됩니다. 먼저 제네릭으로 작성하고, 유연성이 필요해질 때 측정 후 바꾸세요.
- **객체 안전성을 미리 설계합니다.** 플러그인 트레이트에 제네릭 메서드를 넣으면 나중에 `dyn` 으로 담을 수 없습니다. 확장 지점이라면 처음부터 객체 안전하게.
- **`Box<dyn Trait>` 의 할당을 의식합니다.** 각 등록마다 힙 할당이 한 번 일어납니다. 등록이 수천 개라면 `Vec<&dyn Trait>` 나 정적 배열을 고려하세요.
- **테스트 대역으로 활용합니다.** 네트워크·시계·결제 게이트웨이를 트레이트로 추상화하고, 테스트에서 가짜 구현을 주입하면 결정적 테스트를 만들 수 있습니다.
- **dyn 은 디버깅 정보를 줄입니다.** `type_name_of_val` 로 실제 타입을 확인하거나, 트레이트에 `fn name(&self) -> &str` 같은 식별 메서드를 두면 로그가 읽기 쉬워집니다.

## 정리

- `dyn Trait` 는 서로 다른 구체 타입을 공통 인터페이스로 다루는 트레이트 객체입니다. `&dyn`, `Box<dyn>`, `Rc<dyn>`, `Arc<dyn>` 뒤에 둡니다.
- 트레이트 객체는 데이터 포인터와 vtable 포인터로 이루어진 fat pointer 입니다. `&dyn` 은 16바이트(64비트)입니다.
- 동적 디스패치는 vtable 을 통해 메서드를 찾습니다. 코드는 한 벌이지만 간접 호출 비용이 있고 인라인이 어렵습니다.
- 객체 안전성: 제네릭 메서드, `Self` 반환, 연관 상수 등은 `dyn` 을 막습니다. `where Self: Sized` 로 일부 메서드를 제외할 수 있습니다.
- `Box<dyn Trait>` 의 기본 라이프타임은 `'static` 입니다. 빌린 값을 담으면 `+ 'a` 를 명시합니다.
- 이종 컬렉션·런타임 선택·플러그인에는 dyn, 핫패스·정적 최적화에는 제네릭을 씁니다. 측정으로 결정하세요.

## 다음 강의 예고

다음 강의 [표준 트레이트](/courses/rust/04-abstraction/04-std-traits)에서는 `Debug`/`Display`, `From`/`Into`/`TryFrom`, `AsRef`/`Borrow`, `Default`, `PartialEq`/`Ord`/`Hash`, `Deref`/`Drop` 처럼 표준 라이브러리가 정의한 트레이트를 정리합니다. 직접 구현할 때의 규칙과 함정, 그리고 이 트레이트들이 API 설계에서 왜 중요한지 확인합니다.

## 더 읽을거리

- [The Rust Programming Language — 18.2 Using Trait Objects That Allow for Values of Different Types](https://doc.rust-lang.org/book/ch18-02-trait-objects.html)
- [Rust Reference — Trait objects](https://doc.rust-lang.org/reference/types/trait-object.html)
- [Rustonomicon — Object safety](https://doc.rust-lang.org/nomicon/exotic-sizes.html)
- [rustc --explain E0038 (object safety)](https://doc.rust-lang.org/error_codes/E0038.html)
- [Rust Design Patterns — Strategy](https://rust-unofficial.github.io/patterns/patterns/behavioural/strategy.html)
