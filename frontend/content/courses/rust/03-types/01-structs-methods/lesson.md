---
title: "구조체와 메서드"
summary: "관련 있는 값들을 이름으로 묶는 struct 에서 출발해, impl 블록의 메서드와 연관 함수, 튜플 구조체·유닛 구조체, derive 가 만들어 주는 구현까지 배웁니다. 받는 값(self·&self·&mut self)에 따라 호출 뒤에 원래 값을 쓸 수 있는지가 어떻게 달라지는지 직접 확인합니다."
duration: 55
level: 초급
tags: [rust, struct, impl, methods, derive, newtype]
requiresKey: false
objectives:
  - "struct 를 정의하고 필드 초기화 축약·구조체 갱신 문법으로 인스턴스를 만들 수 있다"
  - "impl 블록에 &self·&mut self·self 메서드와 연관 함수를 작성하고 차이를 설명할 수 있다"
  - "튜플 구조체와 유닛 구조체가 각각 어떤 문제를 푸는지 예를 들어 설명할 수 있다"
  - "derive 로 Debug·Clone·PartialEq·Default 등을 파생하고, 파생이 필드에 요구하는 조건을 판단할 수 있다"
  - "도메인 불변식을 생성자와 메서드 안에 가두는 구조체 설계를 할 수 있다"
---

## 왜 필요한가요?

주문 목록을 다루는 코드를 생각해 봅시다. 처음에는 배열을 나란히 두는 방식으로 시작합니다.

```rust
let skus = vec!["KB-01", "MS-02"];
let prices = vec![39_000, 15_000];
let quantities = vec![2, 1];
```

세 배열의 같은 인덱스가 같은 주문 항목을 뜻합니다. 항목을 하나 추가하려면 세 배열에 같은 순서로 push 해야 하고, 하나를 지우면 세 배열을 모두 고쳐야 합니다. 중간에 `prices` 에만 값을 넣는 실수가 생기면 컴파일러는 아무 말도 하지 않습니다. 인덱스 0의 가격과 인덱스 1의 수량을 곱해도 타입은 모두 정수라서 막을 방법이 없습니다.

필드가 열 개가 넘는 고객 정보를 함수에 넘기는 코드는 더 위험합니다. `fn send_invoice(id: u64, name: String, email: String, city: String, zip: String, ...)` 처럼 매개변수가 길어지면 호출하는 쪽에서 두 문자열의 순서를 바꿔도 컴파일이 됩니다. 둘 다 `String` 이기 때문입니다.

**구조체(struct)** 는 이 문제를 "이름이 붙은 필드의 묶음"으로 해결합니다. `Customer { name, email, .. }` 라고 쓰면 순서가 아니라 이름으로 값이 들어가고, 구조체 전체를 하나의 타입으로 다룰 수 있습니다. 여기에 **메서드(method)** 를 붙이면 그 데이터에 허용된 연산이 한곳에 모입니다. "장바구니 합계는 이렇게 계산한다"는 지식이 여기저기 흩어진 함수가 아니라 `Cart` 타입 옆에 살게 됩니다.

Rust 의 구조체는 클래스와 다릅니다. 상속이 없고, 필드와 메서드를 한 블록에 선언하지도 않습니다. 대신 데이터는 `struct`, 행동은 `impl` 로 나누고, 공통 행동은 다음 모듈에서 배우는 트레이트로 묶습니다. 이 분리가 처음에는 번거로워 보이지만, 데이터의 소유권과 행동의 경계를 훨씬 선명하게 만듭니다.

## 핵심 개념 1: struct 정의와 인스턴스

구조체는 필드 이름과 타입을 나열해 정의합니다.

```rust
#[derive(Debug, Clone, PartialEq)]
struct Address {
    city: String,
    zip: String,
}

#[derive(Debug, Clone)]
struct Customer {
    id: u64,
    name: String,
    address: Address,
    vip: bool,
}
```

