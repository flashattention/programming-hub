// 정답: rayon 으로 주문 분석하기
//
// 아래 다섯 함수를 rayon 의 병렬 반복자로 완성하세요.
// 지금은 0 이나 빈 값을 돌려주어 채점에서 실패합니다.
// 함수 시그니처는 바꾸지 마세요.
//
// 1. total_revenue(orders) -> u64 : amount 의 병렬 합계.
// 2. top_categories(orders, n) -> Vec<(String, u64)>
//    카테고리별 매출을 fold + reduce 로 모으고, 매출 내림차순·이름 오름차순으로 정렬해
//    앞 n개를 돌려줍니다. n 이 0이면 빈 Vec.
// 3. count_over(orders, threshold) -> usize : amount > threshold 인 주문 수를 병렬로 셉니다.
// 4. names_upper(names) -> Vec<String> : 각 이름을 대문자로 바꾸되 원래 순서를 유지합니다.
// 5. parallel_sorted(values) -> Vec<i64> : 복사본을 par_sort_unstable 로 정렬해 돌려줍니다.
//
// 힌트: use rayon::prelude::*; 가 par_iter, fold, reduce, par_sort_unstable 을 가져옵니다.

use rayon::prelude::*;
use std::collections::HashMap;

#[derive(Debug, Clone)]
struct Order {
    #[allow(dead_code)]
    id: u32,
    category: String,
    amount: u64,
}

fn total_revenue(orders: &[Order]) -> u64 {
    orders.par_iter().map(|order| order.amount).sum()
}

fn top_categories(orders: &[Order], n: usize) -> Vec<(String, u64)> {
    let totals: HashMap<String, u64> = orders
        .par_iter()
        .fold(HashMap::new, |mut local, order| {
            *local.entry(order.category.clone()).or_insert(0) += order.amount;
            local
        })
        .reduce(HashMap::new, |mut left, right| {
            for (category, amount) in right {
                *left.entry(category).or_insert(0) += amount;
            }
            left
        });

    let mut rows: Vec<(String, u64)> = totals.into_iter().collect();
    rows.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
    rows.truncate(n);
    rows
}

fn count_over(orders: &[Order], threshold: u64) -> usize {
    orders.par_iter().filter(|order| order.amount > threshold).count()
}

fn names_upper(names: &[String]) -> Vec<String> {
    names.par_iter().map(|name| name.to_uppercase()).collect()
}

fn parallel_sorted(values: &[i64]) -> Vec<i64> {
    let mut out = values.to_vec();
    out.par_sort_unstable();
    out
}

fn orders() -> Vec<Order> {
    let rows = [
        ("전자", 120_000u64), ("생활", 30_000), ("전자", 80_000),
        ("식품", 15_000), ("의류", 60_000), ("생활", 45_000),
        ("전자", 200_000), ("식품", 25_000), ("의류", 90_000),
    ];
    rows.into_iter()
        .enumerate()
        .map(|(id, (category, amount))| Order {
            id: id as u32,
            category: category.to_string(),
            amount,
        })
        .collect()
}

fn main() {
    // ---- 자가 채점
    let orders = orders();

    // 1. total_revenue
    assert_eq!(total_revenue(&orders), 665_000, "total_revenue: 모든 amount 의 합");
    assert_eq!(total_revenue(&[]), 0, "total_revenue: 빈 입력");

    // 2. top_categories
    let top = top_categories(&orders, 3);
    assert_eq!(
        top,
        vec![
            ("전자".to_string(), 400_000),
            ("의류".to_string(), 150_000),
            ("생활".to_string(), 75_000),
        ],
        "top_categories: 매출 내림차순, 동률이면 이름 오름차순"
    );
    assert_eq!(top_categories(&orders, 10).len(), 4, "top_categories: n 이 커도 전체 카테고리 수만큼");
    assert!(top_categories(&orders, 0).is_empty(), "top_categories: n=0 은 빈 Vec");
    assert_eq!(
        top_categories(&orders, 10),
        top_categories(&orders, 10),
        "top_categories: 같은 입력에 결정적이어야 합니다"
    );

    // 3. count_over
    assert_eq!(count_over(&orders, 50_000), 5, "count_over: 5만원 초과는 5건");
    assert_eq!(count_over(&orders, 1_000_000), 0, "count_over: 아주 큰 임계값");
    assert_eq!(count_over(&[], 0), 0, "count_over: 빈 입력");

    // 4. names_upper
    let names = vec!["kim".to_string(), "lee".to_string(), "park".to_string()];
    assert_eq!(
        names_upper(&names),
        vec!["KIM".to_string(), "LEE".to_string(), "PARK".to_string()],
        "names_upper: 병렬 map 이지만 원래 순서를 유지해야 합니다"
    );
    assert!(names_upper(&[]).is_empty(), "names_upper: 빈 입력");

    // 5. parallel_sorted
    assert_eq!(parallel_sorted(&[3, -1, 2, -5, 0]), vec![-5, -1, 0, 2, 3], "parallel_sorted: 오름차순");
    assert_eq!(parallel_sorted(&[]), Vec::<i64>::new(), "parallel_sorted: 빈 입력");

    println!("✅ 모든 테스트 통과!");
}
