// Vec 의 크기(len)와 용량(capacity), 재할당, VecDeque 의 링 버퍼를 확인합니다.
// 실행: rustc --edition 2024 examples/01_vec_capacity.rs && ./01_vec_capacity

use std::collections::VecDeque;

fn main() {
    // 1) Vec 의 capacity 성장. len 은 실제 원소 수, capacity 는 재할당 없이 담을 수 있는 수입니다.
    let mut v = Vec::new();
    println!("1) 시작: len={}, capacity={}", v.len(), v.capacity());
    for i in 1..=17 {
        v.push(i);
        if i <= 9 || v.len() == v.capacity() {
            println!("   push {i:>2} → len={:>2}, capacity={:>2}", v.len(), v.capacity());
        }
    }
    // 용량이 모자라면 보통 두 배로 늘리고 기존 원소를 새 버퍼로 옮깁니다.
    // 그래서 push 는 평균 O(1)(분할 상환)이지만, 특정 push 는 O(n) 이 될 수 있습니다.

    // 2) 크기를 미리 알면 with_capacity 로 재할당을 없앨 수 있습니다.
    let mut exact = Vec::with_capacity(1_000);
    let ptr_before = exact.as_ptr();
    for i in 0..1_000 {
        exact.push(i);
    }
    println!(
        "2) with_capacity(1000): len={}, capacity={}, 버퍼 주소 유지={}",
        exact.len(),
        exact.capacity(),
        ptr_before == exact.as_ptr()
    );

    // 3) clear 는 원소만 지우고 용량은 유지합니다. 반복 작업에서 버퍼를 재사용할 수 있습니다.
    let cap_before = exact.capacity();
    exact.clear();
    println!(
        "3) clear 후: len={}, capacity={} (용량 유지={})",
        exact.len(),
        exact.capacity(),
        cap_before == exact.capacity()
    );
    exact.extend(0..10);
    println!("   다시 채움: {:?}", &exact[..5]);

    // 4) VecDeque 는 앞뒤 양쪽에서 O(1) 로 넣고 뺄 수 있는 링 버퍼입니다.
    //    Vec 에서 remove(0) 을 반복하면 매번 O(n) 이므로 대기열에는 VecDeque 를 씁니다.
    let mut queue = VecDeque::new();
    queue.push_back("주문-1");
    queue.push_back("주문-2");
    queue.push_front("긴급-0");
    println!("4) VecDeque: {:?}", queue);
    println!("   pop_front={:?}, pop_back={:?}, 남은={:?}", queue.pop_front(), queue.pop_back(), queue);

    // 5) retain 은 조건에 맞는 원소만 남깁니다. drain 은 범위를 꺼내며 제거합니다.
    let mut amounts = vec![12_000, 0, 39_000, 0, 5_500];
    amounts.retain(|a| *a > 0);
    println!("5) retain 후: {amounts:?}");
    let removed: Vec<u32> = amounts.drain(1..3).collect();
    println!("   drain(1..3)={removed:?}, 남은={amounts:?}");

    // 6) 정렬된 상태를 유지하며 삽입하려면 binary_search 로 위치를 찾습니다.
    let mut scores = vec![10, 30, 50];
    let pos = scores.binary_search(&20).unwrap_err();
    scores.insert(pos, 20);
    println!("6) 정렬 유지 삽입: {scores:?}");
}
