// if let, while let, let else, matches! 로 명령 파서를 평평하게 작성하기

#[derive(Debug, PartialEq)]
enum Command {
    Ping,
    Echo(String),
    Move { x: i32, y: i32 },
    Quit,
}

// if let 의 연쇄보다 let else 가 읽기 쉽습니다.
fn parse(input: &str) -> Option<Command> {
    let mut parts = input.trim().split_whitespace();
    let Some(head) = parts.next() else {
        return None;
    };

    match head {
        "ping" => Some(Command::Ping),
        "quit" => Some(Command::Quit),
        "echo" => {
            let text: Vec<&str> = parts.collect();
            if text.is_empty() {
                None
            } else {
                Some(Command::Echo(text.join(" ")))
            }
        }
        "move" => {
            let Some(x_raw) = parts.next() else { return None };
            let Some(y_raw) = parts.next() else { return None };
            let Ok(x) = x_raw.parse::<i32>() else { return None };
            let Ok(y) = y_raw.parse::<i32>() else { return None };
            if parts.next().is_some() {
                return None; // 인자가 더 남아 있으면 거부
            }
            Some(Command::Move { x, y })
        }
        _ => None,
    }
}

fn parse_port(raw: &str) -> u16 {
    let Ok(port) = raw.parse::<u16>() else {
        eprintln!("포트가 숫자가 아닙니다: {raw}");
        return 0;
    };
    port
}

fn main() {
    // 1) if let: 관심 있는 한 경우만 꺼냅니다.
    for input in ["ping", "echo 배송 조회", "move 3 -4", "unknown"] {
        if let Some(command) = parse(input) {
            println!("1) {input:?} → {command:?}");
        } else {
            println!("1) {input:?} → 해석 실패");
        }
    }

    // 2) while let: Option 을 돌려주는 pop 을 끝까지 소비합니다.
    let mut stack = vec![1, 2, 3];
    while let Some(top) = stack.pop() {
        println!("2) 꺼냄 {top}");
    }
    println!("   남은 스택: {stack:?}");

    // 3) let else: 실패를 먼저 반환해 성공 경로를 평평하게 유지합니다.
    for raw in ["8080", "팔공팔공", "70000"] {
        let port = parse_port(raw);
        println!("3) {raw:?} → {port}");
    }

    // 4) matches!: 패턴 일치 여부만 bool 로.
    let commands = vec![Command::Ping, Command::Move { x: 0, y: 0 }, Command::Quit];
    for command in &commands {
        let is_move = matches!(command, Command::Move { .. });
        let is_origin = matches!(command, Command::Move { x: 0, y: 0 });
        println!("4) {command:?}: move={is_move}, origin={is_origin}");
    }

    // 5) if let else 로 두 모양을 모두 처리할 수도 있습니다.
    let command = Command::Echo(String::from("안녕"));
    if let Command::Echo(text) = command {
        println!("5) 에코: {text}");
    } else {
        println!("5) 에코가 아님");
    }
}
