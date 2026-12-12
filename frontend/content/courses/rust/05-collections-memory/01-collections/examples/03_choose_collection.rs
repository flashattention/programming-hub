// 컬렉션 선택 연습: 대기열은 VecDeque, 구간 집계는 BTreeMap, 중복 확인은 HashSet.
// 실행: rustc --edition 2024 examples/03_choose_collection.rs && ./03_choose_collection

use std::collections::{BTreeMap, HashSet, VecDeque};

#[derive(Debug, Clone, Copy)]
enum Event {
    Arrive(u32), // 세션 ID
    Depart,
}

fn main() {
    // 1) 세션 대기열: 도착은 뒤, 처리는 앞. VecDeque 의 양끝 연산은 O(1) 입니다.
    let events = [
        Event::Arrive(1), Event::Arrive(2), Event::Depart,
        Event::Arrive(3), Event::Arrive(4), Event::Depart, Event::Depart,
    ];
    let mut queue: VecDeque<u32> = VecDeque::new();
    let mut peak = 0;
    for event in events {
        match event {
            Event::Arrive(id) => queue.push_back(id),
            Event::Depart => {
                // 빈 대기열에서 빼려 하면 None. 실제 서비스에서도 이 경우를 먼저 처리합니다.
                if let Some(done) = queue.pop_front() {
                    println!("   세션 {done} 종료");
                }
            }
        }
        peak = peak.max(queue.len());
    }
    println!("1) 남은 세션={:?}, 최대 동시 세션={peak}", queue);

    // 2) BTreeMap 으로 가격대별 상품 수를 구간 집계합니다. 키가 정렬되어 있어 출력이 안정적입니다.
    let products = [
        ("노트북", 1_500_000u32), ("마우스", 30_000), ("키보드", 50_000),
        ("모니터", 320_000), ("허브", 20_000), ("의자", 180_000),
    ];
    let mut buckets: BTreeMap<u32, u32> = BTreeMap::new();
    for (_, price) in products {
        let bucket = price / 100_000 * 100_000; // 10만원 단위
        *buckets.entry(bucket).or_insert(0) += 1;
    }
    println!("2) 가격대별 상품 수:");
    for (from, count) in &buckets {
        println!("   {from:>7}원 ~ {:>7}원: {count}개", from + 99_999);
    }
    let mid: u32 = buckets.range(100_000..400_000).map(|(_, c)| *c).sum();
    println!("   10만~39만원 구간 상품: {mid}개");

    // 3) HashSet 으로 중복 이벤트를 걸러냅니다. 이미 처리한 주문 ID 를 기억하는 패턴.
    let incoming = [1001, 1002, 1001, 1003, 1002, 1004];
    let mut processed = HashSet::new();
    let mut accepted = Vec::new();
    for id in incoming {
        if processed.insert(id) {
            accepted.push(id);
        } else {
            println!("3) 중복 이벤트 무시: {id}");
        }
    }
    println!("   처리할 주문: {accepted:?}");

    // 4) 작은 데이터에서 Vec 가 HashMap 보다 나은 경우:
    //    원소 8개 미만의 선형 탐색은 해시 계산보다 빠르고 메모리도 적습니다.
    //    "항상 HashMap" 이 아니라 크기와 접근 패턴을 보고 고릅니다.
    let small = vec![("A", 1), ("B", 2), ("C", 3)];
    let found = small.iter().find(|(k, _)| *k == "B").map(|(_, v)| *v);
    println!("4) 작은 목록 선형 탐색: {found:?}");
}
