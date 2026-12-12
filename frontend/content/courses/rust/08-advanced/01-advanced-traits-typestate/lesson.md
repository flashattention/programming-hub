---
title: "고급 트레이트와 타입 상태"
summary: "뉴타입과 타입 상태(typestate)로 잘못된 호출을 컴파일 단계에서 막고, 봉인 트레이트로 확장 지점을 통제합니다. 연관 상수, PhantomData, GAT(제네릭 연관 타입)까지 실무 API 설계에 쓰이는 고급 트레이트 기법을 다룹니다."
duration: 65
level: 고급
tags: [rust, typestate, newtype, sealed-traits, gat, phantomdata, api-design]
requiresKey: false
objectives:
  - "뉴타입으로 단위·식별자에 의미를 부여하고 잘못된 타입 대입을 컴파일 단계에서 막을 수 있다"
  - "PhantomData 와 상태 타입으로 typestate 를 구현해 허용된 상태 전이만 노출할 수 있다"
  - "연관 상수와 봉인 트레이트를 사용해 라이브러리의 확장 지점과 하위 호환 범위를 통제할 수 있다"
  - "GAT 로 self 를 빌려 반환하는 lending iterator 를 정의하고 사용할 수 있다"
  - "typestate·뉴타입이 코드 크기와 오류 메시지에 주는 비용을 고려해 적용 여부를 판단할 수 있다"
---

## 왜 필요한가요?

결제가 끝나지 않은 주문을 배송 처리하는 버그를 상상해 봅시다. `Order` 구조체에 `status: String` 필드를 두고 `if order.status == "paid"` 로 검사하는 방식은 흔합니다. 하지만 검사를 한 곳에서 빠뜨리면 그대로 실행되고, 문자열 오타 하나로 조건이 조용히 거짓이 됩니다. 테스트가 모든 경로를 덮지 못하면 운영에서 발견됩니다.

또 하나의 전형적인 사고가 단위 혼동입니다. 1999년 NASA 의 Mars Climate Orbiter 는 파운드-초 단위와 뉴턴-초 단위를 섞어 쓴 탓에 궤도 계산이 틀어지며 임무를 잃었습니다. 두 값 모두 `f64` 였기 때문에 컴파일러는 아무 불평도 하지 않았습니다.

Rust 의 타입 시스템은 이런 실수를 **실행 전에** 잡을 도구를 제공합니다. 금액을 `u64` 대신 `Cents(u64)` 로 감싸면 원과 센트를 섞을 수 없습니다. 주문 상태를 `String` 대신 타입 매개변수로 표현하면 "결제 전 주문을 배송"하는 코드는 컴파일되지 않습니다. 이번 강의에서는 이런 설계를 만드는 재료인 뉴타입, typestate, 봉인 트레이트, 연관 상수, GAT, `PhantomData` 를 차례로 봅니다.

## 핵심 개념 1: 뉴타입으로 의미를 타입에 새기기

뉴타입(newtype)은 기존 타입을 튜플 구조체로 한 겹 감싼 것입니다.

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
struct Cents(u64);

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct UserId(u64);

fn charge(amount: Cents) { /* ... */ }

let price = Cents(12_900);
charge(price);
// charge(42_u64);        // 컴파일 오류: 기대한 타입은 Cents
// charge(UserId(42));    // 컴파일 오류: UserId 는 Cents 가 아님
```

`u64` 두 개를 인자 순서를 바꿔 넘기는 실수도 뉴타입이 막습니다. `transfer(from: UserId, to: UserId)` 에 `(account_id, user_id)` 를 넣는 코드는 컴파일되지 않습니다.

뉴타입의 장점은 비용이 없다는 점입니다. 필드가 하나뿐인 튜플 구조체는 내부 값과 같은 크기·정렬을 가지며, 최적화 후에는 대부분 사라집니다. `#[repr(transparent)]` 를 붙이면 FFI 경계에서도 내부 타입과 동일한 ABI 임을 보장합니다.

