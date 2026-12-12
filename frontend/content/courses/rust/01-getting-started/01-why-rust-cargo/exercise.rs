// 실습: 주문 시스템의 출력 문자열 만들기
//
// 배운 format! 과 형식 지정자로 아래 세 함수를 완성하세요.
// 지금은 모두 빈 문자열(String::new())을 돌려주므로 채점에서 실패합니다.
//
// 1. banner(app, version)
//    "=== hub-cli v1.2.0 ===" 처럼 앱 이름과 버전을 넣은 배너를 만듭니다.
//
// 2. order_code(store, seq)
//    매장 번호는 2자리, 일련번호는 6자리로 0 을 채워 "S03-000042" 모양을 만듭니다.
//
// 3. receipt_line(name, qty, unit_price)
//    품목명은 왼쪽 정렬 8칸, 수량은 오른쪽 정렬 3칸, 금액(qty * unit_price)은
//    오른쪽 정렬 7칸으로 맞추고 끝에 "원"을 붙입니다. 사이에는 " x" 와 " =" 가 들어갑니다.
//    예) receipt_line("latte", 2, 5000) → "latte    x  2 =   10000원"
//
// 힌트: format!("{:<8}", ...), format!("{:>3}", ...), format!("{:02}", ...)
// 다 채운 뒤 실행해서 "✅ 모든 테스트 통과!" 가 나오면 성공입니다.

fn banner(app: &str, version: &str) -> String {
    // TODO: "=== {app} v{version} ===" 모양의 문자열을 만들어 돌려주세요.
    String::new()
}

fn order_code(store: u32, seq: u32) -> String {
    // TODO: 0 채우기 서식으로 "S03-000042" 모양을 만드세요.
    String::new()
}

fn receipt_line(name: &str, qty: u32, unit_price: u32) -> String {
    // TODO: 금액을 계산하고, 폭과 정렬을 맞춘 한 줄을 만드세요.
    String::new()
}

fn main() {
    println!("{}", banner("hub-cli", "1.2.0"));
    println!("{}", order_code(3, 42));
    println!("{}", receipt_line("latte", 2, 5000));

    // ---- 자가 채점
    assert_eq!(banner("hub-cli", "1.2.0"), "=== hub-cli v1.2.0 ===", "banner: '=== 이름 v버전 ===' 모양이어야 합니다");
    assert_eq!(banner("order-api", "0.9.13"), "=== order-api v0.9.13 ===", "banner: 인자로 받은 값을 그대로 넣어야 합니다");

    assert_eq!(order_code(3, 42), "S03-000042", "order_code: 매장 2자리, 일련번호 6자리로 0 을 채우세요 ({{:02}}, {{:06}})");
    assert_eq!(order_code(12, 7), "S12-000007", "order_code: 매장 번호가 두 자리일 때도 맞아야 합니다");
    assert_eq!(order_code(1, 123456), "S01-123456", "order_code: 일련번호가 6자리를 꽉 채울 때도 맞아야 합니다");

    assert_eq!(receipt_line("latte", 2, 5000), "latte    x  2 =   10000원", "receipt_line: 폭(8/3/7)과 정렬(왼/오/오)을 확인하세요");
    assert_eq!(receipt_line("bagel", 10, 3200), "bagel    x 10 =   32000원", "receipt_line: 수량은 오른쪽 정렬 3칸입니다");
    assert_eq!(receipt_line("americano", 1, 4500), "americano x  1 =    4500원", "receipt_line: 8칸보다 긴 이름은 잘리지 않고 그대로 나옵니다");
    println!("✅ 모든 테스트 통과!");
}
