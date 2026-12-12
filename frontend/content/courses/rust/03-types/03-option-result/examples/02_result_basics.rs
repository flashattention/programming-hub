// Result: 실패 이유를 타입으로 표현하기
// ? 연산자, map_err, and_then, collect, transpose, inspect_err 를 확인합니다.

#[derive(Debug, PartialEq)]
enum QtyError {
    NotANumber(String),
    Zero,
    TooLarge(u32),
}

fn parse_qty(raw: &str) -> Result<u32, QtyError> {
    let value: u32 = raw
        .trim()
        .parse()
        .map_err(|_| QtyError::NotANumber(raw.to_string()))?;

    if value == 0 {
        return Err(QtyError::Zero);
    }
    if value > 100 {
        return Err(QtyError::TooLarge(value));
    }
    Ok(value)
}

fn parse_price(raw: &str) -> Result<u32, String> {
    let value: u32 = raw
        .trim()
        .parse()
        .map_err(|_| format!("가격이 숫자가 아닙니다: {raw:?}"))?;
    if value == 0 {
        return Err(String::from("가격은 0보다 커야 합니다"));
    }
    Ok(value)
}

// ? 를 이어 붙이면 성공 경로가 평평하게 남습니다.
fn line_total(qty: &str, price: &str) -> Result<u32, String> {
    let qty = parse_qty(qty).map_err(|e| format!("수량 오류: {e:?}"))?;
    let price = parse_price(price)?;
    Ok(qty * price)
}

fn parse_all(lines: &[&str]) -> Result<Vec<u32>, String> {
    lines
        .iter()
        .map(|line| {
            line.trim()
                .parse::<u32>()
                .map_err(|_| format!("숫자가 아닙니다: {line:?}"))
        })
        .collect()
}

// Option<Result<T, E>> 를 Result<Option<T>, E> 로 바꿉니다.
fn optional_price(text: &str) -> Result<Option<u32>, String> {
    let maybe: Option<Result<u32, String>> = if text.is_empty() {
        None
    } else {
        Some(parse_price(text))
    };
    maybe.transpose()
}

fn main() {
    // 1) 성공과 실패
    println!("1) parse_qty(\"3\") = {:?}", parse_qty("3"));
    for bad in ["0", "101", "abc"] {
        println!("   parse_qty({bad:?}) = {:?}", parse_qty(bad));
    }

    // 2) ? 와 map_err 로 에러 타입을 문맥에 맞게 바꿉니다.
    println!("2) line_total = {:?}", line_total("3", "1200"));
    println!("   line_total 실패 = {:?}", line_total("3", "abc"));

    // 3) collect: 하나라도 실패하면 전체가 Err
    println!("3) parse_all = {:?}", parse_all(&["1", "2", "3"]));
    println!("   parse_all 실패 = {:?}", parse_all(&["1", "x", "3"]));

    // 4) 성공한 것만 모으기 (에러는 버리므로 로그를 남기는 습관이 필요합니다)
    let values: Vec<u32> = ["1", "x", "3"]
        .iter()
        .filter_map(|s| {
            s.parse::<u32>()
                .inspect_err(|e| eprintln!("   건너뜀: {s} ({e})"))
                .ok()
        })
        .collect();
    println!("4) 성공한 값만 = {values:?}");

    // 5) transpose: 없음과 실패를 구분합니다.
    println!("5) optional_price(\"\") = {:?}", optional_price(""));
    println!("   optional_price(\"500\") = {:?}", optional_price("500"));
    println!("   optional_price(\"x\") = {:?}", optional_price("x"));

    // 6) and_then 으로 Result 를 잇기
    let doubled = parse_qty("4").and_then(|q| parse_qty(&(q * 2).to_string()));
    println!("6) and_then = {doubled:?}");

    // 7) ok() 는 에러를 버리고 Option 으로
    println!("7) ok() = {:?}", parse_qty("bad").ok());
}