설계할 때 지킬 규칙이 몇 가지 있습니다.

- **생성자에서 불변식을 검증합니다.** `Email(String)` 을 공개 필드로 두면 아무 문자열이나 들어옵니다. `Email::parse(&str) -> Result<Email, ParseError>` 를 제공하고 필드를 비공개로 두세요.
- **`Deref` 로 내부 타입을 노출하지 않습니다.** `Deref<Target = u64>` 를 구현하면 `Cents` 가 다시 숫자처럼 동작해 뉴타입의 보호가 사라집니다. 필요한 연산만 `Add`, `Sub`, `Display` 로 명시적으로 구현합니다.
- **의미가 다른 값에는 서로 다른 타입을 씁니다.** `Meters` 와 `Feet`, `UserId` 와 `OrderId` 는 같은 `u64` 라도 별개입니다.

```rust
use std::fmt;
use std::ops::Add;

struct Meters(f64);

impl Add for Meters {
    type Output = Meters;
    fn add(self, rhs: Meters) -> Meters {
        Meters(self.0 + rhs.0)
    }
}

impl fmt::Display for Meters {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{:.2}m", self.0)
    }
}
```

직렬화 경계에서는 `#[serde(transparent)]` 를 쓰면 JSON 에는 내부 값만 나갑니다. 외부 시스템과의 계약은 숫자 하나로 유지하면서, 코드 안에서는 타입 안전성을 얻는 조합입니다.

## 핵심 개념 2: 타입 상태(typestate)

타입 상태는 **값의 상태를 타입 매개변수로 표현**하는 기법입니다. 상태마다 다른 `impl` 블록을 두고, 전이 메서드가 `self` 를 소비해 다음 상태의 값을 반환합니다.

```rust
use std::marker::PhantomData;

struct Draft;
struct Paid;

struct Order<S> {
    id: u32,
    amount_cents: u64,
    state: PhantomData<S>,
}

impl Order<Draft> {
    fn new(id: u32, amount_cents: u64) -> Self {
        Order { id, amount_cents, state: PhantomData }
    }

    fn pay(self) -> Order<Paid> {
        Order { id: self.id, amount_cents: self.amount_cents, state: PhantomData }
    }
}

impl Order<Paid> {
    fn ship(self, tracking: &str) { /* ... */ }
}

let draft = Order::new(1, 12_900);
let paid = draft.pay();
paid.ship("CJ-1234");
```

`Order<Draft>` 에는 `ship` 메서드가 없습니다. 호출하면 컴파일러가 `no method named ship found for struct Order<Draft>` 라는 오류를 냅니다. 런타임 `if` 가 아니라 타입 검사가 규칙을 강제합니다.

`PhantomData<S>` 는 상태 타입 `S` 를 구조체가 "사용"한다고 컴파일러에 알리는 표식입니다. 크기가 0인 타입이라 값에는 공간을 차지하지 않습니다. 이 필드가 없으면 `S` 가 쓰이지 않아 `E0392` 오류가 납니다.

```mermaid
stateDiagram-v2
    [*] --> Draft: new
    Draft --> Paid: pay
    Paid --> Shipped: ship
    Shipped --> [*]
    Draft --> Draft: add_item
    note right of Draft
        ship() 메서드가 없음
        잘못된 전이는 컴파일 오류
    end note
```

전이 메서드가 `self` 를 소비하므로 이전 상태의 값은 더 이상 쓸 수 없습니다. 같은 주문을 두 번 결제하거나, 배송 후 금액을 바꾸는 실수도 막힙니다. 상태를 되돌려야 하는 요구가 있다면 `cancel(self) -> Order<Cancelled>` 처럼 명시적인 역전이를 추가합니다.

### typestate 빌더

설정 객체를 만들 때 "필수 값이 모두 채워지기 전에는 `build` 를 호출할 수 없다"를 타입으로 표현할 수 있습니다.

