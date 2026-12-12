// 정답: 주문 로그 집계 — 컬렉션 선택과 entry API
//
// 아래 여섯 함수를 완성하세요. 지금은 빈 값이나 복사본을 돌려주어 채점에서 실패합니다.
// 함수 시그니처는 바꾸지 마세요. 표준 라이브러리만 사용합니다.
//
// 1. tally(orders) -> HashMap<String, u64>
//    상품별 판매 수량 합계. entry API 로 키당 해시 조회를 한 번만 하세요.
// 2. revenue_report(orders) -> Vec<(String, u64)>
//    상품별 매출(qty × unit_price) 합계를 매출 내림차순으로. 매출이 같으면 상품명 오름차순.
// 3. dedupe(ids) -> Vec<String>
//    중복을 제거하되 첫 등장 순서를 유지합니다. HashSet 으로 이미 본 값을 기억하세요.
// 4. merge(base, delta) -> BTreeMap<String, u32>
//    두 재고표를 키별로 더합니다. 합이 0 인 키는 결과에서 뺍니다.
// 5. range_total(stock, from, to) -> u32
//    BTreeMap 의 범위 조회로 from 이상 to 미만 키의 값을 모두 더합니다.
// 6. peak_sessions(events) -> usize
//    Arrive 는 VecDeque 뒤에, Depart 는 앞에서 제거합니다. 동시에 대기한 최대 세션 수를 돌려줍니다.
//    빈 큐에서의 Depart 는 무시합니다.

use std::collections::{BTreeMap, HashMap, HashSet, VecDeque};

#[derive(Debug, Clone)]
struct Order {
    #[allow(dead_code)]
    id: u32,
    product: String,
    qty: u32,
    unit_price: u32,
    #[allow(dead_code)]
    date: String,
}

#[derive(Debug, Clone, Copy)]
enum Event {
    Arrive(u32),
    Depart,
}

fn tally(orders: &[Order]) -> HashMap<String, u64> {
    let mut out = HashMap::new();
    for order in orders {
        *out.entry(order.product.clone()).or_insert(0) += order.qty as u64;
    }
    out
}

fn revenue_report(orders: &[Order]) -> Vec<(String, u64)> {
    let mut revenue: HashMap<&str, u64> = HashMap::new();
    for order in orders {
        let amount = order.qty as u64 * order.unit_price as u64;
        *revenue.entry(order.product.as_str()).or_insert(0) += amount;
    }
    let mut rows: Vec<(String, u64)> = revenue
        .into_iter()
        .map(|(product, amount)| (product.to_string(), amount))
        .collect();
    rows.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
    rows
}

fn dedupe(ids: &[String]) -> Vec<String> {
    let mut seen = HashSet::new();
    let mut out = Vec::new();
    for id in ids {
        if seen.insert(id.as_str()) {
            out.push(id.clone());
        }
    }
    out
}

fn merge(base: &BTreeMap<String, u32>, delta: &BTreeMap<String, u32>) -> BTreeMap<String, u32> {
    let mut out = base.clone();
    for (key, value) in delta {
        *out.entry(key.clone()).or_insert(0) += value;
    }
    out.retain(|_, value| *value > 0);
    out
}

fn range_total(stock: &BTreeMap<String, u32>, from: &str, to: &str) -> u32 {
    use std::ops::Bound::{Excluded, Included};
    stock
        .range::<str, _>((Included(from), Excluded(to)))
        .map(|(_, value)| *value)
        .sum()
}

fn peak_sessions(events: &[Event]) -> usize {
    let mut queue = VecDeque::new();
    let mut peak = 0;
    for event in events {
        match event {
            Event::Arrive(id) => queue.push_back(*id),
            Event::Depart => {
                queue.pop_front();
            }
        }
        peak = peak.max(queue.len());
    }
    peak
}

fn orders() -> Vec<Order> {
    let rows = [
        (1, "노트북", 2, 1_500_000u32, "2026-12-01"),
        (2, "마우스", 3, 30_000, "2026-12-01"),
        (3, "노트북", 1, 1_500_000, "2026-12-02"),
        (4, "키보드", 3, 50_000, "2026-12-02"),
        (5, "마우스", 2, 30_000, "2026-12-03"),
        (6, "허브", 5, 20_000, "2026-12-03"),
    ];
    rows.into_iter()
        .map(|(id, product, qty, unit_price, date)| Order {
            id,
            product: product.to_string(),
            qty,
            unit_price,
            date: date.to_string(),
        })
        .collect()
}

