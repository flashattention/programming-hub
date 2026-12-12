// 패턴 문법: 리터럴, 범위, 가드, @ 바인딩, or 패턴, 구조 분해, 슬라이스 패턴
// arm 순서가 결과를 어떻게 바꾸는지도 함께 확인합니다.

#[derive(Debug)]
enum Command {
    Quit,
    Move { x: i32, y: i32 },
    Write(String),
    ChangeColor(u8, u8, u8),
}

#[derive(Debug)]
struct Point {
    x: i32,
    y: i32,
}

fn run(cmd: Command) {
    match cmd {
        Command::Quit => println!("종료"),
        Command::Move { x: 0, y: 0 } => println!("제자리"),
        Command::Move { x, y } if x.abs() > 100 || y.abs() > 100 => {
            println!("범위 밖 이동 ({x}, {y})");
        }
        Command::Move { x, y } => println!("이동 ({x}, {y})"),
        Command::Write(text) => println!("쓰기: {text}"),
        Command::ChangeColor(r, g, b) => println!("색상 #{r:02X}{g:02X}{b:02X}"),
    }
}

fn severity_label(level: u8) -> &'static str {
    match level {
        0 => "없음",
        n @ 1..=3 => {
            println!("  낮은 단계 값 {n}");
            "낮음"
        }
        4..=6 => "보통",
        7 | 8 => "높음",
        9 | 10 => "치명적",
        _ => "범위 밖",
    }
}

fn classify(value: i32) -> &'static str {
    match value {
        i32::MIN..=-1 => "음수",
        0 => "영",
        1..=9 => "한 자리",
        10 | 20 | 30 => "열 단위",
        n if n % 2 == 0 => "짝수",
        _ => "홀수",
    }
}

fn main() {
    // 1) 구조체·튜플 분해
    let point = Point { x: 3, y: -2 };
    let Point { x, y } = point;
    println!("1) 구조 분해: x={x}, y={y}");

    let pair = (1, "둘");
    let (number, word) = pair;
    println!("   튜플 분해: {number}, {word}");

    // 2) 슬라이스 패턴: .. 는 나머지
    let values = [10, 20, 30, 40];
    match values.as_slice() {
        [first, .., last] => println!("2) 처음 {first}, 끝 {last}"),
        [] => println!("2) 비어 있음"),
        _ => println!("2) 두 개 이상"),
    }
    match values.as_slice() {
        [only] => println!("2) 하나: {only}"),
        [first, second, ..] => println!("2) 앞 둘: {first}, {second}"),
        _ => {}
    }

    // 3) 범위·가드·@·or
    for level in [0, 2, 5, 8, 10, 12] {
        println!("3) level {level}: {}", severity_label(level));
    }
    for value in [-5, 0, 7, 20, 4, 9] {
        println!("4) {value} → {}", classify(value));
    }

    // 4) enum + 가드 + 중첩 구조 분해
    let commands = vec![
        Command::Move { x: 0, y: 0 },
        Command::Move { x: 3, y: 4 },
        Command::Move { x: 500, y: 0 },
        Command::Write(String::from("안녕")),
        Command::ChangeColor(255, 128, 0),
        Command::Quit,
    ];
    for cmd in commands {
        run(cmd);
    }

    // 5) 튜플 매칭으로 두 값의 조합을 처리합니다.
    for (left, right) in [(1, 0), (0, 1), (1, 1)] {
        match (left, right) {
            (0, 0) => println!("5) 둘 다 0"),
            (0, _) => println!("5) 왼쪽만 0"),
            (_, 0) => println!("5) 오른쪽만 0"),
            _ => println!("5) 둘 다 0 아님"),
        }
    }

    // 6) or 패턴으로 여러 변형을 한 arm 에 묶습니다.
    for value in [Some(1), None] {
        match value {
            Some(0) | None => println!("6) 비었거나 0"),
            Some(n @ 1..=9) => println!("6) 한 자리 {n}"),
            Some(n) => println!("6) 큰 수 {n}"),
        }
    }
}
