// 정답: 이터레이터 직접 구현과 파이프라인
//
// 아래 타입과 함수를 완성하세요. 지금 코드는 컴파일은 되지만 순회·집계가 비어 있어서
// 자가 채점에서 실패합니다. 시그니처와 채점 구역은 바꾸지 마세요.
//
// 1. Countdown
//    new(start), Iterator<Item=u32>. start 부터 1까지 내려갑니다. 0이면 빈 이터레이터.
//    size_hint 는 남은 개수를 정확히 알려 줍니다.
// 2. Fibonacci
//    new(), Iterator<Item=u64>. 0, 1, 1, 2, 3, ... 무한 이터레이터.
// 3. evens_squared_sum(values) -> i32
//    짝수만 골라 제곱한 합. 음수 짝수도 포함합니다.
// 4. parse_amounts(lines) -> Result<Vec<u32>, String>
//    각 줄을 trim 후 u32 로 파싱합니다. 실패하면 "금액이 숫자가 아닙니다: <줄>" 에러.
// 5. top_k(scores, k) -> Vec<String>
//    점수 내림차순, 같으면 이름 오름차순으로 정렬해 상위 k개의 이름.
// 6. deltas(values) -> Vec<i32>
//    연속한 두 값의 차이. 길이가 2 미만이면 빈 Vec.
// 7. first_negative(values) -> Option<usize>
//    첫 음수의 인덱스.

struct Countdown {
    current: u32,
}

impl Countdown {
    fn new(start: u32) -> Self {
        Self { current: start }
    }
}

impl Iterator for Countdown {
    type Item = u32;

    fn next(&mut self) -> Option<Self::Item> {
        if self.current == 0 {
            None
        } else {
            let value = self.current;
            self.current -= 1;
            Some(value)
        }
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        let remaining = self.current as usize;
        (remaining, Some(remaining))
    }
}

struct Fibonacci {
    a: u64,
    b: u64,
}

impl Fibonacci {
    fn new() -> Self {
        Self { a: 0, b: 1 }
    }
}

impl Iterator for Fibonacci {
    type Item = u64;

    fn next(&mut self) -> Option<Self::Item> {
        let value = self.a;
        self.a = self.b;
        self.b = value + self.b;
        Some(value)
    }
}

fn evens_squared_sum(values: &[i32]) -> i32 {
    values
        .iter()
        .copied()
        .filter(|value| value % 2 == 0)
        .map(|value| value * value)
        .sum()
}

fn parse_amounts(lines: &[&str]) -> Result<Vec<u32>, String> {
    lines
        .iter()
        .map(|line| {
            line.trim()
                .parse::<u32>()
                .map_err(|_| format!("금액이 숫자가 아닙니다: {line}"))
        })
        .collect()
}

fn top_k(scores: &[(&str, u32)], k: usize) -> Vec<String> {
    let mut rows = scores.to_vec();
    rows.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
    rows.into_iter()
        .take(k)
        .map(|(name, _)| name.to_string())
        .collect()
}

fn deltas(values: &[i32]) -> Vec<i32> {
    values.windows(2).map(|pair| pair[1] - pair[0]).collect()
}

fn first_negative(values: &[i32]) -> Option<usize> {
    values.iter().position(|value| *value < 0)
}

fn main() {
    // ---- 자가 채점
    let countdown: Vec<u32> = Countdown::new(3).collect();
    assert_eq!(countdown, vec![3, 2, 1], "Countdown: 3부터 1까지");
    assert_eq!(Countdown::new(0).count(), 0, "Countdown: 0이면 빈 이터레이터");
    assert_eq!(Countdown::new(5).size_hint(), (5, Some(5)), "Countdown: size_hint");
    assert_eq!(Countdown::new(4).sum::<u32>(), 10, "Countdown: sum");

    let fibs: Vec<u64> = Fibonacci::new().take(8).collect();
    assert_eq!(fibs, vec![0, 1, 1, 2, 3, 5, 8, 13], "Fibonacci: 앞 8개");
    assert_eq!(Fibonacci::new().nth(10), Some(55), "Fibonacci: 11번째 값");
    assert_eq!(Fibonacci::new().take(5).sum::<u64>(), 7, "Fibonacci: 앞 5개 합");

    assert_eq!(evens_squared_sum(&[1, 2, 3, 4]), 20, "evens_squared_sum: 4 + 16");
    assert_eq!(evens_squared_sum(&[-3, -2, 0, 5]), 4, "evens_squared_sum: 음수 짝수 포함");
    assert_eq!(evens_squared_sum(&[]), 0, "evens_squared_sum: 빈 슬라이스");

    assert_eq!(parse_amounts(&["1", "2"]), Ok(vec![1, 2]), "parse_amounts: 정상");
    assert_eq!(parse_amounts(&[" 3 "]), Ok(vec![3]), "parse_amounts: trim");
    assert_eq!(parse_amounts(&[]), Ok(Vec::new()), "parse_amounts: 빈 입력");
    let error = parse_amounts(&["1", "x"]).unwrap_err();
    assert!(error.contains("x"), "parse_amounts: 실패한 줄을 메시지에 포함");

    let scores = [("a", 10), ("b", 30), ("c", 20), ("d", 30)];
    assert_eq!(top_k(&scores, 2), vec!["b", "d"], "top_k: 점수 내림차순, 동점은 이름순");
    assert_eq!(top_k(&scores, 0), Vec::<String>::new(), "top_k: k=0");
    assert_eq!(top_k(&scores, 10), vec!["b", "d", "c", "a"], "top_k: k가 길이보다 큼");
    assert_eq!(
        top_k(&[("z", 5), ("a", 5), ("m", 5)], 2),
        vec!["a", "m"],
        "top_k: 모두 동점이면 이름 오름차순"
    );

    assert_eq!(deltas(&[1, 4, 9]), vec![3, 5], "deltas: 연속 차이");
    assert_eq!(deltas(&[5]), Vec::<i32>::new(), "deltas: 길이 1");
    assert_eq!(deltas(&[]), Vec::<i32>::new(), "deltas: 빈 슬라이스");

    assert_eq!(first_negative(&[3, -1, -2]), Some(1), "first_negative: 첫 음수");
    assert_eq!(first_negative(&[1, 2, 3]), None, "first_negative: 음수 없음");
    assert_eq!(first_negative(&[]), None, "first_negative: 빈 슬라이스");

    println!("✅ 모든 테스트 통과!");
}
