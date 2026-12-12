// 정답: 요청 메트릭과 로그 수준, 이메일 마스킹을 구현하세요.
//
// 운영 가시성의 기본은 "요청 수·오류 수·지연"을 정확히 세고,
// 로그에 민감 정보를 남기지 않는 것입니다.
//
// 아래 TODO 를 채우면 자가 채점이 통과합니다. 채점 구역은 바꾸지 마세요.
//
// 1. Metrics::record(duration_ms, status)
//    - requests 를 1 증가
//    - status 가 500 이상이면 errors 를 1 증가
//    - duration_ms 가 500 이상이면 slow 를 1 증가
//    - total_ms 에 duration_ms 를 더하고, max_ms 를 최댓값으로 갱신
// 2. Metrics::snapshot 은 (requests, errors, slow, total_ms, max_ms) 를 돌려줍니다.
// 3. level_for(status)
//    - 500 이상 → LogLevel::Error
//    - 400 이상 500 미만 → LogLevel::Warn
//    - 그 외 → LogLevel::Info
// 4. redact_email(value)
//    - "@" 가 없거나 local part 가 비어 있으면 "***"
//    - local part 의 첫 글자만 남기고 "***" 로 바꾼 뒤 "@도메인" 을 붙입니다.
//    - 예: "seoyeon@example.com" → "s***@example.com"
//    - 예: "김서연@example.com" → "김***@example.com" (문자 단위로 처리)

use std::sync::atomic::{AtomicU64, Ordering};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum LogLevel {
    Info,
    Warn,
    Error,
}

impl LogLevel {
    fn as_str(self) -> &'static str {
        match self {
            LogLevel::Info => "INFO",
            LogLevel::Warn => "WARN",
            LogLevel::Error => "ERROR",
        }
    }
}

#[derive(Default)]
struct Metrics {
    requests: AtomicU64,
    errors: AtomicU64,
    slow: AtomicU64,
    total_ms: AtomicU64,
    max_ms: AtomicU64,
}

impl Metrics {
    fn record(&self, duration_ms: u64, status: u16) {
        self.requests.fetch_add(1, Ordering::Relaxed);
        if status >= 500 {
            self.errors.fetch_add(1, Ordering::Relaxed);
        }
        if duration_ms >= 500 {
            self.slow.fetch_add(1, Ordering::Relaxed);
        }
        self.total_ms.fetch_add(duration_ms, Ordering::Relaxed);
        self.max_ms.fetch_max(duration_ms, Ordering::Relaxed);
    }

    fn snapshot(&self) -> (u64, u64, u64, u64, u64) {
        (
            self.requests.load(Ordering::Relaxed),
            self.errors.load(Ordering::Relaxed),
            self.slow.load(Ordering::Relaxed),
            self.total_ms.load(Ordering::Relaxed),
            self.max_ms.load(Ordering::Relaxed),
        )
    }
}

fn level_for(status: u16) -> LogLevel {
    if status >= 500 {
        LogLevel::Error
    } else if status >= 400 {
        LogLevel::Warn
    } else {
        LogLevel::Info
    }
}

fn redact_email(value: &str) -> String {
    let Some((local, domain)) = value.split_once('@') else {
        return String::from("***");
    };

    let Some(first) = local.chars().next() else {
        return String::from("***");
    };

    format!("{first}***@{domain}")
}

fn main() {
    // ---- 자가 채점
    let metrics = Metrics::default();
    for (duration_ms, status) in [(12, 200), (30, 404), (800, 500), (250, 503)] {
        metrics.record(duration_ms, status);
    }

    let (requests, errors, slow, total_ms, max_ms) = metrics.snapshot();
    assert_eq!(requests, 4, "requests 는 모든 요청을 셉니다");
    assert_eq!(errors, 2, "errors 는 5xx 만 셉니다");
    assert_eq!(slow, 1, "slow 는 500ms 이상만 셉니다");
    assert_eq!(total_ms, 1_092, "total_ms 합계");
    assert_eq!(max_ms, 800, "max_ms 최댓값");

    // 상태 코드별 로그 수준
    assert_eq!(level_for(200), LogLevel::Info, "2xx");
    assert_eq!(level_for(302), LogLevel::Info, "3xx");
    assert_eq!(level_for(404), LogLevel::Warn, "4xx");
    assert_eq!(level_for(499), LogLevel::Warn, "4xx 경계");
    assert_eq!(level_for(500), LogLevel::Error, "5xx 경계");
    assert_eq!(level_for(503), LogLevel::Error, "5xx");
    assert_eq!(LogLevel::Error.as_str(), "ERROR", "로그 문자열");

    // 이메일 마스킹
    assert_eq!(redact_email("seoyeon@example.com"), "s***@example.com", "ASCII local");
    assert_eq!(redact_email("a@b.com"), "a***@b.com", "한 글자 local");
    assert_eq!(redact_email("김서연@example.com"), "김***@example.com", "유니코드 local");
    assert_eq!(redact_email("no-at-sign"), "***", "@ 없는 값");
    assert_eq!(redact_email("@example.com"), "***", "빈 local part");
    assert_eq!(redact_email(""), "***", "빈 문자열");

    println!("✅ 모든 테스트 통과!");
}
