// 구조화 로그를 JSON 으로 남기고, 테스트에서 출력 내용을 검증합니다.
//
// 로그를 문자열로 조합하면 검색·집계가 어렵습니다.
// 필드를 key=value 로 두고 JSON 으로 직렬화하면 로그 수집기가 바로 인덱싱할 수 있습니다.

use std::io::{self, Write};
use std::sync::{Arc, Mutex};
use tracing::{error, info, info_span};
use tracing_subscriber::fmt::MakeWriter;

#[derive(Clone, Default)]
struct Buffer(Arc<Mutex<Vec<u8>>>);

struct BufferWriter(Arc<Mutex<Vec<u8>>>);

impl Write for BufferWriter {
    fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
        self.0.lock().expect("버퍼 락").extend_from_slice(bytes);
        Ok(bytes.len())
    }

    fn flush(&mut self) -> io::Result<()> {
        Ok(())
    }
}

impl<'a> MakeWriter<'a> for Buffer {
    type Writer = BufferWriter;

    fn make_writer(&'a self) -> Self::Writer {
        BufferWriter(self.0.clone())
    }
}

fn main() {
    let buffer = Buffer::default();

    tracing_subscriber::fmt()
        .json()
        .with_writer(buffer.clone())
        .with_ansi(false)
        .without_time()
        .with_target(false)
        .with_current_span(true)
        .with_span_list(true)
        .with_max_level(tracing::Level::INFO)
        .init();

    let span = info_span!("checkout", request_id = "req-7", customer_id = 501);
    let _guard = span.enter();

    info!(order_id = 9001, total_cents = 93_000, "order paid");
    error!(order_id = 9002, reason = "card_declined", "payment failed");
    drop(_guard);

    let text = String::from_utf8(buffer.0.lock().expect("버퍼 락").clone()).expect("UTF-8");
    let lines: Vec<&str> = text.lines().collect();
    assert_eq!(lines.len(), 2, "두 개의 JSON 로그 줄: {text}");

    let first: serde_json::Value = serde_json::from_str(lines[0]).expect("JSON 로그");
    assert_eq!(first["fields"]["message"], "order paid");
    assert_eq!(first["fields"]["order_id"], 9001);
    assert_eq!(first["level"], "INFO");
    assert_eq!(first["span"]["request_id"], "req-7");
    assert_eq!(first["span"]["customer_id"], 501);

    let second: serde_json::Value = serde_json::from_str(lines[1]).expect("JSON 로그");
    assert_eq!(second["level"], "ERROR");
    assert_eq!(second["fields"]["reason"], "card_declined");

    println!("✅ JSON 구조화 로그 검증 완료");
}