인스턴스는 `타입 { 필드: 값 }` 으로 만듭니다. 변수 이름과 필드 이름이 같으면 `name,` 처럼 줄여 쓸 수 있고(필드 초기화 축약), 나머지 필드를 다른 인스턴스에서 가져오려면 `..other` 를 씁니다.

```rust
let name = String::from("김서연");
let address = Address { city: String::from("서울"), zip: String::from("04524") };

let customer = Customer {
    id: 1001,
    name,
    address: address.clone(),
    vip: false,
};

let vip = Customer { id: 1002, vip: true, ..customer.clone() };
```

`..customer.clone()` 은 "clone 의 나머지 필드를 이동해서 채운다"는 뜻입니다. `String` 은 `Copy` 가 아니므로 `..customer` 를 그대로 쓰면 `name` 과 `address` 가 원본에서 빠져나갑니다. 그 뒤에 `customer` 를 쓰면 E0382(이동된 값 사용)가 납니다. 갱신 문법은 편리하지만 **이동이 일어난다**는 점을 기억해야 합니다.

필드를 바꾸려면 바인딩이 `mut` 여야 합니다.

```rust
let mut editable = customer.clone();
editable.address.city = String::from("부산");
```

구조체의 필드 일부만 이동할 수도 있습니다. `let city = moved.address.city;` 는 `city` 필드만 꺼내고, 같은 구조체의 다른 필드는 그대로 쓸 수 있습니다. 다만 이동한 필드 자리에는 새 값을 대입하기 전까지 접근할 수 없습니다. 이 규칙 덕분에 Rust 는 "값이 두 곳에 동시에 존재한다"는 상태를 컴파일 시간에 막습니다.

> [!NOTE]
> 구조체 정의만으로는 메모리가 할당되지 않습니다. 필드에 `String` 이 있으면 그 `String` 의 힙 버퍼는 인스턴스를 만들 때 할당됩니다. 구조체 자체는 필드들을 붙여 놓은 고정 크기 값이고, 보통 스택이나 다른 구조체 안에 놓입니다.

## 핵심 개념 2: impl 과 메서드 receiver

메서드는 `impl 타입 { ... }` 블록 안의 함수입니다. 첫 매개변수가 `self` 인지에 따라 메서드와 연관 함수가 갈립니다.

```rust
#[derive(Debug, Clone, PartialEq)]
struct CartItem {
    sku: String,
    unit_price: u32,
    quantity: u32,
}

impl CartItem {
    // 연관 함수: self 가 없습니다. CartItem::new(...) 로 부릅니다.
    fn new(sku: &str, unit_price: u32) -> Self {
        Self { sku: sku.to_string(), unit_price, quantity: 1 }
    }

    // &self: 읽기만 합니다. 호출한 값을 빌립니다.
    fn subtotal(&self) -> u32 {
        self.unit_price * self.quantity
    }

    // &mut self: 필드를 고칩니다. 호출한 값을 가변으로 빌립니다.
    fn add(&mut self, n: u32) {
        self.quantity += n;
    }

    // self: 값을 소비합니다. 호출 뒤 원래 변수는 이동합니다.
    fn into_line(self) -> String {
        format!("{} x {} = {}원", self.sku, self.quantity, self.subtotal())
    }
}
```

세 가지 receiver 의 차이는 호출 뒤에 원래 값을 쓸 수 있는지를 결정합니다.

| receiver | 의미 | 호출 뒤 원래 값 | 주 용도 |
|---|---|---|---|
| `&self` | 공유 빌림 | 그대로 사용 가능 | 조회, 계산, 출력 |
| `&mut self` | 가변 빌림 | 그대로 사용 가능(값은 바뀜) | 상태 변경, 추가 |
| `self` | 소유권 이동 | 사용 불가(이동됨) | 다른 타입으로 변환, 소비 |
| 없음 | 연관 함수 | 해당 없음 | 생성자, 유틸리티 |

