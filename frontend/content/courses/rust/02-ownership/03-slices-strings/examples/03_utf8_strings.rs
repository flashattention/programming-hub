// UTF-8 문자열 다루기: 바이트, 문자(char), 그리고 문자열 API
// Rust 의 String/&str 은 항상 올바른 UTF-8 입니다. 길이와 인덱스는 "바이트" 단위입니다.

fn main() {
    let msg = "배송 완료 OK";

    // 1) 바이트 수 vs 문자 수
    println!("1) {msg:?}: len()={}바이트, chars().count()={}글자", msg.len(), msg.chars().count());
    for (i, ch) in msg.char_indices().take(4) {
        println!("   바이트 위치 {i:>2}: {ch:?} ({}바이트)", ch.len_utf8());
    }

    // 2) 바이트 범위로 자르기: 글자 경계여야 합니다.
    println!("2) &msg[0..6] = {:?} (배=0..3, 송=3..6)", &msg[0..6]);
    println!("   0..4 는 경계인가? is_char_boundary(4) = {}", msg.is_char_boundary(4));
    // &msg[0..4] 는 패닉합니다. 패닉 대신 Option 을 돌려주는 get 을 쓰면 안전합니다.
    println!("   msg.get(0..4) = {:?}, msg.get(0..6) = {:?}", msg.get(0..4), msg.get(0..6));

    // 3) "앞에서 n 글자"를 안전하게 자르기: char_indices 로 n 번째 글자의 바이트 위치를 찾습니다.
    let n = 4;
    let end = msg.char_indices().nth(n).map(|(i, _)| i).unwrap_or(msg.len());
    println!("3) 앞 {n}글자 = {:?} (바이트 0..{end})", &msg[..end]);

    // 4) 문자열 검색·분해 API — 대부분 원본의 일부(&str)를 돌려주므로 할당이 없습니다.
    let line = "  2026-12-01T10:15:00 WARN payment 결제 지연: 3초  ";
    let t = line.trim();
    println!("4) trim → {t:?}");
    let mut parts = t.splitn(4, ' ');
    let ts = parts.next().unwrap_or("");
    let level = parts.next().unwrap_or("");
    let service = parts.next().unwrap_or("");
    let message = parts.next().unwrap_or("");
    println!("   splitn(4): ts={ts:?} level={level:?} service={service:?} message={message:?}");
    println!("   split_once(' ') = {:?}", t.split_once(' '));
    println!("   find(\"지연\") = {:?} (바이트 위치)", t.find("지연"));
    println!("   strip_prefix(\"2026-\") = {:?}", t.strip_prefix("2026-"));
    println!("   starts_with/ends_with: {} {}", t.starts_with("2026"), t.ends_with("초"));
    let words: Vec<&str> = t.split_whitespace().collect();
    println!("   split_whitespace → {}개 조각 {words:?}", words.len());

    // 5) 새 String 을 만드는 API (할당이 일어남)
    let upper = level.to_lowercase();
    let replaced = message.replace("지연", "DELAY");
    let tag = format!("[{service}] {level}");
    println!("5) to_lowercase={upper:?}, replace={replaced:?}, format!={tag:?}");

    // 6) String 늘리기: push(char), push_str(&str), + 연산자
    let mut s = String::with_capacity(32); // 용량을 미리 잡으면 재할당이 줄어듭니다
    s.push_str("order");
    s.push('#');
    s.push_str(&1042.to_string());
    let s2 = s + " paid"; // + 는 왼쪽 String 을 이동시켜 재사용합니다 (s 는 이제 사용 불가)
    println!("6) {s2:?}");

    // 7) 숫자 파싱: 실패할 수 있으므로 Result 를 돌려줍니다(3모듈에서 자세히).
    println!("7) \"42\".parse::<u32>() = {:?}", "42".parse::<u32>());
    println!("   \"4x\".parse::<u32>() 실패? {}", "4x".parse::<u32>().is_err());

    // 8) 바이트 단위가 필요한 경우(ASCII 프로토콜 등)는 as_bytes()
    let code = "KR-1042";
    println!("8) code.as_bytes()[0] = {} ({:?}), chars().nth(0) = {:?}", code.as_bytes()[0], code.as_bytes()[0] as char, code.chars().nth(0));
}
