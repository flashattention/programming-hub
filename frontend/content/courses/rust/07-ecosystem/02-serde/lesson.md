---
title: "serde — 직렬화와 역직렬화"
summary: "구조체와 enum 을 JSON·TOML 같은 형식으로 바꾸는 serde 의 데이터 모델을 이해하고, rename·default·skip·flatten·deny_unknown_fields 같은 속성으로 외부 스키마에 맞추는 법을 배웁니다. enum 표현 네 가지와 커스텀 (역)직렬화, 스키마 변화에 강한 설계까지 다룹니다."
duration: 60
level: 중급
tags: [rust, serde, serde-json, serialization, json, api]
requiresKey: false
objectives:
  - "Serialize·Deserialize 를 derive 하고 serde_json 으로 구조체를 JSON 과 상호 변환할 수 있다"
  - "rename·rename_all·default·skip_serializing_if 로 외부 JSON 스키마에 필드를 맞출 수 있다"
  - "flatten 과 deny_unknown_fields 의 효과와 함께 쓸 수 없는 조합을 설명할 수 있다"
  - "enum 의 externally/internally/adjacently/untagged 표현을 상황에 맞게 선택할 수 있다"
  - "deserialize_with 로 쉼표 포함 금액 같은 비표준 값을 안전하게 파싱할 수 있다"
---

## 왜 필요한가요?

Rust 서비스는 혼자 동작하지 않습니다. 결제 서비스가 JSON 이벤트를 보내고, 설정은 TOML 로 읽고, 로그는 JSON Lines 로 남기고, 프런트엔드는 camelCase 를 기대합니다. 이 모든 경계에서 **메모리의 타입**과 **바이트의 형식**을 바꾸는 일이 일어납니다.

손으로 JSON 을 파싱하면 어떤 일이 벌어질까요? 문자열을 찾아 자르고, 키가 없으면 기본값을 넣고, 숫자가 아닌 값이 오면 오류를 만들고, 중첩 객체를 따라가며 타입을 확인해야 합니다. 필드 하나가 추가될 때마다 이 코드를 고칩니다. 오타 하나로 런타임에 패닉이 납니다.

serde 는 이 반복을 **derive 한 줄**로 줄입니다. 구조체 필드와 JSON 키의 대응을 선언하면, 컴파일러가 직렬화·역직렬화 코드를 만들어 줍니다. 필드 타입이 맞지 않으면 컴파일 단계에서 막히고, 입력이 스키마와 다르면 `Result` 로 오류가 돌아옵니다. `unwrap` 만 하지 않으면 프로세스가 죽지 않습니다.

하지만 derive 만으로 끝나지 않습니다. 실제 API 는 `customer_id` 대신 `customerId` 를 쓰고, 값이 없을 때 키를 아예 빼고, 이벤트 종류에 따라 다른 필드를 같은 레벨에 둡니다. 이번 강의는 serde 의 **속성**과 **표현 방식**을 통해 외부 스키마와 Rust 타입 사이의 번역을 정확히 맞추는 법을 다룹니다.

## 핵심 개념 1: serde 의 데이터 모델과 derive

serde 는 특정 형식에 종속되지 않습니다. 구조체를 29가지 정도의 **데이터 모델**로 표현하고, 각 형식 크레이트(serde_json, toml, serde_yaml 등)가 그 모델을 자기 문법으로 씁니다. 그래서 같은 타입에 `Serialize`·`Deserialize` 를 한 번 구현하면 JSON·TOML·MessagePack 등 여러 형식에 재사용할 수 있습니다.

```rust
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
struct Customer {
    id: u64,
    name: String,
    vip: bool,
}
```

`Serialize` 는 구조체 → 데이터 모델, `Deserialize` 는 데이터 모델 → 구조체입니다. 둘 다 derive 할 수 있고, 한쪽만 필요하면 한쪽만 붙입니다. 예를 들어 응답 전용 타입은 `Serialize` 만, 설정 파일 타입은 `Deserialize` 만 붙이면 실수로 반대 방향을 쓰는 일을 줄입니다.

```rust
let customer = Customer { id: 501, name: String::from("김서연"), vip: true };

let json = serde_json::to_string(&customer)?;          // 압축 JSON
let pretty = serde_json::to_string_pretty(&customer)?; // 들여쓰기
let value = serde_json::to_value(&customer)?;          // Value 트리

let parsed: Customer = serde_json::from_str(&json)?;
let from_bytes: Customer = serde_json::from_slice(json.as_bytes())?;
```