```rust
let mut item = CartItem::new("KB-01", 39_000);
item.add(2);                       // &mut self
println!("{}", item.subtotal());   // &self
let line = item.into_line();        // self — item 은 여기서 이동
// println!("{item:?}");            // E0382
```

메서드 호출 문법은 receiver 를 자동으로 빌립니다. `item.subtotal()` 은 `CartItem::subtotal(&item)` 과 같고, `item.add(2)` 는 `CartItem::add(&mut item, 2)` 와 같습니다. 따라서 `item` 이 `mut` 바인딩이 아니면 `add` 호출이 E0596 으로 막힙니다.

```mermaid
flowchart LR
    A["cart: CartItem"] -->|"&self"| B["읽기 메서드<br/>여러 번 호출 가능"]
    A -->|"&mut self"| C["수정 메서드<br/>한 번에 하나"]
    A -->|"self"| D["소비 메서드<br/>호출 뒤 사용 불가"]
    B --> E["subtotal, is_empty"]
    C --> F["add, apply_discount"]
    D --> G["into_line, into_receipt"]
```

같은 타입에 `impl` 블록을 여러 번 쓸 수 있습니다. 파일이 커지면 읽기 메서드와 쓰기 메서드를 나눠 배치해도 됩니다. Rust 에는 메서드 오버로딩이 없으므로 같은 이름의 메서드를 인자만 바꿔 여러 개 둘 수 없습니다. 대신 이름을 `with_quantity`, `from_parts` 처럼 구체적으로 짓습니다.

메서드 이름에는 관례가 있습니다. `len`, `is_empty` 는 읽기, `into_*` 는 소유권을 가져가 다른 타입으로 바꾸는 소비, `as_*` 는 싼 참조 변환, `to_*` 는 새 값을 만드는 변환입니다. 이 관례를 따르면 시그니처를 보기 전에 비용을 짐작할 수 있습니다.

## 핵심 개념 3: 연관 함수와 생성자

`Self` 는 "이 impl 블록의 타입"을 뜻합니다. 생성자 관례는 `new` 입니다.

```rust
impl CartItem {
    fn new(sku: &str, unit_price: u32) -> Self {
        Self {
            sku: sku.to_string(),
            unit_price,
            quantity: 1,
        }
    }

    fn with_quantity(mut self, quantity: u32) -> Self {
        self.quantity = quantity;
        self
    }
}

let gift = CartItem::new("GIFT-1", 0).with_quantity(2);
```

`with_quantity` 는 `self` 를 받아 고친 뒤 다시 돌려줍니다. 이런 형태를 **소비형 빌더(consuming builder)** 라고 합니다. 중간 단계의 값을 재사용할 수 없게 만들어, "설정을 마친 객체"와 "설정 중인 객체"를 타입 수준에서 구분하는 데 유리합니다. 빌더가 필요 없을 만큼 필드가 적으면 `new` 하나로 충분합니다.

생성자에서 검증을 할 수도 있습니다. 예를 들어 수량 0을 허용하지 않는다면 `new` 가 `Result<Self, String>` 을 돌려주게 만들 수 있습니다. 이 패턴은 "만들어졌다면 항상 유효하다"는 불변식을 타입에 새깁니다. `Result` 는 다음 강의들에서 자세히 다룹니다.

`Default` 를 derive 하면 `Default::default()` 로 기본값을 만들 수 있습니다. 모든 필드가 `Default` 를 구현해야 하며, `u32` 는 0, `String` 은 빈 문자열, `bool` 은 `false` 가 됩니다. `new` 와 `Default` 를 함께 제공할 때는 clippy 의 `new_without_default` 경고를 참고하세요.

## 핵심 개념 4: 튜플 구조체와 유닛 구조체

필드 이름이 필요 없고 값 하나를 감싸는 경우에는 **튜플 구조체(tuple struct)** 를 씁니다.

