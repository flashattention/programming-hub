// 이동(move), 복제(clone), 복사(Copy)를 나란히 비교합니다.

fn send_receipt(email: String) {
    println!("  영수증 발송 → {email}");
} // email 이 여기서 해제됩니다.

// 소유권을 받았다가 돌려주는 함수
fn normalize(mut email: String) -> String {
    email = email.trim().to_lowercase();
    email // 소유권을 호출자에게 돌려줌
}

fn add_points(points: u32) -> u32 {
    points + 100
}

fn main() {
    // 1) 이동: 대입하면 소유권이 넘어갑니다. a 는 더 이상 쓸 수 없습니다.
    let a = String::from("order-1042");
    let b = a;
    println!("1) b = {b}  (a 는 이동되어 사용 불가)");

    // 2) clone: 힙 내용까지 깊은 복사. 둘 다 쓸 수 있지만 비용이 듭니다.
    let c = String::from("order-2001");
    let d = c.clone();
    println!("2) c = {c}, d = {d}");

    // 3) Copy 타입(정수, bool, char, f64, 이들로만 된 튜플·배열)은 대입하면 그냥 복사됩니다.
    let x = 500;
    let y = x;
    println!("3) x = {x}, y = {y}  (정수는 Copy)");
    let pair = (1, true);
    let pair2 = pair;
    println!("   pair = {pair:?}, pair2 = {pair2:?}");

    // 4) 함수 인자도 대입과 같습니다. String 은 이동, 정수는 복사.
    let email = String::from("kim@example.com");
    println!("4) 함수에 넘기기");
    send_receipt(email.clone()); // 복제본을 넘기면 원본은 남습니다
    send_receipt(email); // 원본을 넘기면 이동 — 이후 email 사용 불가
    let points = 1_000;
    println!("   포인트 {} → {} (원본 {points} 그대로)", points, add_points(points));

    // 5) 소유권을 돌려받기: 반환값으로 다시 받아 같은 이름에 섀도잉
    let raw = String::from("  Lee@Example.COM ");
    let raw = normalize(raw);
    println!("5) 정규화된 이메일: {raw:?}");

    // 6) 리터럴 &str 은 빌린 값이라 넘겨도 원본이 남습니다(빌림은 2모듈에서).
    let code = "SUMMER10";
    let copied = code;
    println!("6) code = {code}, copied = {copied}");
}
