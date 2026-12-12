// 로그 분석 파이프라인: 파싱 → 집계 → 요약
// 형식: "2026-12-13T10:00:00Z INFO checkout 42 order_created id=1001"
//       타임스탬프 레벨 서비스 지연(ms) 메시지...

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
        return None; // 메시지가 없는 줄은 잘린 로그로 간주합니다.
    }
    Some(Entry {
        level,
        service,
        duration_ms,
    })
}

#[derive(Debug, Default)]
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
    fn add(&mut self, entry: Entry<'_>) {
        self.total += 1;
        match entry.level {
            Level::Info => self.info += 1,
            Level::Warn => self.warn += 1,
            Level::Error => {
                self.error += 1;
                *self
                    .errors_by_service
                    .entry(entry.service.to_string())
                    .or_insert(0) += 1;
            }
        }
        self.total_duration_ms += u64::from(entry.duration_ms);
        self.max_duration_ms = self.max_duration_ms.max(entry.duration_ms);
    }

    fn error_rate(&self) -> f64 {
        if self.total == 0 {
            0.0
        } else {
            self.error as f64 / self.total as f64
        }
    }

    fn top_error_service(&self) -> Option<(&str, usize)> {
        self.errors_by_service
            .iter()
            .max_by(|a, b| a.1.cmp(b.1).then_with(|| b.0.cmp(a.0)))
            .map(|(name, count)| (name.as_str(), *count))
    }
}

fn p95(entries: &mut [Entry<'_>]) -> u32 {
    if entries.is_empty() {
        return 0;
    }
    entries.sort_unstable_by_key(|entry| entry.duration_ms);
    let index = ((entries.len() as f64 * 0.95).ceil() as usize).saturating_sub(1);
    entries[index].duration_ms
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
    let mut entries = Vec::new();
    let mut skipped = 0;
    for line in SAMPLE.lines() {
        match parse_line(line) {
            Some(entry) => entries.push(entry),
            None => skipped += 1,
        }
    }

    let mut summary = Summary::default();
    for entry in &entries {
        summary.add(*entry);
    }

    println!("1) 파싱: {}줄 성공, {}줄 건너뜀", entries.len(), skipped);
    println!(
        "2) 레벨: INFO={}, WARN={}, ERROR={} (오류율 {:.1}%)",
        summary.info,
        summary.warn,
        summary.error,
        summary.error_rate() * 100.0
    );
    println!(
        "3) 지연: 합계={}ms, 최대={}ms, p95={}ms",
        summary.total_duration_ms,
        summary.max_duration_ms,
        p95(&mut entries)
    );
    println!(
        "4) 오류가 가장 많은 서비스: {:?}",
        summary.top_error_service()
    );
    println!("5) 서비스별 오류: {:?}", summary.errors_by_service);

    // 6) 빈 입력도 안전하게 처리합니다.
    let empty = Summary::default();
    println!(
        "6) 빈 입력: total={}, error_rate={:.1}, top={:?}",
        empty.total,
        empty.error_rate(),
        empty.top_error_service()
    );
}