```rust
struct Missing;
struct Present;

struct ClientBuilder<H, T> {
    base_url: H,
    timeout_ms: T,
}

impl ClientBuilder<Missing, Missing> {
    fn new() -> Self {
        ClientBuilder { base_url: Missing, timeout_ms: Missing }
    }
}

impl<T> ClientBuilder<Missing, T> {
    fn base_url(self, url: String) -> ClientBuilder<Present, T> {
        ClientBuilder { base_url: Present, timeout_ms: self.timeout_ms }
    }
}

impl<H> ClientBuilder<H, Missing> {
    fn timeout(self, ms: u64) -> ClientBuilder<H, Present> {
        let _ = ms;
        ClientBuilder { base_url: self.base_url, timeout_ms: Present }
    }
}

impl ClientBuilder<Present, Present> {
    fn build(self) -> String {
        String::from("client")
    }
}
```

`ClientBuilder::new().build()` 은 컴파일되지 않습니다. `base_url` 과 `timeout` 을 모두 호출해야 `build` 가 보입니다. 런타임 `Option` 검사와 `unwrap` 이 사라지고, 빠뜨린 설정이 문서가 아니라 컴파일러 오류로 드러납니다.

대가는 코드량입니다. 상태 조합마다 `impl` 블록이 늘고, 타입 이름이 길어지며, 오류 메시지가 `ClientBuilder<Missing, Present>` 처럼 읽기 어려워집니다. 필수 항목이 두세 개이고 빌더 사용 빈도가 높을 때 효과가 큽니다. 항목이 많다면 typestate 대신 런타임 검증과 좋은 오류 메시지를 선택하는 편이 낫습니다.

### 컬렉션에 담아야 한다면

서로 다른 상태의 주문을 한 `Vec` 에 담아야 한다면 typestate 는 불편합니다. `Vec<Order<Draft>>` 와 `Vec<Order<Paid>>` 는 다른 타입이기 때문입니다. 이때는 `enum OrderState { Draft, Paid, Shipped }` 와 런타임 전이 검증을 쓰고, 상태별 데이터는 `enum` 변형에 담습니다. **타입 상태는 상태 수가 적고 흐름이 한 방향일 때, 런타임 상태는 상태를 한데 모아 조회해야 할 때** 적합합니다.

## 핵심 개념 3: 연관 상수와 봉인 트레이트

트레이트의 연관 상수(associated const)는 타입마다 다른 상수를 제공합니다.

```rust
trait Unit {
    const NAME: &'static str;
    const PER_METER: f64;
    fn to_meters(self) -> f64;
}

struct Feet(f64);

impl Unit for Feet {
    const NAME: &'static str = "ft";
    const PER_METER: f64 = 0.3048;
    fn to_meters(self) -> f64 {
        self.0 * Self::PER_METER
    }
}

fn describe<U: Unit>(value: U) -> String {
    format!("{:.2} {}", value.to_meters(), U::NAME)
}
```

연관 상수는 vtable 에 들어가지 않으므로 객체 안전성(object safety)을 해칩니다. `dyn Unit` 은 만들 수 없습니다. 상수를 런타임에 읽어야 한다면 메서드 `fn name(&self) -> &'static str` 로 바꾸세요.

| 표현 | 결정 시점 | `dyn` 사용 | 용도 |
|---|---|---|---|
| 연관 상수 `const NAME` | 컴파일 | 불가 | 타입 고유 메타데이터 |
| 메서드 `fn name(&self)` | 런타임 | 가능 | 동적 디스패치가 필요할 때 |
| 제네릭 상수 `const N: usize` | 컴파일 | 해당 없음 | 배열 크기 등 값 매개변수 |

**봉인 트레이트(sealed trait)** 는 공개 트레이트의 구현을 특정 모듈 안으로 제한합니다.

