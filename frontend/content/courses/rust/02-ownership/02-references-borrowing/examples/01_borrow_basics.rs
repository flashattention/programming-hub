// 참조와 빌림의 기본: &T(공유 참조)와 &mut T(가변 참조)
// 소유권을 넘기지 않고 값을 "잠깐 빌려" 읽고 고칩니다.

// 읽기만 하는 함수: &Vec<u32> 를 빌립니다. 호출한 쪽은 소유권을 잃지 않습니다.
fn total(amounts: &Vec<u32>) -> u32 {
    let mut sum = 0;
    for a in amounts {
        // amounts 가 &Vec 이므로 a 는 &u32 입니다. 산술 연산은 참조를 자동으로 다룹니다.
        sum += a;
    }
    sum
}

// 고치는 함수: &mut Vec<u32> 를 빌립니다. 호출자의 값이 직접 바뀝니다.
fn apply_discount(amounts: &mut Vec<u32>, percent: u32) {
    for a in amounts.iter_mut() {
        // a 는 &mut u32. 가리키는 값을 바꾸려면 *a 로 역참조합니다.
        *a = *a * (100 - percent) / 100;
    }
}

fn longest_name(names: &Vec<String>) -> &String {
    // 반환하는 참조는 names 안의 원소를 가리킵니다(입력이 하나라 라이프타임 생략 가능 — 4강).
    let mut best = &names[0];
    for n in names {
        if n.len() > best.len() {
            best = n;
        }
    }
    best
}

fn main() {
    let mut cart = vec![12_000, 39_000, 5_500];

    // 1) 공유 참조는 동시에 여러 개 있어도 됩니다.
    let r1 = &cart;
    let r2 = &cart;
    println!("1) 합계 {} / {} (r1, r2 동시에 읽기)", total(r1), total(r2));
    // r1, r2 는 여기서 마지막으로 쓰였습니다. NLL 덕분에 빌림이 여기서 끝납니다.

    // 2) 가변 참조: 빌려준 동안에는 그 하나만 접근할 수 있습니다.
    apply_discount(&mut cart, 10);
    println!("2) 10% 할인 후 {cart:?}");

    // 3) NLL(Non-Lexical Lifetimes): 빌림은 블록 끝이 아니라 "마지막 사용"까지입니다.
    let first = &cart[0];
    println!("3) 첫 상품 {first}원");
    cart.push(1_000); // first 를 더 쓰지 않으므로 OK
    println!("   push 후 {cart:?}");

    // 4) 2단계 빌림(two-phase borrow): cart.push(cart.len()) 같은 코드도 허용됩니다.
    //    인자 cart.len() 을 먼저 평가하고, 그다음 가변 빌림이 활성화됩니다.
    let mut ids = vec![100, 101];
    ids.push(ids.len() as u32 + 100);
    println!("4) {ids:?}");

    // 5) 참조를 돌려주는 함수: 원소를 복사하지 않고 가리킵니다.
    let names = vec![String::from("kim"), String::from("seo-yeon"), String::from("lee")];
    let longest = longest_name(&names);
    println!("5) 가장 긴 이름 {longest} — 원소와 같은 주소? {}", std::ptr::eq(longest, &names[1]));

    // 6) 참조 자체는 Copy 입니다. &T 를 여러 변수에 대입해도 이동하지 않습니다.
    let a = &names;
    let b = a;
    println!("6) a.len()={}, b.len()={} — 공유 참조는 복사됩니다", a.len(), b.len());

    // 7) std::mem::take: &mut 뒤에서 값을 꺼내 오고 빈 값(Default)을 남깁니다.
    let mut backlog = vec![String::from("A-1"), String::from("A-2")];
    let taken = take_all(&mut backlog);
    println!("7) 꺼낸 것 {taken:?}, 남은 것 {backlog:?}");
}

fn take_all(backlog: &mut Vec<String>) -> Vec<String> {
    std::mem::take(backlog) // *backlog 를 빈 Vec 으로 바꾸고 원래 값을 돌려줌. 할당 없음.
}
