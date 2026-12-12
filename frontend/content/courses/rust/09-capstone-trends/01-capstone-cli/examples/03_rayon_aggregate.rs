// rayon 으로 로그 집계 병렬화: map → fold → reduce
// 입력이 충분히 클 때만 이득이 있습니다. 작은 입력에서는 순차가 더 빠를 수 있습니다.

use rayon::prelude::*;
use std::time::Instant;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
struct Totals {
    lines: u64,
    errors: u64,
    duration_ms: u64,
    max_duration_ms: u64,
}

impl Totals {
    fn add_line(&mut self, is_error: bool, duration_ms: u64) {
        self.lines += 1;
        if is_error {
            self.errors += 1;
        }
        self.duration_ms += duration_ms;
        self.max_duration_ms = self.max_duration_ms.max(duration_ms);
    }

    fn merge(self, other: Totals) -> Totals {
        Totals {
            lines: self.lines + other.lines,
            errors: self.errors + other.errors,
            duration_ms: self.duration_ms + other.duration_ms,
            max_duration_ms: self.max_duration_ms.max(other.max_duration_ms),
        }
    }
}

// 형식: "ts LEVEL service duration message"
fn parse(line: &str) -> Option<(bool, u64)> {
    let mut parts = line.split_whitespace();
    let _timestamp = parts.next()?;
    let level = parts.next()?;
    let _service = parts.next()?;
    let duration = parts.next()?.parse::<u64>().ok()?;
    parts.next()?;
    Some((level == "ERROR", duration))
}

fn main() {
    // 1) 결정적인 로그 50,000줄을 만듭니다.
    let levels = ["INFO", "INFO", "INFO", "INFO", "WARN", "ERROR"];
    let services = ["gateway", "checkout", "payments", "shipping"];
    let lines: Vec<String> = (0..50_000)
        .map(|index| {
            let level = levels[index % levels.len()];
            let service = services[index % services.len()];
            let duration = (index as u64 * 37) % 2_500;
            format!("2026-12-13T10:00:00Z {level} {service} {duration} event id={index}")
        })
        .collect();

    // 2) 순차 집계
    let start = Instant::now();
    let sequential = lines.iter().fold(Totals::default(), |mut totals, line| {
        if let Some((is_error, duration)) = parse(line) {
            totals.add_line(is_error, duration);
        }
        totals
    });
    let sequential_time = start.elapsed();

    // 3) 병렬 집계: 청크마다 지역 Totals 를 만들고 merge 합니다.
    let start = Instant::now();
    let parallel = lines
        .par_iter()
        .fold(Totals::default, |mut totals, line| {
            if let Some((is_error, duration)) = parse(line) {
                totals.add_line(is_error, duration);
            }
            totals
        })
        .reduce(Totals::default, Totals::merge);
    let parallel_time = start.elapsed();

    assert_eq!(sequential, parallel, "순차와 병렬 결과가 같아야 합니다");
    println!("1) 결과: {parallel:?}");
    println!("2) 순차: {:?}", sequential_time);
    println!("3) 병렬: {:?}", parallel_time);
    println!(
        "4) 오류율: {:.2}%",
        parallel.errors as f64 / parallel.lines as f64 * 100.0
    );

    // 5) 작은 입력에서는 병렬화 오버헤드가 더 클 수 있습니다.
    let small = &lines[..100];
    let start = Instant::now();
    let small_sequential = small.iter().filter_map(|line| parse(line)).fold(
        Totals::default(),
        |mut totals, (is_error, duration)| {
            totals.add_line(is_error, duration);
            totals
        },
    );
    let small_time = start.elapsed();
    println!(
        "5) 100줄 순차: {:?}, lines={}",
        small_time, small_sequential.lines
    );
}
