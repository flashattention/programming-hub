// 클로저의 캡처: 공유 참조, 가변 참조, move, FnOnce
// 캡처 방식이 호출 횟수와 원본 사용 가능 여부를 어떻게 바꾸는지 확인합니다.

fn main() {
    // 1) 읽기만 하는 클로저: 공유 참조 캡처 (Fn)
    let rate = 0.9;
    let apply = |price: u32| (price as f64 * rate) as u32;
    println!("1) {} / {}", apply(10_000), apply(20_000));
    println!("   원본 rate = {rate}, 여러 번 호출 가능");

    // 2) 값을 바꾸는 클로저: 가변 참조 캡처 (FnMut)
    let mut count = 0;
    let mut increment = || {
        count += 1;
        count
    };
    println!("2) {} {} {}", increment(), increment(), increment());
    println!("   count = {count}");

    // 3) move: 소유권을 클로저로 이동 (Fn)
    let message = String::from("배포 완료");
    let notify = move || format!("알림: {message}");
    println!("3) {}", notify());
    println!("   {}", notify());
    // println!("{message}"); // E0382: message 는 move 됨

    // 4) 캡처한 값을 소비하는 클로저 (FnOnce)
    let payload = String::from("report.csv");
    let consume = move || payload;
    let output = consume();
    println!("4) 소비된 값 = {output}");
    // let again = consume(); // E0382: FnOnce 는 한 번만

    // 5) Copy 타입은 move 해도 복사됩니다.
    let limit = 10;
    let check = move |value: i32| value < limit;
    println!("5) check(5)={}, check(15)={}", check(5), check(15));
    println!("   limit 은 계속 사용 가능: {limit}");

    // 6) 캡처 범위를 좁히면 원본을 계속 쓸 수 있습니다.
    let name = String::from("kim");
    {
        let greet = || format!("안녕 {name}");
        println!("6) {}", greet());
    }
    println!("   name = {name}");
}
