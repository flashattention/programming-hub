// rayon 의 par_iter: 컬렉션을 병렬로 순회하고 결과를 순서대로 모읍니다.
// 실행: rustc --edition 2024 examples/01_par_iter.rs && ./01_par_iter

use rayon::prelude::*;

fn main() {
    // 1) 병렬 합계. 인덱스 기반 컬렉션은 작업을 자동으로 나눕니다.
    let values: Vec<u64> = (1..=1_000_000).collect();
    let sum: u64 = values.par_iter().sum();
    let expected = 1_000_000u64 * 1_000_001 / 2;
    println!("1) par_iter 합계 = {sum}, 기대값 = {expected}, 일치 = {}", sum == expected);

    // 2) filter 는 인덱스 기반 반복자가 아니므로 collect 순서를 보장하지 않습니다.
    //    결과를 정렬해 결정적으로 만든 뒤 앞 5개를 봅니다.
    let mut even_squares: Vec<u64> = values
        .par_iter()
        .filter(|v| *v % 2 == 0)
        .map(|v| v * v)
        .collect();
    even_squares.sort_unstable();
    let squares = &even_squares[..5];
    println!("2) 짝수 제곱 앞 5개 = {squares:?}");

    // 3) into_par_iter 는 소유권을 이동해 병렬로 소비합니다.
    let owned: Vec<u64> = (1..=10).collect();
    let doubled: Vec<u64> = owned.into_par_iter().map(|v| v * 2).collect();
    println!("3) into_par_iter 두 배 = {doubled:?}");

    // 4) reduce 로 결합합니다. 결합 법칙이 성립하는 연산이어야 합니다.
    let max = values.par_iter().copied().reduce(|| 0, |a, b| a.max(b));
    println!("4) reduce 최댓값 = {max}");

    // 5) par_sort_unstable: 큰 배열의 정렬도 병렬로.
    let mut numbers: Vec<i64> = (0..20).rev().map(|v| if v % 3 == 0 { -v } else { v }).collect();
    numbers.par_sort_unstable();
    println!("5) par_sort_unstable = {numbers:?}");

    // 6) par_bridge 는 일반 이터레이터를 병렬로 넘깁니다. 순서는 보장되지 않습니다.
    let from_range: Vec<u64> = (1..=20u64)
        .filter(|v| v % 2 == 0)
        .par_bridge()
        .map(|v| v * 10)
        .collect();
    let mut sorted = from_range;
    sorted.sort();
    println!("6) par_bridge 결과(정렬) = {sorted:?}");
}
