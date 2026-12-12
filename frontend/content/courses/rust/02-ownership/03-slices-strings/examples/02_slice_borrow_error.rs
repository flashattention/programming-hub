// hub: expect-fail
// 일부러 틀린 코드입니다: 슬라이스(&str)도 빌림이라서 원본을 붙잡고 있습니다.
// 오류 메시지에서 찾아볼 것
//   - E0502: first_word 가 돌려준 level 이 line 을 빌리는 중인데 line.clear() 로 바꾸려 함
//            "immutable borrow occurs here" 가 first_word(&line) 의 &line 을 가리키는 것에 주목
//   - E0505: fields 의 조각들이 raw 를 빌리는 중인데 raw 를 함수에 넘겨 이동시키려 함
// 고치는 법: 슬라이스를 다 쓴 뒤에 원본을 바꾸거나, 필요한 조각만 소유한 String 으로 만들거나(to_string),
//            조각 대신 위치(인덱스)를 저장합니다. 강의 본문의 표를 보고 골라 보세요.

fn first_word(s: &str) -> &str {
    s.split(' ').next().unwrap_or("")
}

fn upload(raw: String) {
    println!("업로드 {}바이트", raw.len());
}

fn main() {
    let mut line = String::from("WARN 재고 부족");
    let level = first_word(&line);
    line.clear();
    println!("레벨: {level}");

    let raw = String::from("1042,kim,39000");
    let fields: Vec<&str> = raw.split(',').collect();
    upload(raw);
    println!("주문번호: {}", fields[0]);
}