파일이나 소켓처럼 스트림이면 `to_writer`·`from_reader` 를 씁니다. 전체 문자열을 메모리에 올리지 않아 대용량 처리에 유리합니다.

serde_json 의 `Value` 는 스키마를 모르는 JSON 을 다룰 때 유용합니다. 다만 `Value` 를 거치면 모든 문자열이 할당되고 타입 검사가 런타임으로 밀립니다. 구조가 정해져 있다면 구조체로 바로 파싱하는 편이 빠르고 안전합니다.

> [!NOTE]
> `Serialize`/`Deserialize` derive 는 `serde` 크레이트의 `derive` feature 가 필요합니다. `Cargo.toml` 에 `serde = { version = "1", features = ["derive"] }` 처럼 적습니다. 이 샌드박스에는 이미 켜져 있습니다.

## 핵심 개념 2: 필드 이름과 기본값 — rename 계열

외부 JSON 의 키 이름이 Rust 필드와 다를 때는 `rename` 을 씁니다. 규칙적으로 다르면 `rename_all` 로 한 번에 바꿉니다.

```rust
#[derive(Debug, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
struct Customer {
    customer_id: u64,   // JSON: customerId
    full_name: String,  // JSON: fullName
    #[serde(rename = "e-mail")]
    email: String,      // JSON: e-mail
}
```

`rename_all` 은 구조체 필드와 enum 변형 이름에 적용됩니다. 지원되는 표기법은 `lowercase`, `UPPERCASE`, `PascalCase`, `camelCase`, `snake_case`, `SCREAMING_SNAKE_CASE`, `kebab-case`, `SCREAMING-KEBAB-CASE` 등입니다. 개별 필드에 `rename` 을 붙이면 `rename_all` 보다 우선합니다.

값이 없을 때 기본값을 쓰려면 `default` 를 붙입니다.

```rust
#[derive(Debug, Deserialize)]
struct Event {
    id: String,
    #[serde(default)]
    retries: u8,
    #[serde(default = "default_channel")]
    channel: String,
}

fn default_channel() -> String {
    String::from("web")
}
```

`#[serde(default)]` 는 필드 타입의 `Default` 를 씁니다. `Option<T>` 는 `None`, `Vec<T>` 는 빈 벡터, `bool` 은 `false` 입니다. `default = "함수"` 로 직접 만들 수도 있습니다. `default` 는 **역직렬화에만** 영향을 줍니다.

직렬화에서 `None` 이나 기본값을 생략하려면 `skip_serializing_if` 를 씁니다.

```rust
#[serde(default, skip_serializing_if = "Option::is_none")]
note: Option<String>,

#[serde(default, skip_serializing_if = "is_false")]
vip: bool,
```

여기서 흔한 실수가 있습니다. `skip_serializing_if` 만 붙이고 `default` 를 빼면, 생략된 키를 다시 읽을 때 필수 필드가 없어 역직렬화가 실패합니다. **생략하는 필드는 기본값을 함께 둡니다.**

`deny_unknown_fields` 는 구조체에 없는 키가 오면 오류를 냅니다. 외부 입력을 엄격히 검증하고 오타를 조기에 잡고 싶을 때 유용합니다. 반대로 API 가 필드를 추가할 예정이라면 이 속성을 붙이지 않아야 합니다. 구버전 서비스가 새 필드를 만나 오류를 내면 안 되기 때문입니다.

| 속성 | 방향 | 효과 | 주의 |
|---|---|---|---|
| `rename` | 양방향 | 키 이름 변경 | 개별 필드 |
| `rename_all` | 양방향 | 규칙적 이름 변경 | 구조체·enum |
| `default` | 역직렬화 | 키가 없을 때 기본값 | 생략 필드에 필수 |
| `skip_serializing_if` | 직렬화 | 조건이 참이면 키 생략 | `default` 와 함께 |
| `skip` | 양방향 | 항상 제외 | 역직렬화 시 기본값 필요 |
| `flatten` | 양방향 | 중첩 객체를 평평하게 | `deny_unknown_fields` 와 비호환 |
| `deny_unknown_fields` | 역직렬화 | 모르는 키 거부 | 스키마 확장과 충돌 |

## 핵심 개념 3: enum 표현 네 가지

Rust enum 은 "여러 모양 중 하나"를 표현합니다. serde 는 이를 JSON 으로 옮기는 네 가지 방식을 제공합니다.

