// hub: expect-fail
// 일부러 틀린 코드입니다: 이동(move)된 String 을 다시 사용합니다.
// 오류 메시지에서 찾아볼 것
//   - E0382 borrow of moved value
//   - "move occurs because ... does not implement the `Copy` trait" — 왜 이동인지
//   - "value moved here" — 소유권이 넘어간 지점
//   - "value borrowed here after move" — 이동 후 사용한 지점
//   - help: 가 제안하는 해결책 (clone)
// 고치는 법은 여러 가지입니다. 강의 본문의 "해결 전략"을 읽고 골라 보세요.

fn send_receipt(email: String) {
    println!("영수증 발송 → {email}");
}

fn main() {
    let email = String::from("kim@example.com");
    send_receipt(email);
    println!("발송 기록 저장: {email}");
}
