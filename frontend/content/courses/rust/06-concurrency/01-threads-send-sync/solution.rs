// 정답: scoped thread 로 병렬 집계하기
//
// 스택 데이터를 빌려 쓰는 thread::scope 로 아래 함수들을 완성하세요.
// 지금은 0 이나 빈 값을 돌려주어 채점에서 실패합니다.
// 함수 시그니처는 바꾸지 마세요.
//
// 1. parallel_sum(values, shards) -> u64
//    values 를 shards 개 이하의 덩어리로 나눠 각 scoped thread 가 합을 구하고 모두 더합니다.
//    빈 입력은 0. shards 가 0 이면 패닉해도 됩니다.
// 2. parallel_max(values, shards) -> Option<i64>
//    각 덩어리의 최댓값을 구해 전체 최댓값을 돌려줍니다. 빈 입력은 None.
// 3. parallel_word_count(lines, shards) -> BTreeMap<String, usize>
//    줄을 덩어리로 나눠 스레드마다 HashMap 으로 단어 빈도를 세고, 메인에서 병합해
//    키가 정렬된 BTreeMap 으로 돌려줍니다. 단어 구분은 split_whitespace 를 사용하세요.
// 4. parallel_scale(values, factor, shards) -> ()
//    values 를 제자리에서 factor 배로 만듭니다. chunks_mut 로 겹치지 않는 구간을
//    각 스레드에 넘기세요.
// 5. panic_is_contained() -> bool
//    패닉하는 스레드를 spawn 하고 join 결과가 Err 인지 돌려줍니다.
//
// 힌트: 덩어리 크기는 (len + shards - 1) / shards 또는 len.div_ceil(shards) 로 구합니다.
//       빈 슬라이스에서는 chunks 가 아무것도 만들지 않으므로 자연히 0/None 이 됩니다.

use std::collections::{BTreeMap, HashMap};
use std::thread;

fn chunk_size(len: usize, shards: usize) -> usize {
    assert!(shards > 0, "shards 는 1 이상이어야 합니다");
    if len == 0 { 1 } else { len.div_ceil(shards) }
}

fn parallel_sum(values: &[u64], shards: usize) -> u64 {
    let size = chunk_size(values.len(), shards);
    thread::scope(|scope| {
        let handles: Vec<_> = values
            .chunks(size)
            .map(|chunk| scope.spawn(move || chunk.iter().sum::<u64>()))
            .collect();
        handles.into_iter().map(|handle| handle.join().unwrap()).sum()
    })
}

fn parallel_max(values: &[i64], shards: usize) -> Option<i64> {
    let size = chunk_size(values.len(), shards);
    thread::scope(|scope| {
        let handles: Vec<_> = values
            .chunks(size)
            .map(|chunk| scope.spawn(move || chunk.iter().copied().max()))
            .collect();
        handles
            .into_iter()
            .filter_map(|handle| handle.join().unwrap())
            .max()
    })
}

fn parallel_word_count(lines: &[&str], shards: usize) -> BTreeMap<String, usize> {
    let size = chunk_size(lines.len(), shards);
    thread::scope(|scope| {
        let handles: Vec<_> = lines
            .chunks(size)
            .map(|chunk| {
                scope.spawn(move || {
                    let mut local: HashMap<String, usize> = HashMap::new();
                    for line in chunk {
                        for word in line.split_whitespace() {
                            *local.entry(word.to_string()).or_insert(0) += 1;
                        }
                    }
                    local
                })
            })
            .collect();

        let mut merged = BTreeMap::new();
        for handle in handles {
            for (word, count) in handle.join().unwrap() {
                *merged.entry(word).or_insert(0) += count;
            }
        }
        merged
    })
}

fn parallel_scale(values: &mut [u64], factor: u64, shards: usize) {
    let size = chunk_size(values.len(), shards);
    thread::scope(|scope| {
        for chunk in values.chunks_mut(size) {
            scope.spawn(move || {
                for value in chunk {
                    *value *= factor;
                }
            });
        }
    });
}

fn panic_is_contained() -> bool {
    thread::spawn(|| panic!("의도적인 패닉")).join().is_err()
}

fn main() {
    // ---- 자가 채점
    // 1. parallel_sum
    let values: Vec<u64> = (1..=1_000).collect();
    assert_eq!(parallel_sum(&values, 4), 500_500, "parallel_sum: 1..=1000 의 합은 500500 입니다");
    assert_eq!(parallel_sum(&values, 1), 500_500, "parallel_sum: shards=1 도 같은 결과여야 합니다");
    assert_eq!(parallel_sum(&values, 7), 500_500, "parallel_sum: 나누어떨어지지 않는 shards");
    assert_eq!(parallel_sum(&[], 4), 0, "parallel_sum: 빈 입력은 0");
    assert_eq!(parallel_sum(&[42], 8), 42, "parallel_sum: 원소보다 shards 가 많아도 됩니다");

    // 2. parallel_max
    assert_eq!(parallel_max(&[3, 9, 2, 7], 2), Some(9), "parallel_max: 최댓값");
    assert_eq!(parallel_max(&[-5, -2, -9], 2), Some(-2), "parallel_max: 음수 최댓값");
    assert_eq!(parallel_max(&[], 4), None, "parallel_max: 빈 입력은 None");
    assert_eq!(parallel_max(&[5], 4), Some(5), "parallel_max: 원소 하나");

    // 3. parallel_word_count
    let lines = ["red blue", "blue green", "red red", "green blue red"];
    let counts = parallel_word_count(&lines, 3);
    assert_eq!(counts.get("red"), Some(&4), "parallel_word_count: red 는 4회");
    assert_eq!(counts.get("blue"), Some(&3), "parallel_word_count: blue 는 3회");
    assert_eq!(counts.get("green"), Some(&2), "parallel_word_count: green 은 2회");
    assert_eq!(
        counts.keys().map(String::as_str).collect::<Vec<_>>(),
        vec!["blue", "green", "red"],
        "parallel_word_count: BTreeMap 은 키가 정렬되어야 합니다"
    );
    assert!(parallel_word_count(&[], 4).is_empty(), "parallel_word_count: 빈 입력");
    assert!(
        parallel_word_count(&["solo"], 8).get("solo") == Some(&1),
        "parallel_word_count: 원소보다 shards 가 많아도 됩니다"
    );

    // 4. parallel_scale
    let mut numbers: Vec<u64> = (1..=5).collect();
    parallel_scale(&mut numbers, 10, 2);
    assert_eq!(numbers, vec![10, 20, 30, 40, 50], "parallel_scale: 각 원소를 10배로");
    let mut numbers = vec![7u64];
    parallel_scale(&mut numbers, 0, 8);
    assert_eq!(numbers, vec![0], "parallel_scale: factor=0");
    let mut empty: Vec<u64> = Vec::new();
    parallel_scale(&mut empty, 3, 4);
    assert!(empty.is_empty(), "parallel_scale: 빈 슬라이스");

    // 5. panic_is_contained
    assert!(panic_is_contained(), "panic_is_contained: 패닉한 스레드의 join 은 Err 여야 합니다");

    println!("✅ 모든 테스트 통과!");
}