**externally tagged(기본)** 는 변형 이름을 키로 씁니다.

```json
{"Paid":{"paid_at":"2026-12-01T09:00:00Z"}}
{"Cancelled":null}
```

별도 속성이 없으면 이 방식입니다. 변형 이름이 그대로 노출되므로 외부 API 에서는 `rename_all` 로 snake_case 를 쓰는 경우가 많습니다.

**internally tagged** 는 태그를 객체 안에 넣습니다. 가장 읽기 좋아 API 에서 자주 씁니다.

```rust
#[serde(tag = "type", rename_all = "snake_case")]
enum Status {
    Paid { paid_at: String },
    Shipped { carrier: String },
    Cancelled,
}
```

```json
{"type":"paid","paid_at":"2026-12-01T09:00:00Z"}
{"type":"cancelled"}
```

제약이 있습니다. tuple variant(`Paid(String)`)에는 쓸 수 없고, newtype variant 도 내부 값이 map 이어야 합니다. 또한 같은 객체에 다른 필드와 섞을 때 태그 키가 충돌하지 않도록 주의합니다.

**adjacently tagged** 는 태그와 내용을 나란히 둡니다.

```rust
#[serde(tag = "kind", content = "data", rename_all = "snake_case")]
enum Message {
    Shipped { carrier: String },
    Cancelled,
}
```

```json
{"kind":"shipped","data":{"carrier":"CJ"}}
{"kind":"cancelled"}
```

tuple variant 도 쓸 수 있고, 태그와 내용이 분리되어 파싱이 단순합니다. 외부 시스템이 이 형태를 요구할 때 사용합니다.

**untagged** 는 태그 없이 모양으로 구분합니다.

```rust
#[serde(untagged)]
enum Amount {
    Number(u64),
    Text(String),
}
```

```json
12000
"12000원"
```

유연하지만 **오류 메시지가 나빠집니다**. 어느 변형과도 맞지 않으면 "data did not match any variant" 정도만 나오고, 어디가 문제인지 알기 어렵습니다. 또한 변형 순서에 따라 해석이 달라질 수 있으므로, 정말 필요한 경우에만 씁니다.

```mermaid
flowchart LR
    A["Rust enum"] --> B["externally 태그<br/>변형 이름이 키"]
    A --> C["internally 태그<br/>type 키를 객체 안에"]
    A --> D["adjacently 태그<br/>kind 와 data 분리"]
    A --> E["untagged<br/>모양으로 추론"]
    C --> F["API 응답에 권장<br/>tuple variant 불가"]
    E --> G["유연하지만<br/>오류 메시지 약함"]
```

## 핵심 개념 4: flatten 과 중첩 구조

`flatten` 은 필드의 내용을 부모 객체의 키로 펼칩니다. 공통 메타데이터와 이벤트 본문을 분리하면서 JSON 은 평평하게 유지할 때 유용합니다.

```rust
#[derive(Debug, Serialize, Deserialize)]
struct Event {
    #[serde(rename = "event_id")]
    id: String,
    #[serde(flatten)]
    kind: EventKind,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    note: Option<String>,
}

#[derive(Debug, Serialize, Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
enum EventKind {
    OrderPaid { order_id: u64 },
    OrderCancelled { reason: String },
}
```

```json
{"event_id":"evt-1","type":"order_paid","order_id":9001,"note":"선물 포장"}
```

`kind` 의 내부 태그와 필드가 최상위로 펼쳐집니다. `Event` 에 `deny_unknown_fields` 를 함께 붙이면 serde 가 지원하지 않아 컴파일 오류가 납니다. 평평한 구조에서 엄격한 검증이 필요하면 별도 검증 단계를 두거나 `serde_ignored` 같은 도구를 검토합니다.

`flatten` 은 편리하지만 비용이 있습니다. serde 는 펼친 필드를 처리하기 위해 내부적으로 버퍼링을 하므로, 아주 큰 배열을 자주 파싱하는 경로에서는 직접 중첩 구조를 쓰는 편이 빠를 수 있습니다. 또한 `flatten` 된 `Option` 필드는 "없음"과 "null" 을 구분하기 어려워지는 경우가 있습니다. 스키마를 설계할 때 이 차이를 확인합니다.

## 핵심 개념 5: 커스텀 (역)직렬화

외부 값이 Rust 의 기본 표현과 다를 때가 있습니다. 금액이 `"39,000"` 같은 문자열로 오거나, 날짜가 여러 형식으로 섞여 오거나, 불리언이 `"Y"`/`"N"` 으로 옵니다.

