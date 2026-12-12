// 정답: 할당 없는 로그 파서와 UTF-8 안전한 문자열 처리
//
// 서비스 로그 한 줄의 형식: "<시각> <레벨> <서비스> <메시지...>"
//   예) "2026-12-01T10:15:00 WARN payment 결제 지연: 3초"
// 아래 네 함수를 완성하세요. 채점은 결과 값과 함께
//   - 돌려준 &str 이 입력 문자열 안을 가리키는지(= 복사하지 않고 빌렸는지)
//   - 한글이 섞인 입력에서 패닉하지 않는지
// 를 검사합니다.
//
// 1. parse_line(line) -> Option<(&str, &str, &str)>
//    앞뒤 공백을 무시하고 (레벨, 서비스, 메시지)를 돌려줍니다. 메시지는 공백을 포함한 나머지 전체입니다.
//    네 부분(시각·레벨·서비스·메시지)이 모두 없으면 None.  힌트: trim, splitn(4, ' ')
// 2. preview(text, max_chars) -> &str
//    앞에서 max_chars "글자"까지의 부분. 글자 수가 max_chars 이하면 text 전체.
//    지금 코드는 바이트 인덱스로 잘라서 한글에서 패닉합니다.  힌트: char_indices().nth(n)
// 3. mask_email(email) -> String
//    '@' 앞부분(로컬 파트)의 첫 글자만 남기고 나머지 글자를 '*' 로 바꿉니다. '@' 뒤는 그대로.
//    예) "kim@example.com" → "k**@example.com",  "서연@회사.kr" → "서*@회사.kr"
//    '@' 가 없거나 '@' 앞이 비어 있으면 email 을 그대로 돌려줍니다.  힌트: split_once('@'), chars()
// 4. split_fields(line) -> Vec<&str>
//    쉼표로 나누고 각 조각의 앞뒤 공백을 제거하며, 빈 조각은 버립니다.
//    지금은 조각마다 String 을 새로 만듭니다. 반환 타입을 Vec<&str> 로 바꿔 원본을 빌리세요.

fn parse_line(line: &str) -> Option<(&str, &str, &str)> {
    let mut parts = line.trim().splitn(4, ' ');
    // `?` 는 None 이면 함수에서 곧바로 None 을 돌려줍니다 (3모듈 "Option과 Result" 에서 자세히).
    let _ts = parts.next()?;
    let level = parts.next()?;
    let service = parts.next()?;
    let message = parts.next()?;
    if message.is_empty() {
        return None;
    }
    Some((level, service, message))
}

fn preview(text: &str, max_chars: usize) -> &str {
    match text.char_indices().nth(max_chars) {
        Some((byte_pos, _)) => &text[..byte_pos],
        None => text, // 글자 수가 max_chars 이하
    }
}

fn mask_email(email: &str) -> String {
    // let-else: 패턴이 맞지 않으면 else 블록을 실행합니다 (3모듈 "열거형과 패턴 매칭" 에서 자세히).
    let Some((local, domain)) = email.split_once('@') else {
        return email.to_string();
    };
    let mut chars = local.chars();
    let Some(first) = chars.next() else {
        return email.to_string();
    };
    let mut out = String::with_capacity(email.len());
    out.push(first);
    for _ in chars {
        out.push('*');
    }
    out.push('@');
    out.push_str(domain);
    out
}

fn split_fields(line: &str) -> Vec<&str> {
    let mut out = Vec::new();
    for piece in line.split(',') {
        let p = piece.trim();
        if !p.is_empty() {
            out.push(p);
        }
    }
    out
}

// part 가 whole 의 메모리 안을 가리키는지 (= whole 을 빌린 조각인지)
fn points_into(part: &str, whole: &str) -> bool {
    whole.as_bytes().as_ptr_range().contains(&part.as_ptr())
}

fn main() {
    // ---- 자가 채점
    // 1. parse_line
    let line = "2026-12-01T10:15:00 WARN payment 결제 지연: 3초";
    let r = parse_line(line);
    assert_eq!(r, Some(("WARN", "payment", "결제 지연: 3초")), "parse_line: (레벨, 서비스, 메시지 전체)를 돌려주세요");
    let (lv, sv, msg) = r.unwrap();
    assert!(points_into(lv, line) && points_into(sv, line) && points_into(msg, line), "parse_line: 결과는 line 을 빌린 조각이어야 합니다");
    assert_eq!(parse_line("  2026-12-01T10:16:02 ERROR order 주문 #1042 생성 실패  "), Some(("ERROR", "order", "주문 #1042 생성 실패")), "parse_line: 앞뒤 공백을 무시해야 합니다");
    assert_eq!(parse_line("2026-12-01T10:17:00 INFO health"), None, "parse_line: 메시지가 없으면 None");
    assert_eq!(parse_line(""), None, "parse_line: 빈 줄은 None");

    // 2. preview — 한글에서 패닉하는지 먼저 확인합니다
    assert_eq!(preview("refund requested", 6), "refund", "preview: 앞 6글자");
    assert_eq!(preview("ok", 10), "ok", "preview: 글자 수가 max_chars 이하면 전체");
    let korean = std::panic::catch_unwind(|| preview("배송 완료되었습니다", 4));
    assert!(korean.is_ok(), "preview: 한글에서 패닉했습니다. 바이트 인덱스가 글자 경계가 아닙니다 — char_indices 로 n번째 글자의 바이트 위치를 찾으세요");
    assert_eq!(korean.unwrap(), "배송 완", "preview: 앞 4'글자'(공백 포함)여야 합니다");
    assert_eq!(preview("결제", 0), "", "preview: 0글자면 빈 문자열");
    let text = "주문 1042 출고";
    assert!(points_into(preview(text, 3), text), "preview: 원본을 빌린 조각을 돌려주세요");

    // 3. mask_email
    assert_eq!(mask_email("kim@example.com"), "k**@example.com", "mask_email: 첫 글자만 남기고 '*' 로");
    assert_eq!(mask_email("a@b.io"), "a@b.io", "mask_email: 한 글자면 가릴 것이 없습니다");
    let ko = std::panic::catch_unwind(|| mask_email("서연@회사.kr"));
    assert!(ko.is_ok(), "mask_email: 한글 아이디에서 패닉했습니다. &email[..1] 같은 바이트 슬라이스 대신 chars() 를 쓰세요");
    assert_eq!(ko.unwrap(), "서*@회사.kr", "mask_email: '*' 개수는 바이트 수가 아니라 글자 수만큼이어야 합니다");
    assert_eq!(mask_email("no-at-sign"), "no-at-sign", "mask_email: '@' 가 없으면 그대로");
    assert_eq!(mask_email("@domain.com"), "@domain.com", "mask_email: '@' 앞이 비어 있으면 그대로");

    // 4. split_fields
    let row = " 1042 , kim ,, 39000,";
    let f = split_fields(row);
    assert_eq!(f, vec!["1042", "kim", "39000"], "split_fields: 공백 제거 + 빈 조각 제외");
    assert!(points_into(&f[1], row), "split_fields: 조각을 새 String 으로 만들지 말고 원본을 빌리세요 (반환 타입 Vec<&str>)");
    assert!(split_fields(" , ,").is_empty(), "split_fields: 모두 비면 빈 Vec");
    let ko_row = "서울,  부산 ,제주";
    assert_eq!(split_fields(ko_row), vec!["서울", "부산", "제주"], "split_fields: 한글 조각도 그대로");

    println!("✅ 모든 테스트 통과!");
}
