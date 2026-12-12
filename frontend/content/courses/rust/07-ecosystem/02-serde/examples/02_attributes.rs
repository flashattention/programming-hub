// serde 속성(attribute)으로 외부 JSON 스키마에 맞추는 방법입니다.
//
// API 응답은 Rust 필드 이름과 다를 때가 많습니다.
// rename·rename_all·default·skip_serializing_if·flatten·deny_unknown_fields 를 확인합니다.

use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Customer {
    customer_id: u64,
    full_name: String,
    // JSON 에 없으면 false, 직렬화할 때 false 면 키를 생략합니다.
    #[serde(default, skip_serializing_if = "is_false")]
    vip: bool,
}

fn is_false(value: &bool) -> bool {
    !*value
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
struct Address {
    city: String,
    zip: String,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
struct Profile {
    nickname: String,
    #[serde(flatten)]
    address: Address,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
struct Event {
    #[serde(rename = "event_id")]
    id: String,
    #[serde(default = "default_channel")]
    channel: String,
    #[serde(skip)]
    seen: bool,
}

fn default_channel() -> String {
    String::from("web")
}

fn main() {
    // camelCase 로 들어오는 외부 스키마를 그대로 받습니다.
    let raw = r#"{"customerId":501,"fullName":"김서연","vip":true}"#;
    let customer: Customer = serde_json::from_str(raw).expect("camelCase 역직렬화");
    assert_eq!(customer.customer_id, 501);
    assert_eq!(customer.full_name, "김서연");

    // vip 가 없으면 default 인 false 가 됩니다.
    let raw = r#"{"customerId":502,"fullName":"박민준"}"#;
    let basic: Customer = serde_json::from_str(raw).expect("기본값 역직렬화");
    assert!(!basic.vip);

    // false 는 skip_serializing_if 로 생략됩니다.
    let json = serde_json::to_string(&basic).expect("직렬화");
    assert!(!json.contains("vip"), "false 인 vip 는 생략되어야 합니다: {json}");
    assert!(json.contains("customerId"), "camelCase 키를 써야 합니다: {json}");

    // deny_unknown_fields 는 오타나 예상 밖 필드를 조용히 무시하지 않습니다.
    let extra = r#"{"customerId":503,"fullName":"이도윤","age":30}"#;
    assert!(serde_json::from_str::<Customer>(extra).is_err(), "알 수 없는 필드는 오류여야 합니다");

    // flatten 은 중첩 객체를 평평하게 펼칩니다.
    let raw = r#"{"nickname":"서연","city":"서울","zip":"04524"}"#;
    let profile: Profile = serde_json::from_str(raw).expect("flatten 역직렬화");
    assert_eq!(profile.address.city, "서울");
    let flat = serde_json::to_string(&profile).expect("flatten 직렬화");
    assert!(flat.contains("\"city\":\"서울\""), "도시가 최상위 키로 나와야 합니다: {flat}");

    // default 함수와 skip 은 직렬화·역직렬화 양쪽에서 다르게 동작합니다.
    let raw = r#"{"event_id":"evt-1"}"#;
    let event: Event = serde_json::from_str(raw).expect("기본 채널");
    assert_eq!(event.channel, "web");
    let json = serde_json::to_string(&event).expect("직렬화");
    assert!(!json.contains("seen"), "skip 필드는 직렬화되지 않습니다: {json}");

    println!("✅ serde 속성 확인 완료");
}