```rust
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct OrderId(u64);

#[derive(Debug, Clone, Copy)]
struct Meters(f64);

let id = OrderId(9001);
println!("{}", id.0);

let Meters(distance) = Meters(12.5); // 구조 분해
```

이렇게 만든 타입을 **뉴타입(newtype)** 이라고 합니다. `OrderId(u64)` 와 `CustomerId(u64)` 는 둘 다 내부에 `u64` 를 갖지만 서로 다른 타입이므로, 함수에 잘못 넘기면 컴파일 오류가 납니다.

```rust
fn load_order(id: OrderId) { /* ... */ }

let customer_id = CustomerId(9001);
// load_order(customer_id); // 타입 불일치 — 컴파일 오류
```

`type CustomerId = u64;` 라는 타입 별칭은 이름만 바꿀 뿐 같은 타입으로 취급되므로 이 보호를 제공하지 않습니다. 뉴타입은 런타임 비용도 없습니다. `OrderId` 는 `u64` 와 같은 크기로 컴파일됩니다.

**유닛 구조체(unit struct)** 는 필드가 없습니다.

```rust
struct AuditMark;
```

값의 크기는 0바이트입니다. 데이터를 담기 위해서가 아니라, 타입 자체를 표식으로 쓰거나 트레이트 구현 대상으로 삼을 때 사용합니다. "이 작업은 감사 로그를 남긴다" 같은 표식을 타입으로 표현하거나, 제네릭에서 특정 동작을 선택하는 데 쓰입니다.

| 종류 | 예 | 필드 접근 | 주 용도 |
|---|---|---|---|
| 이름 있는 구조체 | `struct Customer { id: u64 }` | `c.id` | 도메인 모델, 여러 필드 |
| 튜플 구조체 | `struct OrderId(u64)` | `id.0` | 뉴타입, 단일 값 감싸기 |
| 유닛 구조체 | `struct AuditMark;` | 없음 | 타입 표식, 트레이트 구현 |

## 핵심 개념 5: derive 가 만들어 주는 구현

`#[derive(...)]` 는 컴파일러에게 "이 타입에 다음 트레이트의 구현을 자동으로 만들어 달라"고 요청합니다. 직접 작성하면 길고 반복적인 코드를 한 줄로 줄여 줍니다.

| 트레이트 | 만들어 주는 것 | 필드 요구 조건 |
|---|---|---|
| `Debug` | `{:?}` 출력 | 모든 필드가 `Debug` |
| `Clone` | `.clone()` | 모든 필드가 `Clone` |
| `Copy` | 복사 의미론 | 모든 필드가 `Copy` |
| `PartialEq` | `==`, `!=` | 모든 필드가 `PartialEq` |
| `Eq` | 동등성의 완전성 표시 | 모든 필드가 `Eq` |
| `PartialOrd` / `Ord` | `<`, `>`, 정렬 | 모든 필드가 `PartialOrd` / `Ord` |
| `Hash` | 해시 컬렉션 키 | 모든 필드가 `Hash` |
| `Default` | `Default::default()` | 모든 필드가 `Default` |

```rust
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
struct Sku(String);

let a = Sku(String::from("KB-01"));
let b = a.clone();
assert_eq!(a, b);

let mut set = std::collections::HashSet::new();
set.insert(a);
set.insert(b); // 같은 값이므로 하나만 남습니다.
assert_eq!(set.len(), 1);
```

derive 는 "필드별로 비교하고, 필드별로 해시한다"는 기계적인 구현을 만듭니다. 그래서 타입의 의미와 맞는지 확인해야 합니다. 예를 들어 `f64` 필드가 있는 구조체에 `Eq` 나 `Hash` 를 derive 하려 하면 컴파일 오류가 납니다. `f64` 는 NaN 때문에 전체 순서와 동등성이 성립하지 않기 때문입니다. 통화 금액을 `f64` 로 두고 해시 키로 쓰는 설계는 이런 이유로 피합니다. 금액은 정수 최소 단위(원, 센트)로 저장하는 편이 안전합니다.

