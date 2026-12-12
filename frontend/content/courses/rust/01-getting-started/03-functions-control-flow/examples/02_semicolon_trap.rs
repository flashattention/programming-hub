// hub: expect-fail
// 일부러 틀린 코드입니다: 함수 마지막 줄에 세미콜론을 붙였습니다.
// 세미콜론이 붙으면 표현식이 문장(statement)이 되어 값이 버려지고,
// 함수는 u32 대신 () 를 돌려주게 됩니다.
// 오류 메시지에서 찾아볼 것
//   - E0308 mismatched types: 무엇을 기대했고(expected) 무엇을 찾았나(found)
//   - "implicitly returns `()`" 설명
//   - help: remove this semicolon
// 고치는 법: 마지막 줄의 세미콜론을 지웁니다.

fn discount_price(price: u32, percent: u32) -> u32 {
    price * (100 - percent) / 100;
}

fn main() {
    println!("{}", discount_price(20_000, 15));
}
