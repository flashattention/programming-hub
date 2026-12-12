// 실습: 주문 이벤트 JSON 을 serde 로 안전하게 다루기
//
// 결제 서비스가 보내는 이벤트 두 종류를 받습니다.
//
//   {"event_id":"evt-1","type":"order_paid","order_id":9001,"note":"선물 포장"}
//   {"event_id":"evt-2","type":"order_cancelled","reason":"고객 요청"}
//
// 아래 구조체에 serde 속성을 추가하고 두 함수를 완성하세요.
// 채점 구역은 바꾸지 마세요.
//
// 1. Event::id 는 JSON 의 "event_id" 키와 연결합니다.
// 2. Event::kind 는 JSON 최상위의 "type" 키로 종류를 구분합니다.
//    - "order_paid"      → EventKind::OrderPaid { order_id }
//    - "order_cancelled" → EventKind::OrderCancelled { reason }
//    - 두 변형의 필드도 최상위에 함께 옵니다. 중첩 객체가 아닙니다.
// 3. note 가 None 이면 직렬화 결과에서 키를 생략합니다.
// 4. parse_event 는 문자열을 Event 로, event_to_json 은 Event 를 압축 JSON 문자열로 바꿉니다.

use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
struct Event {
    // TODO: "event_id" 키와 연결
    id: String,
    // TODO: 최상위 "type" 태그로 구분하고 필드를 펼치기
    kind: EventKind,
    // TODO: 없으면 생략
    note: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
enum EventKind {
    // TODO: snake_case 이름과 내부 태그
    OrderPaid { order_id: u64 },
    OrderCancelled { reason: String },
}

fn parse_event(raw: &str) -> Result<Event, serde_json::Error> {
    // TODO: serde_json::from_str
    let _ = raw;
    Err(serde_json::Error::io(std::io::Error::other("아직 구현되지 않았습니다")))
}

fn event_to_json(event: &Event) -> Result<String, serde_json::Error> {
    // TODO: serde_json::to_string
    let _ = event;
    Ok(String::new())
}

fn main() {
    // ---- 자가 채점
    let raw = r#"{"event_id":"evt-1","type":"order_paid","order_id":9001,"note":"선물 포장"}"#;
    let paid = parse_event(raw).expect("order_paid 이벤트를 파싱해야 합니다");
    assert_eq!(paid.id, "evt-1", "event_id 가 id 로 들어와야 합니다");
    assert_eq!(
        paid.kind,
        EventKind::OrderPaid { order_id: 9001 },
        "type 태그와 order_id 를 읽어야 합니다"
    );
    assert_eq!(paid.note.as_deref(), Some("선물 포장"), "note 보존");

    let raw = r#"{"event_id":"evt-2","type":"order_cancelled","reason":"고객 요청"}"#;
    let cancelled = parse_event(raw).expect("order_cancelled 이벤트를 파싱해야 합니다");
    assert_eq!(
        cancelled.kind,
        EventKind::OrderCancelled { reason: String::from("고객 요청") },
        "reason 을 읽어야 합니다"
    );
    assert!(cancelled.note.is_none(), "note 가 없으면 None");

    let json = event_to_json(&cancelled).expect("직렬화");
    assert!(json.contains(r#""event_id":"evt-2""#), "event_id 키: {json}");
    assert!(json.contains(r#""type":"order_cancelled""#), "type 태그: {json}");
    assert!(!json.contains("note"), "None 인 note 는 생략: {json}");

    let roundtrip = parse_event(&json).expect("직렬화 결과를 다시 파싱");
    assert_eq!(roundtrip, cancelled, "왕복 변환은 원래 값과 같아야 합니다");

    let paid_json = event_to_json(&paid).expect("직렬화");
    assert!(paid_json.contains(r#""note":"선물 포장""#), "note 가 있으면 포함: {paid_json}");

    let missing = r#"{"event_id":"evt-3","type":"order_paid"}"#;
    assert!(parse_event(missing).is_err(), "order_id 가 없으면 오류");
    let unknown = r#"{"event_id":"evt-4","type":"order_refunded"}"#;
    assert!(parse_event(unknown).is_err(), "알 수 없는 type 은 오류");

    println!("✅ 모든 테스트 통과!");
}