`Debug` 는 개발 중 출력용이고, 사람이 읽는 형식이 필요하면 `Display` 를 직접 구현합니다. `Display` 는 derive 할 수 없습니다. `Clone` 은 비용이 드는 연산이므로 정말 필요한 곳에만 붙입니다. 작은 타입은 `Copy` 가 편하지만, `String` 이나 `Vec` 을 가진 타입은 `Copy` 가 될 수 없습니다.

## 핵심 개념 6: 구조체 설계 — 불변식을 어디에 둘 것인가

구조체를 잘 설계한다는 것은 필드 목록을 예쁘게 나열하는 일이 아니라, **허용되는 상태의 범위를 좁히는 일**입니다.

```rust
pub struct Discount {
    percent: u8, // 0..=90, 외부에서 직접 바꿀 수 없음
}

impl Discount {
    pub fn new(percent: u8) -> Result<Self, String> {
        if percent > 90 {
            return Err(String::from("할인율은 90% 를 넘을 수 없습니다"));
        }
        Ok(Self { percent })
    }

    pub fn apply(&self, cents: u32) -> u32 {
        cents * (100 - self.percent as u32) / 100
    }
}
```

필드를 비공개로 두고 생성자에서 검증하면, `Discount` 타입의 값은 언제나 0~90% 라는 불변식을 만족합니다. `apply` 는 그 사실을 믿고 계산할 수 있습니다. 반대로 필드를 `pub` 으로 열어 두면 어디서든 `discount.percent = 200` 이 가능해지고, 모든 계산마다 다시 검증해야 합니다.

이 원칙은 "파싱은 한 번, 검증은 타입으로"라는 말로 요약됩니다. 문자열을 받아 검증된 타입으로 바꾸는 순간 이후 코드에서는 검증을 반복하지 않습니다. 이메일 주소, 전화번호, 주문 번호 같은 값에 뉴타입을 붙이는 이유입니다.

도메인 구조체는 보통 `String` 처럼 소유한 값을 필드로 갖습니다. 참조 `&str` 을 필드로 두면 그 구조체가 참조보다 오래 살 수 없고, 라이프타임 표기가 필요합니다. 짧게 쓰는 뷰(view) 구조체라면 참조가 효율적이지만, 저장·전송·캐시되는 도메인 객체라면 소유권을 갖는 편이 단순합니다.

```mermaid
flowchart TD
    C["Customer (스택)"] --> I["id: u64"]
    C --> N["name: String"]
    N --> NH["힙: 이름 바이트"]
    C --> A["address: Address"]
    A --> AC["city: String"]
    AC --> ACH["힙: 도시 바이트"]
    A --> AZ["zip: String"]
    AZ --> AZH["힙: 우편번호 바이트"]
    C --> V["vip: bool"]
```

이 그림처럼 구조체는 필드를 연속으로 담고, `String` 필드는 힙 버퍼를 가리키는 포인터·길이·용량을 가집니다. 그래서 구조체를 복사하면 필드 값은 복사되지만 힙 버퍼는 공유되지 않고, `clone` 해야 새 버퍼가 생깁니다.

▶ 오른쪽 IDE의 `examples/01_struct_basics.rs` 를 실행해 보세요. 구조체 생성, 갱신 문법, 필드 이동, 뉴타입과 유닛 구조체의 크기를 한 번에 볼 수 있습니다.

▶ `examples/02_methods_impl.rs` 에서는 `&self`·`&mut self`·`self` 메서드와 연관 함수, 소비형 빌더를 직접 호출해 봅니다.

▶ `examples/03_derive.rs` 에서는 derive 로 만든 `Debug`·`Clone`·`Eq`·`Hash`·`Ord`·`Default` 가 실제로 어떤 동작을 하는지 확인합니다.

## 실무에서는

