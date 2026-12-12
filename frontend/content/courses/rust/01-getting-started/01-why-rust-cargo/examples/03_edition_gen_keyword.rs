// hub: expect-fail
// 에디션(edition)이 실제로 무엇을 바꾸는지 보여 주는 예제입니다.
// 2024 에디션에서는 `gen` 이 예약어(reserved keyword)가 되었습니다.
// 2021 에디션에서는 문제없이 컴파일되던 아래 코드가, 2024 에디션에서는 오류입니다.
// 고치는 법: 변수 이름을 바꾸거나(generation), 원시 식별자 r#gen 을 씁니다.

fn main() {
    let gen = 3; // 3세대 결제 모듈
    println!("결제 모듈 {gen}세대");
}
