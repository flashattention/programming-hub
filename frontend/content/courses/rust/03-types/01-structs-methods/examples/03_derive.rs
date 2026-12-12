// derive 가 만들어 주는 구현: Debug, Clone, PartialEq, Eq, Ord, Hash, Default
// 파생된 구현이 실제로 어떤 비교·해시·기본값을 만드는지 확인합니다.

use std::collections::{BTreeSet, HashSet};
use std::mem::{align_of, size_of};

// String 을 감싼 뉴타입. 모든 필드가 트레이트를 만족하므로 전부 derive 할 수 있습니다.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
struct Sku(String);

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
enum Priority {
    Low,
    #[default]
    Normal,
    High,
}

#[derive(Debug, Clone, Default)]
struct Ticket {
    id: u64,
    title: String,
    priority: Priority,
}

fn main() {
    // 1) Clone 과 PartialEq
    let a = Sku(String::from("KB-01"));
    let b = a.clone();
    println!("1) {:?} == {:?} ? {}", a, b, a == b);

    // 2) Hash: 같은 값은 같은 해시이므로 HashSet 에서 하나만 남습니다.
    let mut set = HashSet::new();
    set.insert(a.clone());
    set.insert(b.clone());
    println!("2) HashSet 크기 {} (같은 SKU 두 번 삽입)", set.len());

    // 3) Ord: String 의 사전 순서를 그대로 따릅니다.
    let sorted: BTreeSet<Sku> = BTreeSet::from([Sku("MS-02".into()), Sku("KB-01".into())]);
    println!("3) 정렬된 SKU: {:?}", sorted);

    // 4) 구조체의 Ord 는 필드 선언 순서대로 비교합니다.
    let mut tickets = vec![
        Ticket { id: 2, title: String::from("결제 지연"), priority: Priority::High },
        Ticket { id: 1, title: String::from("오타 수정"), priority: Priority::Low },
        Ticket { id: 3, title: String::from("재고 확인"), priority: Priority::High },
    ];
    tickets.sort_by_key(|t| (t.priority, t.id));
    let ids: Vec<u64> = tickets.iter().map(|t| t.id).collect();
    println!("4) 우선순위·번호 순서: {ids:?}");

    // 5) Default: 모든 필드의 기본값으로 만듭니다.
    let blank = Ticket::default();
    println!("5) 기본 티켓: id={}, priority={:?}, title={:?}", blank.id, blank.priority, blank.title);

    // 6) 크기와 정렬. 필드 순서를 바꾸면 패딩이 달라질 수 있습니다.
    println!(
        "6) Sku={}B align={} / Ticket={}B align={} / Priority={}B",
        size_of::<Sku>(),
        align_of::<Sku>(),
        size_of::<Ticket>(),
        align_of::<Ticket>(),
        size_of::<Priority>()
    );

    // 7) derive Debug 의 {:#?} 는 여러 줄로 보기 좋게 출력합니다.
    println!("7) {:#?}", tickets[0]);
}