```rust
pub mod units {
    pub struct Meters(pub f64);

    mod sealed {
        pub trait Sealed {}
    }

    impl sealed::Sealed for Meters {}

    pub trait Length: sealed::Sealed {
        fn meters(&self) -> f64;
    }

    impl Length for Meters {
        fn meters(&self) -> f64 {
            self.0
        }
    }
}
```

외부 크레이트는 `sealed::Sealed` 에 접근할 수 없으므로 `impl Length for MyType` 을 작성할 수 없습니다. 트레이트는 공개되어 메서드를 호출할 수 있지만, 구현 대상은 라이브러리가 통제합니다. 나중에 `Length` 에 필수 메서드를 추가해도 외부 구현이 깨지지 않아 하위 호환에 유리합니다.

> [!WARNING]
> 공개 트레이트가 비공개 슈퍼트레이트를 요구하면 `private_bounds` 경고가 납니다. 라이브러리에서는 `pub trait Length: sealed::Sealed` 를 의도적으로 쓰고, `#[doc(hidden)]` 이나 문서 설명으로 "구현할 수 없음"을 밝히는 패턴이 널리 쓰입니다.

봉인은 "확장 지점을 닫는다"는 뜻이지 "사용을 막는다"는 뜻이 아닙니다. 호출자는 그대로 `Length` 메서드를 쓸 수 있습니다. 반대로 외부 플러그인 구현을 허용하려면 봉인하지 말고, 대신 기본 메서드와 문서화된 계약으로 진화 비용을 관리해야 합니다.

## 핵심 개념 4: GAT(제네릭 연관 타입)

`Iterator` 의 `Item` 은 타입 하나로 고정됩니다. 그래서 항목이 **self 를 빌려야 하는** 이터레이터는 만들 수 없습니다.

```rust
struct Chunks<'a> {
    data: &'a [u8],
    offset: usize,
}

impl<'a> Iterator for Chunks<'a> {
    type Item = &'a [u8];   // self 의 현재 위치를 빌릴 수 없음
    // ...
}
```

`&'a [u8]` 은 원본 데이터의 수명이고, `next(&mut self)` 가 반환하는 슬라이스는 self 의 수명에 묶여야 합니다. GAT 는 항목 타입에 수명 매개변수를 붙여 이 문제를 해결합니다.

```rust
trait Lender {
    type Item<'a> where Self: 'a;
    fn next(&mut self) -> Option<Self::Item<'_>>;
}

impl<'data> Lender for Chunks<'data> {
    type Item<'a> = &'a [u8] where Self: 'a;

    fn next(&mut self) -> Option<Self::Item<'_>> {
        if self.offset >= self.data.len() {
            return None;
        }
        let start = self.offset;
        let end = usize::min(start + 4, self.data.len());
        self.offset = end;
        Some(&self.data[start..end])
    }
}
```

`where Self: 'a` 는 "이 항목을 빌리는 동안 self 가 살아 있어야 한다"는 제약입니다. 이 제약이 없으면 컴파일러가 반환된 참조보다 self 가 먼저 사라질 수 있다고 봅니다.

GAT 를 제네릭 함수에서 받을 때는 고차 트레이트 바운드(HRTB)가 필요합니다.

```rust
// 항목 타입을 꺼내지 않고 개수만 세는 함수는 GAT 바운드 없이 동작합니다.
fn count_chunks<L: Lender>(lender: &mut L) -> usize {
    let mut count = 0;
    while lender.next().is_some() {
        count += 1;
    }
    count
}
```

항목이 `&[u8]` 처럼 구체 타입임을 알고 있다면 `Chunks<'_>` 를 직접 받아 합계를 낼 수 있습니다. 반대로 "모든 수명 `'a` 에 대해 `Item<'a> = &'a [u8]`"처럼 연관 타입을 정확히 지정하는 제네릭 함수는 `for<'a> L: Lender<Item<'a> = &'a [u8]>` 같은 고차 트레이트 바운드(HRTB)를 요구합니다. 이 형태는 강력하지만 타입 추론이 까다롭고, 컴파일러가 추가 수명 제약을 요구하는 경우가 있어 라이브러리 내부 구현에 두는 편이 안전합니다.