fn main() {
    // ---- 자가 채점
    let orders = orders();

    // 1. tally
    let t = tally(&orders);
    assert_eq!(t.get("노트북"), Some(&3), "tally: 노트북 판매 수량은 2 + 1 = 3 입니다");
    assert_eq!(t.get("마우스"), Some(&5), "tally: 마우스 판매 수량은 3 + 2 = 5 입니다");
    assert_eq!(t.get("키보드"), Some(&3), "tally: 키보드 판매 수량이 틀렸습니다");
    assert_eq!(t.get("허브"), Some(&5), "tally: 허브 판매 수량이 틀렸습니다");
    assert_eq!(t.len(), 4, "tally: 상품 종류는 4개여야 합니다");
    assert!(tally(&[]).is_empty(), "tally: 주문이 없으면 빈 HashMap 이어야 합니다");

    // 2. revenue_report
    let report = revenue_report(&orders);
    let expected = vec![
        ("노트북".to_string(), 4_500_000u64),
        ("마우스".to_string(), 150_000),
        ("키보드".to_string(), 150_000),
        ("허브".to_string(), 100_000),
    ];
    assert_eq!(report, expected, "revenue_report: 매출 내림차순, 동률이면 상품명 오름차순이어야 합니다");
    assert!(revenue_report(&[]).is_empty(), "revenue_report: 주문이 없으면 빈 Vec");

    // 3. dedupe
    let ids: Vec<String> = ["A-1", "B-2", "A-1", "C-3", "B-2", "D-4"]
        .iter().map(|s| s.to_string()).collect();
    assert_eq!(dedupe(&ids), vec!["A-1", "B-2", "C-3", "D-4"], "dedupe: 첫 등장 순서를 유지하세요");
    assert!(dedupe(&[]).is_empty(), "dedupe: 빈 입력은 빈 Vec");

    // 4. merge
    let base: BTreeMap<String, u32> = [("A", 3), ("B", 0), ("C", 5)]
        .into_iter().map(|(k, v)| (k.to_string(), v)).collect();
    let delta: BTreeMap<String, u32> = [("A", 2), ("B", 4), ("D", 1)]
        .into_iter().map(|(k, v)| (k.to_string(), v)).collect();
    let merged = merge(&base, &delta);
    assert_eq!(merged.get("A"), Some(&5), "merge: 같은 키는 더해야 합니다");
    assert_eq!(merged.get("B"), Some(&4), "merge: 0 + 4 는 4 입니다");
    assert_eq!(merged.get("C"), Some(&5), "merge: 한쪽에만 있는 키도 남아야 합니다");
    assert_eq!(merged.get("D"), Some(&1), "merge: delta 에만 있는 키도 포함합니다");
    assert_eq!(merged.len(), 4, "merge: 결과 키 개수가 틀렸습니다");
    let zero = merge(
        &[("Z".to_string(), 0)].into_iter().collect(),
        &BTreeMap::new(),
    );
    assert!(zero.is_empty(), "merge: 합이 0 인 키는 결과에서 빼야 합니다");

    // 5. range_total
    let stock: BTreeMap<String, u32> = [("A", 1), ("B", 2), ("C", 3), ("D", 4)]
        .into_iter().map(|(k, v)| (k.to_string(), v)).collect();
    assert_eq!(range_total(&stock, "B", "D"), 5, "range_total: [B, D) 는 B + C = 5");
    assert_eq!(range_total(&stock, "A", "A"), 0, "range_total: 빈 범위는 0");
    assert_eq!(range_total(&stock, "C", "Z"), 7, "range_total: C + D = 7");
    assert_eq!(range_total(&stock, "E", "Z"), 0, "range_total: 범위 밖이면 0");

    // 6. peak_sessions
    use Event::{Arrive, Depart};
    let events = [
        Depart, Arrive(1), Arrive(2), Depart, Arrive(3),
        Arrive(4), Depart, Depart, Depart,
    ];
    assert_eq!(peak_sessions(&events), 3, "peak_sessions: 최대 동시 세션은 3 입니다");
    assert_eq!(peak_sessions(&[]), 0, "peak_sessions: 이벤트가 없으면 0");
    assert_eq!(
        peak_sessions(&[Arrive(1), Depart, Depart, Depart]),
        1,
        "peak_sessions: 빈 큐에서의 Depart 는 무시해야 합니다"
    );

    println!("✅ 모든 테스트 통과!");
}
