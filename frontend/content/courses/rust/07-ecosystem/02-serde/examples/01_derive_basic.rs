// serde derive 의 가장 기본적인 사용법입니다.
//
// 구조체에 Serialize·Deserialize 를 derive 하면 serde_json 으로
// JSON 문자열과 구조체를 서로 바꿀 수 있습니다.

use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
struct Customer {
    id: u64,
    name: String,
    vip: bool,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
struct Order {
    id: u64,
    customer: Customer,
    total_cents: u32,
}

fn main() {
    let order = Order {
        id: 9001,
        customer: Customer {
            id: 501,
            name: String::from("김서연"),
            vip: true,
        },
        total_cents: 93_000,
    };

    // 구조체 → JSON 문자열
    let json = serde_json::to_string(&order).expect("직렬화 실패");
    println!("JSON: {json}");

    // JSON 문자열 → 구조체
    let parsed: Order = serde_json::from_str(&json).expect("역직렬화 실패");
    assert_eq!(parsed, order);
    assert_eq!(parsed.customer.name, "김서연");

    // 문자열을 거치지 않고 Value 로 다루면 일부 필드만 꺼내기 좋습니다.
    let value = serde_json::to_value(&order).expect("Value 변환 실패");
    assert_eq!(value["customer"]["vip"], serde_json::json!(true));
    assert_eq!(value["total_cents"].as_u64(), Some(93_000));

    // 사람이 읽기 좋은 형식(들여쓰기)도 같은 API 로 만들 수 있습니다.
    let pretty = serde_json::to_string_pretty(&order).expect("pretty 직렬화 실패");
    assert!(pretty.contains("\n  \"id\": 9001"));

    println!("필드 추출: customer.name = {}", value["customer"]["name"]);
    println!("✅ 기본 직렬화·역직렬화 확인 완료");
}