가장 작은 도구는 `deserialize_with` 입니다.

```rust
use serde::{Deserialize, Deserializer, de};

fn parse_won<'de, D>(deserializer: D) -> Result<u32, D::Error>
where
    D: Deserializer<'de>,
{
    let raw = String::deserialize(deserializer)?;
    raw.replace(',', "")
        .trim()
        .parse()
        .map_err(|e| de::Error::custom(format!("금액을 읽을 수 없습니다: {raw:?} ({e})")))
}

#[derive(Debug, Deserialize)]
struct Invoice {
    id: String,
    #[serde(deserialize_with = "parse_won")]
    amount: u32,
}
```

`serde::de::Error::custom` 으로 원인을 담은 오류를 만들 수 있습니다. `Deserializer` 의 라이프타임 `'de` 는 입력에서 빌려오는 역직렬화를 지원하기 위한 것입니다.

직렬화 쪽은 `serialize_with` 로 직접 씁니다. 양쪽을 함께 정의하려면 `#[serde(with = "module")]` 로 `serialize`·`deserialize` 함수를 가진 모듈을 지정합니다.

```rust
mod won_string {
    use serde::{Deserialize, Deserializer, Serializer};

    pub fn serialize<S>(value: &u32, serializer: S) -> Result<S::Ok, S::Error>
    where
        S: Serializer,
    {
        serializer.serialize_str(&format!("{value}"))
    }

    pub fn deserialize<'de, D>(deserializer: D) -> Result<u32, D::Error>
    where
        D: Deserializer<'de>,
    {
        let raw = String::deserialize(deserializer)?;
        raw.replace(',', "").parse().map_err(serde::de::Error::custom)
    }
}
```

타입 자체에 변환 규칙을 새기고 싶다면 `#[serde(try_from = "String", into = "String")]` 을 씁니다. `TryFrom<String>` 이 검증을 담당하므로 "만들어졌다면 유효하다"는 불변식을 유지할 수 있습니다. 단, `into` 를 쓰려면 `Clone` 과 `From<타입> for String` 구현이 필요합니다.

> [!WARNING]
> `deserialize_with` 는 `Option<T>` 필드에서 조심해야 합니다. 키가 없을 때 기본값을 쓰려면 `default` 를 함께 붙이고, `null` 을 허용하려면 함수가 `Option` 을 받도록 설계합니다. 두 경우를 구분하지 않으면 "필드 없음"과 "명시적 null" 이 같은 값이 됩니다.

## 핵심 개념 6: 스키마 변화와 성능

직렬화 코드는 외부와의 계약입니다. 상대가 필드를 추가하거나 타입을 바꾸면 내 파서가 깨질 수 있습니다. 다음 원칙이 도움이 됩니다.

- **추가에는 관대하고, 삭제에는 엄격합니다.** 새 필드는 무시하도록 두고(`deny_unknown_fields` 없이), 필수 필드를 없애는 변경은 버전을 올립니다.
- **`Option` 은 "없을 수 있음"을 표현합니다.** 기본값이 의미 있는 필드는 `default` 를 쓰고, 진짜로 모르는 값은 `Option` 을 씁니다. 둘을 섞으면 "0" 과 "없음" 을 구분할 수 없습니다.
- **enum 에 새 변형이 오면 오류입니다.** `#[serde(other)]` 는 internally/adjacently tagged enum 에서 알 수 없는 변형을 하나로 모을 때 씁니다. 다만 원본 값을 보존하지 못하므로 로그·감사에는 부적합할 수 있습니다.
- **필드 순서에 의존하지 않습니다.** JSON 객체 순서는 보장되지 않고, 테스트에서 문자열 전체를 비교하면 깨지기 쉽습니다. `Value` 로 비교하거나 구조체 왕복 비교를 합니다.

성능 면에서는 다음을 기억합니다.

| 상황 | 선택 |
|---|---|
| 구조가 고정된 요청/응답 | 구조체에 바로 `from_str` |
| 일부 필드만 필요 | `#[derive(Deserialize)]` 부분 구조체 또는 `Value` |
| 큰 파일 스트리밍 | `serde_json::Deserializer::from_reader` + `into_iter` |
| 문자열 복사 줄이기 | `#[serde(borrow)]` 로 `&str` 역직렬화(라이프타임 필요) |
| 여러 형식 지원 | serde 데이터 모델 + 형식별 크레이트 |

