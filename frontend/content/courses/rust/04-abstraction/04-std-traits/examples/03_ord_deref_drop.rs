// PartialEq/Eq/PartialOrd/Ord/Hash, Default, Deref, Drop
// 정렬·해시 컬렉션의 요구 조건과 드롭 순서를 확인합니다.

use std::collections::{BTreeMap, HashSet};
use std::ops::Deref;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
struct Priority(u8);

#[derive(Debug, Default)]
struct Config {
    host: String,
    port: u16,
    verbose: bool,
}

struct Meters(f64);

impl Deref for Meters {
    type Target = f64;

    fn deref(&self) -> &Self::Target {
        &self.0
    }
}

struct Guard(&'static str);

impl Drop for Guard {
    fn drop(&mut self) {
        println!("  drop: {}", self.0);
    }
}

fn main() {
    // 1) Ord 로 정렬
    let mut values = vec![Priority(3), Priority(1), Priority(2), Priority(1)];
    values.sort();
    println!("1) sort = {values:?}");

    // 2) Hash + Eq 로 중복 제거
    let set: HashSet<Priority> = values.iter().copied().collect();
    println!("2) HashSet = {set:?}");

    // 3) BTreeMap 은 Ord 로 정렬 순회
    let mut tasks = BTreeMap::new();
    tasks.insert(Priority(2), "배포");
    tasks.insert(Priority(1), "테스트");
    tasks.insert(Priority(3), "문서");
    println!("3) BTreeMap = {tasks:?}");

    // 4) Default 와 구조체 갱신
    let config = Config::default();
    let custom = Config { port: 8080, verbose: true, ..Config::default() };
    println!("4) default = {config:?}");
    println!("   custom = {custom:?}");

    // 5) Deref: 뉴타입이 내부 타입 메서드를 씁니다.
    let distance = Meters(12.5);
    println!("5) *distance = {}", *distance);
    println!("   distance.abs() = {}", distance.abs());
    println!("   distance.round() = {}", distance.round());

    // 6) Drop 순서: 스코프를 벗어날 때 역순
    println!("6) drop 순서:");
    {
        let _outer = Guard("outer");
        {
            let _inner = Guard("inner");
        }
    }

    // 7) Vec 의 원소는 앞에서부터 드롭됩니다.
    println!("7) Vec drop:");
    let guards = vec![Guard("first"), Guard("second")];
    drop(guards);
}