> [!NOTE]
> 표준 `Iterator` 를 GAT 로 바꾸지 않고도 `windows`, `chunks`, `split` 같은 메서드는 슬라이스 수명에 묶인 항목을 반환합니다. GAT 는 직접 트레이트를 설계할 때 필요하고, 대부분의 애플리케이션 코드는 기존 API 로 충분합니다.

GAT 는 강력하지만 복잡합니다. 라이브러리 공개 API 에 넣기 전에, 정말 빌린 항목이 필요한지, 아니면 인덱스나 복사된 작은 값을 반환하면 되는지 먼저 따져 보세요.

## 핵심 개념 5: PhantomData 가 실제로 하는 일

`PhantomData<T>` 는 크기 0 의 표식이지만 컴파일러에게 세 가지 정보를 전달합니다.

1. **소유권**: `PhantomData<T>` 는 `T` 를 소유한 것처럼 drop check 에 참여합니다.
2. **분산(variance)**: `PhantomData<T>` 는 `T` 와 같은 분산을 가집니다. `PhantomData<&'a T>` 는 공변, `PhantomData<fn(T)>` 는 반공변입니다.
3. **자동 트레이트**: `Send`/`Sync` 추론에 `T` 가 영향을 줍니다.

| 표기 | 소유 | 용도 |
|---|---|---|
| `PhantomData<T>` | 소유 | 상태 표식, 제네릭 매개변수 사용 |
| `PhantomData<&'a T>` | 빌림 | 수명 매개변수 사용 |
| `PhantomData<fn() -> T>` | 없음 | 분산만 맞추고 소유하지 않음 |
| `PhantomData<fn(T)>` | 없음 | 반공변, 함수 인자 모델링 |

typestate 에서는 `PhantomData<S>` 로 충분합니다. FFI 핸들이나 unsafe 래퍼를 설계할 때는 `PhantomData` 의 소유·분산 의미가 실제 안전성과 연결되므로 더 신중해야 합니다. 이 주제는 `unsafe` 강의에서 다룬 자기 참조 구조체와도 이어집니다.

▶ 오른쪽 IDE의 `examples/01_typestate_order.rs` 를 실행해 보세요. 상태 전이와 `PhantomData` 의 크기를 확인할 수 있습니다.

▶ `examples/02_sealed_newtype.rs` 에서는 뉴타입, 연관 상수, 봉인 트레이트를 한 모듈에서 사용합니다.

▶ `examples/03_gat_lender.rs` 에서는 GAT 로 원본 메모리를 복사하지 않고 청크를 빌려 오는 이터레이터를 만듭니다.

## 실무에서는

- **공개 API 의 상태 타입은 비공개로 둡니다.** `Order<Draft>` 를 공개하면서 `Draft` 를 숨기면 호출자가 타입 이름을 쓸 수 없어 혼란스럽습니다. `pub struct Order<S: State>` 와 `pub use` 로 상태 타입을 함께 공개하거나, 생성·전이 함수만 노출하세요.
- **typestate 는 경계에만 적용합니다.** 모든 내부 함수에 상태 매개변수를 전파하면 시그니처가 폭발합니다. 외부에 공개하는 워크플로 API 에 적용하고, 내부는 단순한 enum 으로 처리하는 절충이 실용적입니다.
- **컴파일 실패도 테스트합니다.** `trybuild` 같은 도구로 "결제 전 배송은 컴파일되지 않는다"를 테스트 스위트에 넣을 수 있습니다. 이 샌드박스에는 없으므로 본문 개념으로만 다루지만, 실제 프로젝트에서는 유용합니다.
- **오류 메시지를 읽는 비용을 고려합니다.** `Order<Draft>` 에 없는 메서드를 호출하면 "Draft 에 ship 이 없다"는 메시지가 나옵니다. 상태 이름을 `Unpaid`, `Paid` 처럼 의미 있게 지으면 진단이 쉬워집니다.
- **뉴타입의 생성자를 검증합니다.** `struct Email(String)` 을 `pub` 필드로 두면 검증이 사라집니다. `Email::parse` 만 공개하고, `Display`·`AsRef<str>` 로 읽기만 허용하세요.
- **serde 경계를 확인합니다.** 뉴타입을 `#[serde(transparent)]` 로 직렬화하면 외부 스키마는 그대로 유지됩니다. 반대로 외부 입력을 검증 없이 뉴타입으로 역직렬화하면 불변식이 깨지므로 `#[serde(try_from = "String")]` 을 씁니다.
- **GAT 는 공개 API 에서 신중히.** 라이브러리 사용자가 HRTB 바운드를 작성해야 한다면 학습 비용이 큽니다. 내부 구현에 두고, 공개 API 는 구체 타입이나 `impl Iterator` 로 감싸세요.

