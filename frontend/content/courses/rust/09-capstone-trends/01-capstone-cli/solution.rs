// 정답: 로그 분석 CLI 의 핵심 로직 완성하기

use std::collections::BTreeMap;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Level {
    Info,
    Warn,
    Error,
}

#[derive(Debug, Clone, Copy)]
struct Entry<'a> {
    level: Level,
    service: &'a str,
    duration_ms: u32,
}

fn parse_line(line: &str) -> Option<Entry<'_>> {
    let mut parts = line.split_whitespace();
    let _timestamp = parts.next()?;
    let level = match parts.next()? {
        "INFO" => Level::Info,
        "WARN" => Level::Warn,
        "ERROR" => Level::Error,
        _ => return None,
    };
    let service = parts.next()?;
    let duration_ms = parts.next()?.parse().ok()?;
    if parts.next().is_none() {
        return None;
    }
    Some(Entry {
        level,
        service,
        duration_ms,
    })
}

#[derive(Debug, Default, PartialEq)]
struct Summary {
    total: usize,
    info: usize,
    warn: usize,
    error: usize,
    total_duration_ms: u64,
    max_duration_ms: u32,
    errors_by_service: BTreeMap<String, usize>,
}

impl Summary {
    fn error_rate(&self) -> f64 {
        if self.total == 0 {
            0.0
        } else {
            self.error as f64 / self.total as f64
        }
    }
}

fn summarize(input: &str) -> Summary {
    let mut summary = Summary::default();
    for line in input.lines() {
        let Some(entry) = parse_line(line) else {
            continue;
        };
        summary.total += 1;
        match entry.level {
            Level::Info => summary.info += 1,
            Level::Warn => summary.warn += 1,
            Level::Error => {
                summary.error += 1;
                *summary
                    .errors_by_service
                    .entry(entry.service.to_string())
                    .or_insert(0) += 1;
            }
        }
        summary.total_duration_ms += u64::from(entry.duration_ms);
        summary.max_duration_ms = summary.max_duration_ms.max(entry.duration_ms);
    }
    summary
}

fn p95(entries: &mut [Entry<'_>]) -> u32 {
    if entries.is_empty() {
        return 0;
    }
    entries.sort_unstable_by_key(|entry| entry.duration_ms);
    let index = ((entries.len() as f64 * 0.95).ceil() as usize).saturating_sub(1);
    entries[index].duration_ms
}

fn top_error_service(summary: &Summary) -> Option<(&str, usize)> {
    summary
        .errors_by_service
        .iter()
        .max_by(|a, b| a.1.cmp(b.1).then_with(|| b.0.cmp(a.0)))
        .map(|(name, count)| (name.as_str(), *count))
}

const SAMPLE: &str = "\
2026-12-13T10:00:00Z INFO gateway 12 request_started path=/orders
2026-12-13T10:00:01Z INFO checkout 42 order_created id=1001
2026-12-13T10:00:02Z WARN inventory 350 stock_low sku=SKU-9
2026-12-13T10:00:03Z ERROR payments 1200 pg_timeout pg=acme
2026-12-13T10:00:04Z INFO checkout 38 order_created id=1002
2026-12-13T10:00:05Z ERROR payments 900 pg_declined code=51
2026-12-13T10:00:06Z ERROR shipping 2100 carrier_timeout carrier=fast
2026-12-13T10:00:07Z INFO gateway 15 request_finished status=200
2026-12-13T10:00:08Z broken line without fields
2026-12-13T10:00:09Z DEBUG checkout 5 ignored_level
";

fn main() {
    // ---- 자가 채점
    let entry = parse_line("2026-12-13T10:00:01Z INFO checkout 42 order_created id=1001")
        .expect("유효한 줄은 파싱되어야 합니다");
    assert_eq!(entry.level, Level::Info, "parse: 레벨");
    assert_eq!(entry.service, "checkout", "parse: 서비스");
    assert_eq!(entry.duration_ms, 42, "parse: 지연");
    assert!(
        parse_line("2026-12-13T10:00:09Z DEBUG checkout 5 ignored").is_none(),
        "parse: DEBUG 는 허용하지 않습니다"
    );
    assert!(
        parse_line("2026-12-13T10:00:01Z INFO checkout 42").is_none(),
        "parse: 메시지가 없으면 거부"
    );
    assert!(
        parse_line("2026-12-13T10:00:01Z INFO checkout fast msg").is_none(),
        "parse: 지연이 숫자가 아니면 거부"
    );

    let summary = summarize(SAMPLE);
    assert_eq!(summary.total, 8, "summarize: 유효한 줄 8개");
    assert_eq!(summary.info, 4, "summarize: INFO");
    assert_eq!(summary.warn, 1, "summarize: WARN");
    assert_eq!(summary.error, 3, "summarize: ERROR");
    assert_eq!(summary.total_duration_ms, 4_657, "summarize: 지연 합계");
    assert_eq!(summary.max_duration_ms, 2_100, "summarize: 최대 지연");
    assert_eq!(
        summary.errors_by_service.get("payments"),
        Some(&2),
        "summarize: payments 오류 2건"
    );
    assert_eq!(
        summary.errors_by_service.get("shipping"),
        Some(&1),
        "summarize: shipping 오류 1건"
    );
    assert!(
        (summary.error_rate() - 0.375).abs() < 1e-9,
        "summarize: 오류율 3/8"
    );

    let empty = summarize("잘못된 줄\n또 잘못된 줄\n");
    assert_eq!(empty, Summary::default(), "summarize: 유효한 줄이 없으면 기본값");

    let mut durations = [
        Entry {
            level: Level::Info,
            service: "a",
            duration_ms: 40,
        },
        Entry {
            level: Level::Info,
            service: "a",
            duration_ms: 10,
        },
        Entry {
            level: Level::Info,
            service: "a",
            duration_ms: 30,
        },
        Entry {
            level: Level::Info,
            service: "a",
            duration_ms: 20,
        },
    ];
    assert_eq!(p95(&mut durations), 40, "p95: 4개 중 최댓값");
    let mut single = [Entry {
        level: Level::Warn,
        service: "a",
        duration_ms: 7,
    }];
    assert_eq!(p95(&mut single), 7, "p95: 한 개");
    assert_eq!(p95(&mut []), 0, "p95: 빈 입력");

    assert_eq!(
        top_error_service(&summary),
        Some(("payments", 2)),
        "top_error_service: 최빈 서비스"
    );

    let mut tie = Summary::default();
    tie.errors_by_service.insert("beta".into(), 1);
    tie.errors_by_service.insert("alpha".into(), 1);
    assert_eq!(
        top_error_service(&tie),
        Some(("alpha", 1)),
        "top_error_service: 동률이면 사전순"
    );
    assert_eq!(
        top_error_service(&Summary::default()),
        None,
        "top_error_service: 오류가 없으면 None"
    );

    println!("✅ 모든 테스트 통과!");
}
