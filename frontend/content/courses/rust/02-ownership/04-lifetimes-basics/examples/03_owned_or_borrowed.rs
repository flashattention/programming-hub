// E0515(지역 값의 참조 반환)를 피하는 설계들과 그 대가
// "결과가 어디서 오는가?"에 따라 반환 타입이 정해집니다.

// (A) 결과가 입력의 일부 → 참조를 반환. 할당 0회
fn order_code(line: &str) -> &str {
    line.split_whitespace().next().unwrap_or("")
}

// (B) 결과를 새로 만들어야 함 → 소유한 String 반환. 할당 1회, 대신 수명 걱정이 없음
fn label(id: u32, customer: &str) -> String {
    format!("ORDER-{id}-{}", customer.to_uppercase())
}

// (C) 호출자가 버퍼를 빌려주고 함수가 채워 넣기 → 반복 호출 시 할당을 재사용
fn write_label(buf: &mut String, id: u32, customer: &str) {
    buf.clear(); // 길이만 0 으로, 용량(힙 버퍼)은 유지
    buf.push_str("ORDER-");
    buf.push_str(&id.to_string());
    buf.push('-');
    buf.push_str(customer);
}

// (D) 위치(범위)를 반환 → 원본을 빌리지 않는 독립된 값. 나중에 원본에서 다시 꺼냄
fn find_amount_range(line: &str) -> Option<std::ops::Range<usize>> {
    let start = line.find("amount=")? + "amount=".len();
    let len = line[start..].find(' ').unwrap_or(line.len() - start);
    Some(start..start + len)
}

// (E) 'static 이 정말 맞는 경우: 고정된 표에서 고르는 값
fn status_text(code: u16) -> &'static str {
    match code {
        200 => "정상",
        404 => "없음",
        500 => "서버 오류",
        _ => "알 수 없음",
    }
}

fn main() {
    let line = String::from("A-1042 kim amount=39000 paid");

    let code = order_code(&line);
    println!("(A) 입력의 일부를 빌려 반환: {code} (line 안을 가리킴? {})", line.as_ptr() == code.as_ptr());

    let l = label(1042, "kim");
    println!("(B) 새로 만든 String 반환: {l}");

    let mut buf = String::with_capacity(32);
    for (id, c) in [(1, "kim"), (2, "lee"), (3, "park")] {
        write_label(&mut buf, id, c);
        println!("(C) 버퍼 재사용: {buf} (capacity {})", buf.capacity());
    }

    let range = find_amount_range(&line);
    println!("(D) 위치만 반환: {range:?}");
    let mut line = line; // 범위는 line 을 빌리지 않으므로 원본을 바꿔도 갖고 있을 수 있음
    // (대가: 앞부분 내용이 바뀌면 위치가 틀어집니다. 뒤에 덧붙이는 것은 안전)
    line.push_str(" (검증됨)");
    if let Some(r) = range {
        println!("    나중에 다시 꺼내기: amount = {}", &line[r]);
    }

    println!("(E) 고정 표에서 'static 반환: 404 → {}", status_text(404));
}
