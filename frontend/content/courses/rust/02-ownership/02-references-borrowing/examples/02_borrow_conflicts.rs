// hub: expect-fail
// 일부러 틀린 코드입니다: 빌림 규칙 "공유 여럿 또는 가변 하나"를 어깁니다.
// 오류 메시지에서 찾아볼 것 (각 오류마다 세 지점을 찾으세요)
//   - E0502: immutable borrow occurs here / mutable borrow occurs here / immutable borrow later used here
//   - E0499: first mutable borrow / second mutable borrow / first borrow later used here
//   - E0505: borrow of `log` occurs here / move out of `log` occurs here / borrow later used here
// 고치는 전략(범위 줄이기, 값 복사, 인덱스, 순서 바꾸기)은 강의 본문과 03 예제에 있습니다.

fn archive(log: String) {
    println!("보관: {log}");
}

fn main() {
    // E0502: 원소를 빌려 둔 채 Vec 을 늘리기
    let mut queue = vec![String::from("order-1"), String::from("order-2")];
    let first = &queue[0];
    queue.push(String::from("order-3"));
    println!("가장 오래된 주문: {first}");

    // E0499: 같은 Vec 의 두 칸을 동시에 가변으로 빌리기
    let mut stock = vec![10, 0, 7];
    let from = &mut stock[0];
    let to = &mut stock[1];
    *from -= 3;
    *to += 3;

    // E0505: 빌려 준 값을 함수에 넘겨 이동시키기
    let log = String::from("2026-12-01 결제 실패");
    let preview = &log;
    archive(log);
    println!("미리보기: {preview}");
}
