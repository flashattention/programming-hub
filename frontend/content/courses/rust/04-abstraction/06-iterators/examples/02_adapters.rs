// 어댑터: map, filter, filter_map, flat_map, enumerate, zip, chain,
// take, skip, take_while, windows, chunks, peekable

fn main() {
    let numbers = [1, 2, 3, 4, 5, 6];

    // 1) map + filter + copied
    let evens_squared: Vec<i32> = numbers
        .iter()
        .copied()
        .filter(|value| value % 2 == 0)
        .map(|value| value * value)
        .collect();
    println!("1) 짝수 제곱 = {evens_squared:?}");

    // 2) filter_map: 파싱 실패를 조용히 건너뜁니다.
    let raw = ["1", "x", "3", "4"];
    let parsed: Vec<i32> = raw.iter().filter_map(|value| value.parse().ok()).collect();
    println!("2) filter_map = {parsed:?}");

    // 3) flat_map: 중첩된 이터레이터를 펼칩니다.
    let lines = ["a,b", "c,d,e"];
    let tokens: Vec<&str> = lines.iter().flat_map(|line| line.split(',')).collect();
    println!("3) flat_map = {tokens:?}");

    // 4) enumerate + zip + chain
    let names = ["kim", "seo", "lee"];
    let scores = [90, 80, 70];
    for (index, (name, score)) in names.iter().zip(scores).enumerate() {
        println!("4) {index}: {name}={score}");
    }
    let chained: Vec<i32> = numbers.iter().copied().chain([7, 8]).collect();
    println!("   chain = {chained:?}");

    // 5) take / skip / take_while / skip_while
    let first_three: Vec<i32> = numbers.iter().copied().take(3).collect();
    let after_two: Vec<i32> = numbers.iter().copied().skip(2).collect();
    let below_four: Vec<i32> = numbers.iter().copied().take_while(|value| *value < 4).collect();
    println!("5) take={first_three:?}, skip={after_two:?}, take_while={below_four:?}");

    // 6) windows / chunks: 슬라이스 단위
    let values = [1, 4, 9, 16];
    let deltas: Vec<i32> = values.windows(2).map(|pair| pair[1] - pair[0]).collect();
    let chunks: Vec<&[i32]> = values.chunks(2).collect();
    println!("6) windows(2) 차이 = {deltas:?}");
    println!("   chunks(2) = {chunks:?}");

    // 7) peekable: 소비하지 않고 다음 값 보기
    let mut chars = "a,b;c".chars().peekable();
    let mut tokens = Vec::new();
    let mut current = String::new();
    while let Some(ch) = chars.next() {
        if ch == ',' || ch == ';' {
            if chars.peek() == Some(&',') {
                chars.next();
            }
            tokens.push(std::mem::take(&mut current));
        } else {
            current.push(ch);
        }
    }
    if !current.is_empty() {
        tokens.push(current);
    }
    println!("7) tokens = {tokens:?}");

    // 8) rev: DoubleEndedIterator
    let reversed: Vec<i32> = numbers.iter().copied().rev().collect();
    println!("8) rev = {reversed:?}");
}
