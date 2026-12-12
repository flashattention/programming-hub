// 함수 포인터 fn, 클로저를 받는 표준 API, 구조체 필드의 클로저
// 캡처가 없는 클로저는 fn 포인터로 변환됩니다.

fn double(value: i32) -> i32 {
    value * 2
}

fn triple(value: i32) -> i32 {
    value * 3
}

fn apply(f: fn(i32) -> i32, value: i32) -> i32 {
    f(value)
}

struct Retry<F: Fn(u32) -> bool> {
    should_retry: F,
    max_attempts: u32,
}

impl<F: Fn(u32) -> bool> Retry<F> {
    fn first_success(&self) -> Option<u32> {
        (1..=self.max_attempts).find(|attempt| !(self.should_retry)(*attempt))
    }
}

fn main() {
    // 1) 함수 포인터와 캡처 없는 클로저
    let pointer: fn(i32) -> i32 = double;
    let closure: fn(i32) -> i32 = |value| value + 1;
    println!("1) pointer(3)={}, closure(3)={}", pointer(3), closure(3));
    println!("   apply double = {}, apply triple = {}", apply(double, 5), apply(triple, 5));

    // 2) 크기 비교: fn 포인터는 캡처가 없어 작습니다.
    let offset = 10;
    let capturing = |value: i32| value + offset;
    println!(
        "2) fn={}B, 캡처 클로저={}B",
        std::mem::size_of_val(&pointer),
        std::mem::size_of_val(&capturing)
    );

    // 3) Option::map 에 함수 포인터
    let value = Some(21);
    println!("3) map(double) = {:?}", value.map(double));

    // 4) sort_by_key / filter / map
    let mut orders = vec![("A", 3_000), ("B", 1_000), ("C", 2_000)];
    orders.sort_by_key(|(_, amount)| *amount);
    let cheap: Vec<&str> = orders
        .iter()
        .filter(|(_, amount)| *amount < 2_500)
        .map(|(name, _)| *name)
        .collect();
    println!("4) 정렬 = {orders:?}, 저가 = {cheap:?}");

    // 5) unwrap_or_else: 실패 시에만 클로저 실행
    let parsed: Result<u32, _> = "abc".parse();
    let fallback = parsed.unwrap_or_else(|error| {
        eprintln!("5) 파싱 실패: {error}");
        0
    });
    println!("   fallback = {fallback}");

    // 6) 구조체 필드의 클로저
    let retry = Retry {
        should_retry: |attempt| attempt < 3,
        max_attempts: 5,
    };
    println!("6) 첫 성공 시도 = {:?}", retry.first_success());

    // 7) Box<dyn Fn> 으로 런타임 선택
    let multiplier = 3;
    let operations: Vec<(&str, Box<dyn Fn(i32) -> i32>)> = vec![
        ("double", Box::new(double)),
        ("triple", Box::new(triple)),
        ("times3", Box::new(move |value| value * multiplier)),
    ];
    for (name, op) in &operations {
        println!("7) {name}(4) = {}", op(4));
    }
}