- **뉴타입으로 단위와 식별자를 구분합니다.** 금액을 `u32` 원 단위로 쓰더라도 `struct Cents(u32)` 로 감싸면 달러·센트 혼동을 컴파일러가 막아 줍니다. `OrderId` 와 `CustomerId` 를 섞는 실수도 같은 방법으로 막습니다.
- **생성자에서 검증하고 필드는 닫아 둡니다.** `pub` 필드는 유혹적이지만, 불변식이 깨지는 순간을 막을 수 없습니다. 테스트에서 필드를 직접 만져야 한다면 같은 모듈 안의 테스트로 제한합니다.
- **getter/setter 를 습관적으로 만들지 않습니다.** `get_quantity`/`set_quantity` 만 공개하면 결국 필드를 공개한 것과 다름없습니다. "수량을 더한다", "할인을 적용한다"처럼 의도가 드러나는 메서드를 노출합니다.
- **`derive` 는 의미를 확인하고 고릅니다.** `PartialEq` 는 필드 전체 비교, `Ord` 는 선언 순서대로 비교합니다. 정렬 기준이 다르면 `sort_by_key` 를 쓰거나 `Ord` 를 직접 구현합니다.
- **`Debug` 는 거의 항상 붙입니다.** 로그와 테스트 실패 메시지에서 값를 볼 수 있습니다. 단, 비밀번호·토큰 같은 민감 필드는 `Debug` 를 직접 구현해 가리는 편이 좋습니다.
- **구조체가 너무 커지면 책임을 나눕니다.** 필드가 15개를 넘고 메서드가 서로 다른 데이터만 만진다면, 응집도가 낮다는 신호입니다. 작은 구조체로 나누고 조합하세요.

## 정리

- `struct` 는 이름이 붙은 필드의 묶음이고, 인스턴스는 `Type { field: value }` 로 만듭니다. 갱신 문법 `..other` 는 `Copy` 가 아닌 필드를 이동시킵니다.
- 메서드는 `impl` 블록에 두고, `&self` 는 읽기, `&mut self` 는 수정, `self` 는 소비입니다. receiver 가 호출 뒤 원래 값을 쓸 수 있는지를 결정합니다.
- 연관 함수 `new` 는 생성자 관례이고, `Self` 는 impl 대상 타입입니다. 소비형 빌더는 설정 단계와 완성 상태를 구분합니다.
- 튜플 구조체는 단일 값을 감싸는 뉴타입으로 타입 혼동을 막고, 유닛 구조체는 타입 표식으로 씁니다.
- `derive` 는 `Debug`·`Clone`·`PartialEq`·`Eq`·`Ord`·`Hash`·`Default` 등의 기계적 구현을 만들어 줍니다. 필드가 그 트레이트를 만족해야 합니다.
- 좋은 구조체는 필드를 닫고 생성자에서 불변식을 검증합니다. 검증된 타입을 만들면 이후 코드에서 검증을 반복하지 않습니다.

## 다음 강의 예고

구조체가 "그리고(and)"의 타입이라면, 다음 강의 [열거형과 패턴 매칭](/courses/rust/03-types/02-enums-pattern-matching)의 열거형은 "또는(or)"의 타입입니다. 주문이 결제됨·배송됨·취소됨 중 하나인 상황처럼, 여러 모양 중 하나만 가능한 상태를 표현하고 `match` 로 빠짐없이 처리하는 법을 배웁니다.

## 더 읽을거리

- [The Rust Programming Language — 5.1 Defining and Instantiating Structs](https://doc.rust-lang.org/book/ch05-01-defining-structs.html)
- [The Rust Programming Language — 5.2 An Example Program Using Structs](https://doc.rust-lang.org/book/ch05-02-example-structs.html)
- [The Rust Programming Language — 5.3 Method Syntax](https://doc.rust-lang.org/book/ch05-03-method-syntax.html)
- [std — derive attribute](https://doc.rust-lang.org/reference/attributes/derive.html)
- [Rust API Guidelines — Naming](https://rust-lang.github.io/api-guidelines/naming.html)
