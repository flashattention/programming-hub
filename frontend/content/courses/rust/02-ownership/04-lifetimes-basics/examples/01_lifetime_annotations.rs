// 라이프타임 애너테이션 읽기와 쓰기
// 'a 는 "어떤 빌림 구간"에 붙인 이름입니다. 값을 오래 살게 만드는 것이 아니라,
// 입력과 출력 참조 사이의 관계를 컴파일러에게 알려 주는 표기입니다.

// 결과는 a 또는 b 중 하나 → 결과는 a 와 b 가 "둘 다" 살아 있는 구간 안에서만 쓸 수 있다
fn longer<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}

// 결과는 항상 record 의 일부 → key 에는 'a 를 붙이지 않는다(관계 없음)
fn find_field<'a>(record: &'a str, key: &str) -> Option<&'a str> {
    for pair in record.split(';') {
        if let Some((k, v)) = pair.split_once('=') {
            if k == key {
                return Some(v);
            }
        }
    }
    None
}

// 입력 참조가 하나뿐이면 라이프타임을 생략해도 됩니다(생략 규칙 — 다음 강의).
// 아래는 fn domain<'a>(email: &'a str) -> &'a str 과 같습니다.
fn domain(email: &str) -> &str {
    match email.split_once('@') {
        Some((_, d)) => d,
        None => "",
    }
}

fn main() {
    // 1) 두 입력이 모두 충분히 오래 사는 경우
    let saved = String::from("서울특별시 강남구 테헤란로 1");
    let typed = String::from("서울");
    let addr = longer(&saved, &typed);
    println!("1) 더 긴 주소: {addr}");

    // 2) 짧게 사는 값과 섞어도, 결과를 짧은 쪽 범위 안에서만 쓰면 OK
    let result;
    {
        let temp = String::from("부산광역시 해운대구");
        result = longer(&saved, &temp);
        println!("2) 블록 안에서 사용: {result}"); // temp 가 살아 있는 동안 사용
    }
    // println!("{result}"); // 주석을 풀면 E0597 — 02 예제에서 직접 봅니다

    // 3) 관계없는 매개변수(key)는 짧게 살아도 됩니다
    let record = String::from("id=1042;user=kim;plan=pro");
    let plan = {
        let key = String::from("plan"); // 블록이 끝나면 해제
        find_field(&record, &key)
    };
    println!("3) plan = {plan:?} (key 는 이미 해제됐지만 결과는 record 를 빌리므로 OK)");

    // 4) 생략된 라이프타임: 결과가 email 을 빌린다는 것을 컴파일러가 압니다
    let email = String::from("lee@shop.example");
    let d = domain(&email);
    println!("4) 도메인 = {d}");

    // 5) 문자열 리터럴은 &'static str — 프로그램 끝까지 유효하므로 어디에나 넘길 수 있습니다
    let fallback: &'static str = "기본 배송지";
    let chosen;
    {
        let note = String::from("블록 안의 임시 메모"); // 이 값과는 관계없는 결과
        chosen = longer(fallback, "짧음");
        println!("5) {chosen} / {note}");
    }
    println!("   블록 밖에서도 사용 가능: {chosen} — 두 입력이 모두 'static 이므로");
}
