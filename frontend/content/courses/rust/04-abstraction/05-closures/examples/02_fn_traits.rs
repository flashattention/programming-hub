// Fn / FnMut / FnOnce 바운드, 클로저 반환, compose
// 함수가 클로저를 몇 번 호출할 수 있는지에 따라 바운드를 고릅니다.

fn apply_twice(f: impl Fn(i32) -> i32, value: i32) -> i32 {
    f(f(value))
}

fn call_mut(mut f: impl FnMut() -> u32, times: u32) -> Vec<u32> {
    (0..times).map(|_| f()).collect()
}

fn take_once(f: impl FnOnce() -> String) -> String {
    f()
}

fn make_adder(delta: i32) -> impl Fn(i32) -> i32 {
    move |value| value + delta
}

fn make_counter(start: u32) -> impl FnMut() -> u32 {
    let mut value = start;
    move || {
        value += 1;
        value
    }
}

// 두 클로저를 합성합니다. A → B → C
fn compose<A, B, C>(
    f: impl Fn(A) -> B,
    g: impl Fn(B) -> C,
) -> impl Fn(A) -> C {
    move |value| g(f(value))
}

fn main() {
    // 1) Fn: 여러 번 호출
    println!("1) apply_twice = {}", apply_twice(|x| x * 2, 3));

    // 2) FnMut: 내부 상태를 바꾸며 여러 번
    let mut counter = 0;
    let values = call_mut(
        || {
            counter += 1;
            counter * 10
        },
        3,
    );
    println!("2) call_mut = {values:?}");

    // 3) FnOnce: 캡처한 값을 소비
    let text = String::from("hello");
    let once = move || format!("{text}!");
    println!("3) take_once = {}", take_once(once));

    // 4) 클로저 반환
    let add_three = make_adder(3);
    println!("4) add_three(4) = {}", add_three(4));

    let mut next = make_counter(10);
    println!("   counter: {} {} {}", next(), next(), next());
    let mut other = make_counter(0);
    println!("   독립 카운터: {} {}", other(), other());

    // 5) compose
    let add_one = |x: i32| x + 1;
    let double = |x: i32| x * 2;
    let add_then_double = compose(add_one, double);
    println!("5) compose(3) = {}", add_then_double(3));

    // 6) Fn 은 FnMut, FnMut 은 FnOnce 에 넘길 수 있습니다.
    let immutable = |x: u32| x + 1;
    println!("6) Fn → FnMut = {}", call_mut(move || immutable(1), 2).len());
    println!("   Fn → FnOnce = {}", take_once(|| String::from("ok")));

    // 7) Box<dyn Fn> 으로 이종 클로저를 한 컬렉션에
    let operations: Vec<Box<dyn Fn(i32) -> i32>> = vec![
        Box::new(|x| x + 1),
        Box::new(|x| x * 2),
        Box::new(|x| x - 3),
    ];
    let results: Vec<i32> = operations.iter().map(|op| op(10)).collect();
    println!("7) boxed = {results:?}");
}
