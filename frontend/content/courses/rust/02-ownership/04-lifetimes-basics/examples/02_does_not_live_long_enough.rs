// hub: expect-fail
// 일부러 틀린 코드입니다: 빌린 값이 참조보다 먼저 사라집니다.
// 오류 메시지에서 찾아볼 것
//   - E0597 `typed` does not live long enough
//       binding declared here / borrowed value does not live long enough /
//       dropped here while still borrowed / borrow later used here — 네 지점
//   - E0716 temporary value dropped while borrowed
//       "creates a temporary value which is freed while still in use"
//       note: consider using a `let` binding to create a longer lived value
// 고치는 법: 결과를 블록 안에서 쓰기, 값을 바깥 범위로 옮기기, let 으로 임시 값에 이름 붙이기,
//            또는 결과를 소유한 String 으로 만들기. 강의 본문의 표를 보세요.

fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}

fn main() {
    let saved = String::from("서울특별시 강남구");
    let result;
    {
        let typed = String::from("서울");
        result = longer(&saved, &typed);
    }
    println!("배송지: {result}");

    let code = format!("  kr-{}  ", 1042).trim();
    println!("코드: {code}");
}
