// 정답: 소유권을 주고받는 로그 처리 함수 만들기
//
// String 을 "받아서(소유권 이전), 고친 뒤, 돌려주는" 함수들을 완성하세요.
// 지금은 잘못된 값을 돌려주므로 컴파일은 되지만 채점에서 실패합니다.
//
// 1. append_status(line, status) -> String
//    line 뒤에 " | " 와 status 를 붙여 돌려줍니다.
//    예) append_status(String::from("order#1"), "paid") → "order#1 | paid"
//    힌트: 매개변수를 mut line 으로 받고 push_str 을 쓰면 새 String 을 만들 필요가 없습니다.
//
// 2. measure(text) -> (String, usize)
//    text 의 길이(바이트 수, .len())를 구하고, text 의 소유권도 함께 돌려줍니다.
//    호출한 쪽이 text 를 계속 쓸 수 있도록 (text, 길이) 튜플을 돌려주세요.
//
// 3. build_report(lines) -> String
//    &str 세 개를 줄바꿈("\n")으로 이어 하나의 String 으로 만듭니다. 마지막 줄 뒤에는 줄바꿈이 없습니다.
//    예) ["a", "b", "c"] → "a\nb\nc"
//    힌트: String::new() 로 빈 String 을 만들고 for 로 돌며 push_str.
//
// 4. backup(original) -> (String, String)
//    원본과, 원본을 clone 한 백업을 함께 돌려줍니다. 둘은 내용이 같은 별개의 String 이어야 합니다.

fn append_status(mut line: String, status: &str) -> String {
    line.push_str(" | ");
    line.push_str(status);
    line
}

fn measure(text: String) -> (String, usize) {
    let len = text.len();
    (text, len)
}

fn build_report(lines: [&str; 3]) -> String {
    let mut report = String::new();
    for (i, line) in lines.iter().enumerate() {
        if i > 0 {
            report.push_str("\n");
        }
        report.push_str(line);
    }
    report
}

fn backup(original: String) -> (String, String) {
    let copy = original.clone();
    (original, copy)
}

fn main() {
    // 소유권이 함수로 들어갔다가 반환값으로 되돌아오는 흐름입니다.
    let line = String::from("order#1042");
    let line = append_status(line, "paid");
    let (line, len) = measure(line);
    println!("{line} ({len}바이트)");

    // ---- 자가 채점
    assert_eq!(append_status(String::from("order#1"), "paid"), "order#1 | paid", "append_status: ' | ' 와 status 를 붙여야 합니다");
    assert_eq!(
        append_status(append_status(String::from("order#2"), "paid"), "shipped"),
        "order#2 | paid | shipped",
        "append_status: 돌려받은 String 에 다시 붙일 수 있어야 합니다"
    );
    assert_eq!(append_status(String::new(), "x"), " | x", "append_status: 빈 문자열에도 동작해야 합니다");

    let (text, n) = measure(String::from("refund"));
    assert_eq!((text.as_str(), n), ("refund", 6), "measure: 원래 문자열과 바이트 길이를 함께 돌려주세요");
    let (text, n) = measure(String::from("결제"));
    assert_eq!((text.as_str(), n), ("결제", 6), "measure: 한글은 한 글자에 3바이트(UTF-8)이므로 '결제'는 6입니다 — .len() 을 쓰세요");
    let (text, n) = measure(String::new());
    assert_eq!((text.as_str(), n), ("", 0), "measure: 빈 문자열의 길이는 0");

    assert_eq!(build_report(["a", "b", "c"]), "a\nb\nc", "build_report: 줄 사이에만 \\n 이 들어가야 합니다");
    assert_eq!(
        build_report(["[INFO] start", "[WARN] slow", "[INFO] done"]),
        "[INFO] start\n[WARN] slow\n[INFO] done",
        "build_report: 세 줄을 순서대로 이어야 합니다"
    );
    assert_eq!(build_report(["", "x", ""]), "\nx\n", "build_report: 빈 줄도 그대로 유지합니다");

    let (orig, copy) = backup(String::from("ledger-2026-12"));
    assert_eq!(orig, "ledger-2026-12", "backup: 첫 값은 원본이어야 합니다");
    assert_eq!(copy, "ledger-2026-12", "backup: 둘째 값은 원본과 내용이 같은 복제본이어야 합니다 (clone)");
    assert_ne!(orig.as_ptr(), copy.as_ptr(), "backup: 복제본은 원본과 다른 힙 메모리를 가져야 합니다");
    println!("✅ 모든 테스트 통과!");
}
