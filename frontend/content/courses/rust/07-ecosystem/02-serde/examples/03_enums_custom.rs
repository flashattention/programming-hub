// enum 을 JSON 으로 표현하는 네 가지 방식과 커스텀 파서입니다.
//
// 같은 "상태"라도 API 설계에 따라 externally tagged, internally tagged,
// adjacently tagged, untagged 중 하나를 고릅니다.

use serde::{Deserialize, Deserializer, Serialize, de};

// 기본 표현: {"Paid":{"paid_at":"..."}}
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
enum ExternalStatus {
    Paid { paid_at: String },
    Shipped { carrier: String },
    Cancelled,
}

// 내부 태그: {"type":"paid","paid_at":"..."}
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(tag = "type", rename_all = "snake_case")]
enum InternalStatus {
    Paid { paid_at: String },
    Shipped { carrier: String },
    Cancelled,
}

// 인접 태그: {"kind":"shipped","data":{"carrier":"..."}}
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(tag = "kind", content = "data", rename_all = "snake_case")]
enum AdjacentStatus {
    Shipped { carrier: String },
    Cancelled,
}

// 태그 없이 모양으로 구분: 숫자면 Number, 문자열이면 Text
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(untagged)]
enum Amount {
    Number(u64),
    Text(String),
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
struct Invoice {
    id: String,
    #[serde(deserialize_with = "parse_won")]
    amount: u32,
}

// "39,000" 처럼 쉼표가 들어간 금액 문자열을 u32 로 읽습니다.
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

fn main() {
    let paid = InternalStatus::Paid { paid_at: String::from("2026-12-01T09:00:00Z") };
    let json = serde_json::to_string(&paid).expect("직렬화");
    assert_eq!(json, r#"{"type":"paid","paid_at":"2026-12-01T09:00:00Z"}"#);
    let back: InternalStatus = serde_json::from_str(&json).expect("역직렬화");
    assert_eq!(back, paid);

    let external: ExternalStatus = serde_json::from_str(r#"{"shipped":{"carrier":"CJ"}}"#)
        .expect("externally tagged");
    assert_eq!(external, ExternalStatus::Shipped { carrier: String::from("CJ") });

    let adjacent: AdjacentStatus = serde_json::from_str(r#"{"kind":"cancelled"}"#)
        .expect("adjacently tagged");
    assert_eq!(adjacent, AdjacentStatus::Cancelled);

    let n: Amount = serde_json::from_str("12000").expect("숫자 금액");
    let t: Amount = serde_json::from_str(r#""12000원""#).expect("문자열 금액");
    assert_eq!(n, Amount::Number(12_000));
    assert_eq!(t, Amount::Text(String::from("12000원")));

    let invoice: Invoice =
        serde_json::from_str(r#"{"id":"INV-1","amount":"39,000"}"#).expect("커스텀 금액");
    assert_eq!(invoice.amount, 39_000);

    // 알 수 없는 태그는 오류가 됩니다. untagged 와 달리 원인을 추적하기 쉽습니다.
    let bad = serde_json::from_str::<InternalStatus>(r#"{"type":"refunded"}"#);
    assert!(bad.is_err());

    println!("✅ enum 표현과 커스텀 파서 확인 완료");
}