> [!TIP]
> typestate 를 도입하기 전에 "이 실수가 실제로 발생했는가"를 확인하세요. 발생 빈도가 낮고 테스트로 충분히 잡히는 규칙이라면, 런타임 검증과 명확한 오류 메시지가 유지보수 비용 면에서 더 나을 수 있습니다.

## 정리

- 뉴타입은 같은 기본 타입에 서로 다른 의미를 부여해 단위·식별자 혼동을 컴파일 단계에서 막습니다. 크기 비용은 없고, 생성자 검증과 `Deref` 회피가 핵심입니다.
- typestate 는 상태를 타입 매개변수로 표현하고, 전이 메서드가 `self` 를 소비하게 해 허용된 흐름만 남깁니다. 잘못된 호출은 메서드 부재로 컴파일되지 않습니다.
- `PhantomData<S>` 는 상태 타입을 값 없이 붙잡는 표식이며, 소유·분산·자동 트레이트 추론에 영향을 줍니다.
- 연관 상수는 타입별 메타데이터를 제공하지만 객체 안전성을 해칩니다. `dyn` 이 필요하면 메서드로 바꿉니다.
- 봉인 트레이트는 공개 인터페이스와 구현 대상를 분리해 하위 호환을 지킵니다.
- GAT 는 `type Item<'a> where Self: 'a` 로 self 를 빌리는 항목을 표현합니다. 제네릭 함수에서는 `for<'a>` 바운드가 필요합니다.
- 타입 수준 설계는 공짜가 아닙니다. 코드량, 오류 메시지, 팀의 학습 비용을 측정하고 경계에만 적용하세요.

## 다음 강의 예고

다음 강의 [Pin과 async 내부](/courses/rust/08-advanced/02-pin-async-internals)에서는 `Pin` 과 `Unpin` 이 왜 필요한지, 자기 참조 구조체가 어떤 문제를 만드는지, `Future` 와 `Stream` 을 직접 구현하고 미니 실행기를 만드는 방법을 다룹니다. 이번 강의의 `PhantomData` 와 타입 수준 설계가 async 상태 기계 안에서 어떻게 다시 등장하는지 확인하게 됩니다.

## 더 읽을거리

- [Rust API Guidelines — Type safety](https://rust-lang.github.io/api-guidelines/type-safety.html)
- [Rust Nomicon — PhantomData](https://doc.rust-lang.org/nomicon/phantom-data.html)
- [RFC 1598 — Generic Associated Types](https://rust-lang.github.io/rfcs/1598-generic_associated_types.html)
- [Rust Design Patterns — Newtype](https://rust-unofficial.github.io/patterns/patterns/behavioural/newtype.html)
- [Rust Reference — Sealed traits (visibility and privacy)](https://doc.rust-lang.org/reference/visibility-and-privacy.html)
- [Effective Rust — Item 24: Use the typestate pattern](https://www.lurklurk.org/effective-rust/typestate.html)
