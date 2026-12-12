// 빌림 오류를 고치는 전략들. 02 예제의 오류를 각각 다른 방법으로 고친 버전입니다.
// 전략마다 "무엇을 대가로 치렀는가"를 주석으로 적었습니다.

fn archive(log: String) {
    println!("   보관: {log}");
}

fn main() {
    // 전략 1) 순서 바꾸기 — 빌린 값을 다 쓴 뒤에 변경한다. 대가: 없음
    let mut queue = vec![String::from("order-1"), String::from("order-2")];
    let first = &queue[0];
    println!("1) 가장 오래된 주문: {first}");
    queue.push(String::from("order-3")); // first 의 마지막 사용 뒤라 OK (NLL)

    // 전략 2) 필요한 정보만 복사해 두기 — 참조 대신 작은 Copy 값/길이/인덱스를 보관한다.
    //         대가: 복사한 값은 이후 변경을 반영하지 않는다(스냅숏)
    let first_len = queue[0].len(); // usize 는 Copy
    queue.push(String::from("order-4"));
    println!("2) 첫 주문 ID 길이 {first_len}, 큐 길이 {}", queue.len());

    // 전략 3) 작은 값 하나만 clone — 대가: 문자열 하나만큼 할당
    let oldest = queue[0].clone();
    queue.clear();
    println!("3) 비운 뒤에도 남아 있는 사본: {oldest}");

    // 전략 4) 인덱스로 접근 — 두 칸을 동시에 &mut 로 잡지 않고 한 번에 한 칸씩 고친다.
    //         대가: 인덱스 범위 검사가 런타임에 일어나고, 잘못된 인덱스는 패닉
    let mut stock = vec![10, 0, 7];
    let (from, to) = (0, 1);
    stock[from] -= 3;
    stock[to] += 3;
    println!("4) 재고 이동 후 {stock:?}");

    // 전략 4') 정말 두 칸을 동시에 빌려야 한다면 split_at_mut 로 겹치지 않는 두 조각으로 나눈다(3강 슬라이스).
    let (left, right) = stock.split_at_mut(1);
    std::mem::swap(&mut left[0], &mut right[0]);
    println!("   split_at_mut 로 0번과 1번 교환 {stock:?}");

    // 전략 5) 먼저 모으고 나중에 바꾸기 — 순회(공유 빌림)와 변경(가변 빌림)을 두 단계로 분리.
    //         대가: 임시 Vec 하나
    let mut amounts = vec![120, 80, 300];
    let mut extra = Vec::new();
    for a in &amounts {
        if *a > 100 {
            extra.push(a / 10);
        }
    }
    amounts.extend(extra);
    println!("5) 수수료 행 추가 {amounts:?}");

    // 전략 5') 인덱스 루프 — 길이를 미리 고정하면 순회 중에 push 해도 된다. 대가: 인덱스 관리
    let mut amounts2 = vec![120, 80, 300];
    let n = amounts2.len();
    for i in 0..n {
        if amounts2[i] > 100 {
            let fee = amounts2[i] / 10;
            amounts2.push(fee);
        }
    }
    println!("   인덱스 루프 {amounts2:?}");

    // 전략 6) 빌림의 범위를 블록으로 줄이기
    let log = String::from("2026-12-01 결제 실패");
    {
        let preview = &log[..10];
        println!("6) 미리보기: {preview}");
    } // preview 의 빌림은 여기서 확실히 끝남
    archive(log);
}
