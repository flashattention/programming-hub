// 반복문: loop, while, for 와 범위(range)
// 서버 로그의 HTTP 상태 코드를 분석하는 상황입니다.

fn main() {
    let status_codes = [200, 200, 404, 500, 200, 503, 201, 500];

    // for: 배열의 각 원소를 차례로 꺼냅니다. 인덱스 실수(범위 초과)가 원천적으로 없습니다.
    let mut errors = 0;
    for code in status_codes {
        if code >= 500 {
            errors += 1;
        }
    }
    println!("5xx 오류: {errors}건 / 전체 {}건", status_codes.len());

    // 인덱스도 필요하면 .iter().enumerate()
    for (i, code) in status_codes.iter().enumerate() {
        if *code == 404 {
            println!("{i}번째 요청이 404");
        }
    }

    // 범위: a..b 는 b 미포함, a..=b 는 b 포함. .rev() 로 거꾸로.
    print!("0..5   :");
    for i in 0..5 {
        print!(" {i}");
    }
    println!();
    print!("1..=5  :");
    for i in 1..=5 {
        print!(" {i}");
    }
    println!();
    print!("카운트다운:");
    for i in (1..=3).rev() {
        print!(" {i}");
    }
    println!(" 배포!");

    // while: 조건이 참인 동안 반복. 재시도 지연 시간(지수 백오프) 계산
    let mut delay_ms = 100;
    let mut attempt = 1;
    while delay_ms < 2_000 {
        println!("시도 {attempt}: {delay_ms}ms 대기");
        delay_ms *= 2;
        attempt += 1;
    }

    // loop: 무한 반복. break 에 값을 실어 loop 전체의 값으로 돌려줄 수 있습니다.
    let mut seq = 0;
    let first_server_error = loop {
        if seq == status_codes.len() {
            break None; // 끝까지 못 찾음
        }
        if status_codes[seq] >= 500 {
            break Some(seq); // 찾은 위치를 값으로
        }
        seq += 1;
    };
    println!("첫 5xx 위치: {:?}", first_server_error);

    // 라벨('이름)로 바깥 반복문을 한 번에 빠져나가기
    let shelves = [[3, 0, 7], [0, 0, 0], [5, 9, 1]];
    'search: for (row, shelf) in shelves.iter().enumerate() {
        for (col, &qty) in shelf.iter().enumerate() {
            if qty == 9 {
                println!("수량 9 인 칸: 선반 {row}, 칸 {col}");
                break 'search;
            }
        }
    }

    // continue: 이번 회차만 건너뛰기
    let mut ok_sum = 0;
    for code in status_codes {
        if code != 200 {
            continue;
        }
        ok_sum += 1;
    }
    println!("200 OK: {ok_sum}건");
}
