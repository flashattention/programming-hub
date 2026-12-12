// fold + reduce 로 병렬 그룹 집계를 만들고, max_by_key 로 최댓값을 찾습니다.
// 실행: rustc --edition 2024 examples/02_reduce_group.rs && ./02_reduce_group

use rayon::prelude::*;
use std::collections::HashMap;

#[derive(Debug, Clone)]
struct Order {
    id: u32,
    category: &'static str,
    amount: u64,
}

fn main() {
    let orders: Vec<Order> = (0..10_000u32)
        .map(|id| {
            let categories = ["전자", "생활", "식품", "의류"];
            Order {
                id,
                category: categories[(id as usize) % categories.len()],
                amount: (id as u64 % 100 + 1) * 1_000,
            }
        })
        .collect();

    // 1) fold: 스레드(정확히는 작업 단위)마다 지역 HashMap 을 만듭니다.
    //    reduce: 지역 맵들을 하나로 합칩니다. 두 연산 모두 결합 법칙이 성립해야 합니다.
    let totals: HashMap<&str, u64> = orders
        .par_iter()
        .fold(HashMap::new, |mut local, order| {
            *local.entry(order.category).or_insert(0) += order.amount;
            local
        })
        .reduce(HashMap::new, |mut left, right| {
            for (category, amount) in right {
                *left.entry(category).or_insert(0) += amount;
            }
            left
        });

    let mut rows: Vec<(&str, u64)> = totals.into_iter().collect();
    rows.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
    println!("1) 카테고리별 매출 = {rows:?}");
    let total: u64 = rows.iter().map(|(_, v)| v).sum();
    println!("   전체 매출 = {total}");

    // 2) max_by_key: 가장 큰 주문 하나를 찾습니다.
    let biggest = orders.par_iter().max_by_key(|order| order.amount);
    println!("2) 최대 주문 = {:?}", biggest.map(|o| (o.id, o.amount)));

    // 3) filter + count: 임계값을 넘는 주문 수.
    let over = orders.par_iter().filter(|o| o.amount >= 50_000).count();
    println!("3) 5만원 이상 주문 = {over}건");

    // 4) flat_map + collect: 주문 ID 를 두 개씩 만들어 병렬로 모읍니다.
    let pairs: Vec<(u32, u32)> = orders
        .par_iter()
        .take(5)
        .flat_map_iter(|o| [(o.id, 0u32), (o.id, 1u32)])
        .collect();
    println!("4) flat_map_iter 앞부분 = {pairs:?}");

    // 5) 결과를 두 번 계산해 결정적인지 확인합니다. 정렬된 Vec 로 비교하면 안전합니다.
    let first: Vec<(String, u64)> = totals_rows(&orders);
    let second: Vec<(String, u64)> = totals_rows(&orders);
    println!("5) 두 번 계산 결과 동일 = {}", first == second);
}

fn totals_rows(orders: &[Order]) -> Vec<(String, u64)> {
    let totals: HashMap<&str, u64> = orders
        .par_iter()
        .fold(HashMap::new, |mut local, order| {
            *local.entry(order.category).or_insert(0) += order.amount;
            local
        })
        .reduce(HashMap::new, |mut left, right| {
            for (category, amount) in right {
                *left.entry(category).or_insert(0) += amount;
            }
            left
        });
    let mut rows: Vec<(String, u64)> = totals.into_iter().map(|(k, v)| (k.to_string(), v)).collect();
    rows.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(&b.0)));
    rows
}