`Deserializer::from_reader(reader).into_iter::<T>()` 는 JSON Lines 처럼 연속된 JSON 값을 하나씩 읽습니다. 파일 전체를 `Vec<Value>` 로 올리지 않아 메모리를 아낍니다.

▶ 오른쪽 IDE의 `examples/01_derive_basic.rs` 를 실행해 보세요. 구조체와 JSON 의 왕복, `Value` 추출, pretty 출력이 들어 있습니다.

▶ `examples/02_attributes.rs` 에서는 camelCase 변환, 기본값, 생략, flatten, 알 수 없는 필드 거부를 확인합니다.

▶ `examples/03_enums_custom.rs` 에서는 enum 표현 네 가지와 쉼표 포함 금액 파서를 비교합니다.

## 실무에서는

- **API 경계마다 별도 타입을 둡니다.** 도메인 모델에 `#[serde(rename)]` 을 잔뜩 붙이면 내부 리팩터링이 외부 스키마에 묶입니다. 요청/응답 DTO 를 따로 두고 `From` 으로 변환합니다.
- **`unwrap` 대신 오류를 문맥과 함께 돌려줍니다.** `serde_json::Error` 는 줄·열 정보를 담습니다. `anyhow::Context` 로 "주문 이벤트 파싱" 같은 맥락을 붙이면 로그에서 원인을 빨리 찾습니다.
- **테스트에 실제 payload 를 넣습니다.** 손으로 만든 최소 JSON 은 실제 API 의 null·누락·추가 필드를 반영하지 못합니다. 익명화한 실제 응답을 픽스처로 두고 왕복 테스트를 만듭니다.
- **날짜·시간은 명시적 형식으로 다룹니다.** `chrono` 의 `DateTime<Utc>` 는 RFC 3339 를 기본으로 씁니다. 로컬 시간대 문자열을 그대로 받으면 서버 시간대에 따라 결과가 달라집니다.
- **`skip_serializing_if` 는 API 계약입니다.** 소비자가 "키가 항상 있다"고 가정하면 생략이 버그가 됩니다. OpenAPI 문서에 optional 여부를 적고, 통합 테스트로 확인합니다.
- **민감 필드는 직렬화에서 제외합니다.** 비밀번호·토큰 필드는 `#[serde(skip)]` 또는 별도 응답 타입으로 빼고, `Debug` 구현도 가립니다. 로그에 구조체를 통째로 남기지 않습니다.

## 정리

- serde 는 형식 독립적인 데이터 모델을 통해 한 번의 derive 로 JSON·TOML 등 여러 형식의 직렬화를 지원합니다.
- `rename`·`rename_all` 로 키 이름을, `default` 로 누락 값을, `skip_serializing_if` 로 생략을 제어합니다. 생략 필드에는 `default` 를 함께 둡니다.
- enum 은 externally·internally·adjacently·untagged 네 방식으로 표현합니다. API 응답에는 internally tagged 가 읽기 좋고, untagged 는 오류 진단이 약합니다.
- `flatten` 은 중첩 구조를 평평하게 만들지만 `deny_unknown_fields` 와 함께 쓸 수 없고, 일부 비용이 있습니다.
- `deserialize_with`·`with`·`try_from` 으로 비표준 값을 검증하며 변환하고, 오류에는 원본 값을 담습니다.
- 스키마 변화에는 추가에 관대하고 삭제에 엄격하게 대응하며, 문자열 전체 비교 대신 구조체 왕복이나 `Value` 비교로 테스트합니다.

## 다음 강의 예고

JSON 을 안전하게 다룰 수 있게 되었으니, 다음 강의 [CLI 만들기](/courses/rust/07-ecosystem/03-cli-clap) 에서는 clap derive 로 명령줄 도구를 만듭니다. 서브커맨드, 옵션 검증, 종료 코드, 표준 입출력, 사용자 친화적인 오류 메시지까지 실무 CLI 의 기본기를 다집니다.

## 더 읽을거리

- [serde — Serialize and Deserialize](https://serde.rs/)
- [serde — Field attributes](https://serde.rs/field-attrs.html)
- [serde — Enum representations](https://serde.rs/enum-representations.html)
- [serde_json — API documentation](https://docs.rs/serde_json/latest/serde_json/)
- [The Cargo book — Specifying dependencies](https://doc.rust-lang.org/cargo/reference/specifying-dependencies.html)
