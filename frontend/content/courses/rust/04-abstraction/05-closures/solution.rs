// 정답: 클로저로 할인·카운터·파이프라인 만들기
//
// 아래 함수를 완성하세요. 지금 코드는 컴파일은 되지만 계산이 비어 있어서
// 자가 채점에서 실패합니다. 시그니처와 채점 구역은 바꾸지 마세요.
//
// 1. make_discount(percent) -> impl Fn(u32) -> u32
//    percent 를 최대 90으로 제한한 할인 클로저. cents × (100 - percent) / 100.
// 2. make_adder(delta) -> impl Fn(u32) -> u32
//    delta 를 더하는 클로저.
// 3. make_counter(start) -> impl FnMut() -> u32
//    호출할 때마다 1씩 증가한 값을 돌려주는 독립 카운터.
//    첫 호출은 start + 1.
// 4. apply_n(f, times, start) -> u32
//    start 에 f 를 times 번 적용한 값. times 가 0이면 start.
// 5. sum_with(values, f) -> u32
//    각 값에 f 를 적용한 결과의 합.
// 6. apply_to_all(values, f) -> Vec<u32>
//    각 값에 f 를 적용한 새 Vec.

fn make_discount(percent: u8) -> impl Fn(u32) -> u32 {
    let percent = percent.min(90) as u32;
    move |cents| cents * (100 - percent) / 100
}

fn make_adder(delta: u32) -> impl Fn(u32) -> u32 {
    move |value| value + delta
}

fn make_counter(start: u32) -> impl FnMut() -> u32 {
    let mut value = start;
    move || {
        value += 1;
        value
    }
}

fn apply_n(mut f: impl FnMut(u32) -> u32, times: u32, start: u32) -> u32 {
    let mut value = start;
    for _ in 0..times {
        value = f(value);
    }
    value
}

fn sum_with<F: Fn(u32) -> u32>(values: &[u32], f: F) -> u32 {
    values.iter().map(|value| f(*value)).sum()
}

fn apply_to_all<F: Fn(u32) -> u32>(values: &[u32], f: F) -> Vec<u32> {
    values.iter().map(|value| f(*value)).collect()
}

fn main() {
    // ---- 자가 채점
    let ten = make_discount(10);
    assert_eq!(ten(1_000), 900, "make_discount: 10% 할인");
    assert_eq!(ten(2_500), 2_250, "make_discount: 여러 번 호출 가능해야 합니다");
    let ninety = make_discount(200);
    assert_eq!(ninety(1_000), 100, "make_discount: 최대 90%로 제한");
    assert_eq!(make_discount(0)(1_000), 1_000, "make_discount: 0%");

    let add_three = make_adder(3);
    assert_eq!(add_three(4), 7, "make_adder: 3 + 4");
    assert_eq!(add_three(10), 13, "make_adder: 여러 번 호출");
    assert_eq!(make_adder(0)(4), 4, "make_adder: 0");

    let mut counter = make_counter(10);
    assert_eq!(counter(), 11, "make_counter: 첫 호출은 start + 1");
    assert_eq!(counter(), 12, "make_counter: 두 번째 호출");
    assert_eq!(counter(), 13, "make_counter: 세 번째 호출");
    let mut other = make_counter(0);
    assert_eq!(other(), 1, "make_counter: 카운터는 서로 독립");
    assert_eq!(other(), 2, "make_counter: 독립 카운터 두 번째");

    assert_eq!(apply_n(|value| value + 1, 3, 0), 3, "apply_n: 세 번 증가");
    assert_eq!(apply_n(|value| value * 2, 3, 1), 8, "apply_n: 세 번 두 배");
    assert_eq!(apply_n(|value| value * 2, 0, 5), 5, "apply_n: 0번이면 start");

    assert_eq!(sum_with(&[1, 2, 3], |value| value * 2), 12, "sum_with: 두 배의 합");
    assert_eq!(sum_with(&[1, 2, 3], |value| value), 6, "sum_with: 그대로의 합");
    assert_eq!(sum_with(&[], |value| value), 0, "sum_with: 빈 슬라이스");

    assert_eq!(apply_to_all(&[1, 2, 3], |value| value + 1), vec![2, 3, 4], "apply_to_all: +1");
    assert_eq!(apply_to_all(&[], |value| value * 2), Vec::<u32>::new(), "apply_to_all: 빈 슬라이스");

    // FnMut 로 외부 상태 누적
    let mut total = 0;
    {
        let mut add = |value: u32| {
            total += value;
            total
        };
        assert_eq!(add(5), 5, "FnMut: 첫 누적");
        assert_eq!(add(7), 12, "FnMut: 두 번째 누적");
    }
    assert_eq!(total, 12, "FnMut: 캡처한 값이 갱신되어야 합니다");

    // 서로 다른 클로저를 Box<dyn Fn> 으로
    let operations: Vec<Box<dyn Fn(u32) -> u32>> = vec![
        Box::new(make_adder(1)),
        Box::new(make_discount(50)),
    ];
    let results: Vec<u32> = operations.iter().map(|op| op(100)).collect();
    assert_eq!(results, vec![101, 50], "Box<dyn Fn>: 이종 클로저 파이프라인");

    println!("✅ 모든 테스트 통과!");
}
