// 첫 Rust 프로그램: main 함수, 출력 매크로, 형식 지정자
// cargo new 로 만든 프로젝트의 src/main.rs 와 같은 모양입니다.

fn main() {
    // println! 은 함수가 아니라 매크로(macro)입니다. 이름 끝의 ! 가 그 표시입니다.
    println!("안녕하세요, Rust!");

    // {} 자리에 값이 순서대로 들어갑니다.
    let service = "order-api";
    let port = 8080;
    println!("{} 서비스가 {} 포트에서 시작합니다", service, port);

    // 변수 이름을 {} 안에 바로 쓸 수도 있습니다 (인라인 인자, Rust 2021+).
    println!("{service} 서비스가 {port} 포트에서 시작합니다");

    // print! 는 줄바꿈을 붙이지 않습니다.
    print!("로딩");
    print!("...");
    println!(" 완료");

    // eprintln! 은 표준 오류(stderr)로 씁니다. 로그·경고는 보통 이쪽으로 보냅니다.
    eprintln!("[warn] 설정 파일이 없어 기본값을 사용합니다");

    // {:?} 는 디버그 출력입니다. 문자열은 따옴표까지 보여 줘서 공백 문제를 찾기 좋습니다.
    let user_input = " kim ";
    println!("Display: [{}]", user_input);
    println!("Debug  : {:?}", user_input);

    // ---- 형식 지정자(format spec)로 영수증 모양 맞추기
    // format! 은 println! 과 같은 문법으로 "출력 대신 String 을 만들어" 돌려줍니다.

    let items = [("아메리카노", 2, 4500.0), ("카페라테", 1, 5000.0), ("크루아상", 3, 3800.0)];

    println!("{:<10}|{:>4}|{:>10}", "품목", "수량", "금액");
    println!("{}", "-".repeat(28));
    let mut total = 0.0;
    for (name, qty, price) in items {
        let amount = qty as f64 * price;
        total += amount;
        // :<10 왼쪽 정렬 10칸, :>4 오른쪽 정렬 4칸, :>10.1 오른쪽 10칸 + 소수점 1자리
        println!("{:<10}|{:>4}|{:>10.1}", name, qty, amount);
    }
    println!("{}", "-".repeat(28));
    println!("{:<10}|{:>4}|{:>10.1}", "합계", "", total);

    // 주의: 한글은 화면에서 두 칸을 차지하지만 Rust 는 "문자 수"로 폭을 셉니다.
    // 그래서 한글이 섞이면 줄이 살짝 어긋나 보일 수 있습니다.

    // 숫자 서식 몇 가지
    let order_no = 42;
    println!("주문번호: {:06}", order_no); // 0 으로 채우기 → 000042
    println!("16진수: {:#x}, 2진수: {:#b}", 255, 5); // 0xff, 0b101
    let rate = 0.0725;
    println!("할인율: {:.1}%", rate * 100.0); // 7.2% (반올림 규칙에 주의)

    // format! 으로 문자열을 만들어 두었다가 나중에 씁니다.
    let line = format!("[{:>5}] {}", "INFO", "결제 완료");
    println!("{line}");
    println!("만든 문자열의 길이(바이트): {}", line.len());
}
