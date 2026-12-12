// HashMap 의 entry API 로 한 번의 조회로 집계하고, BTreeMap·HashSet 을 비교합니다.
// 실행: rustc --edition 2024 examples/02_hashmap_entry.rs && ./02_hashmap_entry

use std::collections::{BTreeMap, HashMap, HashSet};

fn main() {
    let logs = [
        "결제 성공", "배송 조회", "결제 실패", "결제 성공", "로그인",
        "배송 조회", "결제 성공", "로그아웃", "결제 실패",
    ];

    // 1) entry API: 키가 없으면 삽입, 있으면 갱신을 한 번의 해시 조회로 처리합니다.
    //    `*map.entry(k).or_insert(0) += 1` 은 get 후 insert 하는 것보다 조회가 한 번입니다.
    let mut counts: HashMap<&str, usize> = HashMap::new();
    for line in logs {
        *counts.entry(line).or_insert(0) += 1;
    }

    // HashMap 의 반복 순서는 정해져 있지 않습니다. 출력·테스트를 결정적으로 만들려면 정렬합니다.
    let mut rows: Vec<(&str, usize)> = counts.iter().map(|(k, v)| (*k, *v)).collect();
    rows.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
    println!("1) 빈도 상위: {rows:?}");

    // 2) and_modify + or_insert_with: 기존 값 가공과 새 값 생성을 한 번에.
    let mut totals: HashMap<&str, u64> = HashMap::new();
    for (name, amount) in [("kim", 12_000), ("lee", 39_000), ("kim", 5_500)] {
        totals
            .entry(name)
            .and_modify(|sum| *sum += amount)
            .or_insert(amount as u64);
    }
    println!("2) 고객별 합계: {totals:?}");

    // 3) BTreeMap 은 키를 정렬된 상태로 유지합니다. 범위 조회가 O(log n) 에 됩니다.
    let mut daily: BTreeMap<&str, u32> = BTreeMap::new();
    for (date, amount) in [
        ("2026-12-03", 120), ("2026-12-01", 90), ("2026-12-04", 300),
        ("2026-12-02", 150), ("2026-12-05", 80),
    ] {
        *daily.entry(date).or_insert(0) += amount;
    }
    println!("3) 날짜순: {:?}", daily.iter().collect::<Vec<_>>());
    let week_total: u32 = daily.range("2026-12-02".."2026-12-05").map(|(_, v)| *v).sum();
    println!("   12-02 ~ 12-04 합계(끝 미포함): {week_total}");
    println!("   첫날={:?}, 마지막날={:?}", daily.first_key_value(), daily.last_key_value());

    // 4) HashSet: 중복 제거와 포함 여부. 순서가 필요 없을 때 가장 빠릅니다.
    let mut seen: HashSet<&str> = HashSet::new();
    let mut unique = Vec::new();
    for id in ["A-1", "B-2", "A-1", "C-3", "B-2"] {
        if seen.insert(id) {
            unique.push(id);
        }
    }
    println!("4) 중복 제거(첫 등장 순서): {unique:?}");

    let banned: HashSet<&str> = ["B-2", "Z-9"].into_iter().collect();
    let allowed: Vec<&&str> = unique.iter().filter(|id| !banned.contains(**id)).collect();
    println!("   차단 제외: {allowed:?}");

    // 5) 용량: 예상 원소 수를 알면 with_capacity 로 재할당을 줄입니다.
    let word_count = 3_000;
    let mut freq: HashMap<u32, u32> = HashMap::with_capacity(word_count);
    for i in 0..word_count as u32 {
        *freq.entry(i % 700).or_insert(0) += 1;
    }
    println!(
        "5) with_capacity(3000): len={}, capacity={} (재할당 최소화)",
        freq.len(),
        freq.capacity()
    );
}
