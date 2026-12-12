// 비동기 요청을 span 으로 묶고, 간단한 메트릭을 함께 기록합니다.
//
// 로그는 "무슨 일이 있었는지"를 알려 주고, 메트릭은 "얼마나 자주·얼마나 느린지"를 셉니다.
// 두 가지를 같은 요청 ID 로 연결하면 장애 분석이 쉬워집니다.

use std::io::{self, Write};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use tracing::{Instrument, error, info, info_span};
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

#[derive(Default)]
struct Metrics {
    requests: AtomicU64,
    errors: AtomicU64,
    total_ms: AtomicU64,
    max_ms: AtomicU64,
}

impl Metrics {
    fn record(&self, duration_ms: u64, failed: bool) {
        self.requests.fetch_add(1, Ordering::Relaxed);
        self.total_ms.fetch_add(duration_ms, Ordering::Relaxed);
        self.max_ms.fetch_max(duration_ms, Ordering::Relaxed);
        if failed {
            self.errors.fetch_add(1, Ordering::Relaxed);
        }
    }

    fn snapshot(&self) -> (u64, u64, u64, u64) {
        (
            self.requests.load(Ordering::Relaxed),
            self.errors.load(Ordering::Relaxed),
            self.total_ms.load(Ordering::Relaxed),
            self.max_ms.load(Ordering::Relaxed),
        )
    }
}

async fn handle(metrics: Arc<Metrics>, request_id: &str, fail: bool, duration_ms: u64) {
    info!(duration_ms, "request started");
    tokio::task::yield_now().await; // span 은 await 를 넘어 유지됩니다.

    if fail {
        error!(reason = "upstream_timeout", "request failed");
    } else {
        info!(status = 200, "request completed");
    }
    metrics.record(duration_ms, fail);
    let _ = request_id;
}

#[tokio::main]
async fn main() {
    let buffer = Buffer::default();
    tracing_subscriber::fmt()
        .with_writer(buffer.clone())
        .with_ansi(false)
        .without_time()
        .with_target(false)
        .with_max_level(tracing::Level::INFO)
        .init();

    let metrics = Arc::new(Metrics::default());

    for (request_id, fail, duration_ms) in [("req-1", false, 12), ("req-2", true, 30)] {
        let span = info_span!("http_request", request_id, method = "GET", path = "/orders");
        handle(metrics.clone(), request_id, fail, duration_ms)
            .instrument(span)
            .await;
    }

    let (requests, errors, total_ms, max_ms) = metrics.snapshot();
    assert_eq!(requests, 2, "요청 수");
    assert_eq!(errors, 1, "실패 수");
    assert_eq!(total_ms, 42, "총 소요 시간(입력값 기준)");
    assert_eq!(max_ms, 30, "최대 소요 시간(입력값 기준)");

    let text = String::from_utf8(buffer.0.lock().expect("버퍼 락").clone()).expect("UTF-8");
    assert!(text.contains(r#"request_id="req-1""#), "첫 요청 span: {text}");
    assert!(text.contains(r#"request_id="req-2""#), "둘째 요청 span: {text}");
    assert!(text.contains("request failed"), "실패 로그: {text}");
    assert!(text.contains("upstream_timeout"), "실패 이유 필드: {text}");
    assert!(text.contains("request completed"), "성공 로그: {text}");

    println!("✅ span 전파와 메트릭 집계 확인 완료");
}
