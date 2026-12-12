// hub: expect-fail
// 일부러 틀린 코드입니다: 불변 변수에 다시 값을 넣으려고 합니다.
// 오류 메시지에서 찾아볼 것
//   - 오류 코드 E0384 와 "cannot assign twice to immutable variable"
//   - 첫 번째 대입 위치와 두 번째 대입 위치를 각각 가리키는 밑줄
//   - help: 가 어디에 무엇을 붙이라고 하는지
// 고치는 법은 두 가지입니다. 어느 쪽이 이 상황에 맞는지 생각해 보세요.
//   (1) let mut retries = 0;   (값이 계속 바뀌는 카운터라면)
//   (2) let retries = retries + 1;  (새 값을 만드는 섀도잉이라면)

fn main() {
    let retries = 0;
    println!("재시도 횟수: {retries}");
    retries = retries + 1;
    println!("재시도 횟수: {retries}");
}
