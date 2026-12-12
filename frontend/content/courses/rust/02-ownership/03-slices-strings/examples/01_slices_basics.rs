// 슬라이스: 컬렉션의 "연속된 일부"를 빌리는 참조
// &[T] 는 (시작 주소, 길이) 두 칸짜리 참조입니다. &str 은 UTF-8 바이트의 슬라이스입니다.

// &[u32] 를 받으면 Vec, 배열, 그 일부를 모두 받을 수 있습니다.
fn sum(amounts: &[u32]) -> u32 {
    let mut total = 0;
    for a in amounts {
        total += a;
    }
    total
}

// &str 을 받으면 String, 문자열 리터럴, 그 일부를 모두 받을 수 있습니다.
fn shout(s: &str) -> String {
    s.to_uppercase()
}

fn main() {
    // 1) 슬라이스 만들기: 범위로 일부를 빌립니다. 복사가 아닙니다.
    let daily = vec![120, 80, 300, 45, 210, 99, 150];
    let weekdays = &daily[0..5]; // 0,1,2,3,4
    let weekend = &daily[5..]; // 5 부터 끝까지
    println!("1) 평일 {weekdays:?} 합계 {}, 주말 {weekend:?} 합계 {}", sum(weekdays), sum(weekend));
    println!("   weekdays 가 daily 의 힙을 그대로 가리키나? {}", weekdays.as_ptr() == daily.as_ptr());

    // 2) 한 함수가 여러 타입을 받습니다: &Vec<u32> → &[u32] 로 자동 변환(deref coercion)
    let arr = [1, 2, 3];
    println!("2) Vec 전체 {}, 배열 {}, 일부 {}", sum(&daily), sum(&arr), sum(&daily[1..3]));

    // 3) &str 도 마찬가지: &String → &str 자동 변환
    let owned = String::from("refund requested");
    println!("3) {} / {} / {}", shout("literal"), shout(&owned), shout(&owned[..6]));

    // 4) 크기: 슬라이스 참조는 (주소, 길이) 16바이트, 일반 참조는 8바이트
    println!(
        "4) &[u32]={}B, &str={}B, &Vec<u32>={}B, &String={}B, String={}B",
        size_of::<&[u32]>(),
        size_of::<&str>(),
        size_of::<&Vec<u32>>(),
        size_of::<&String>(),
        size_of::<String>()
    );

    // 5) 슬라이스의 유용한 메서드
    println!("5) first={:?}, last={:?}, len={}", daily.first(), daily.last(), daily.len());
    let (head, tail) = daily.split_at(3);
    println!("   split_at(3): {head:?} | {tail:?}");
    for chunk in daily.chunks(3) {
        println!("   3일씩 묶음: {chunk:?}");
    }
    let mut ups = 0;
    for w in daily.windows(2) {
        // 연속된 두 날을 겹쳐서 봅니다
        if w[1] > w[0] {
            ups += 1;
        }
    }
    println!("   전날보다 늘어난 날: {ups}일");
    println!("   get(10) = {:?} (범위 밖이어도 패닉 대신 None)", daily.get(10));

    // 6) 가변 슬라이스: 일부만 빌려서 고치기
    let mut prices = vec![10_000, 20_000, 30_000, 40_000];
    let tail = &mut prices[2..];
    for p in tail.iter_mut() {
        *p = *p / 2; // 뒤쪽 절반만 50% 할인
    }
    println!("6) 뒤 절반 할인 {prices:?}");

    // 7) split_at_mut: 겹치지 않는 두 조각을 동시에 가변으로 빌리기
    let (left, right) = prices.split_at_mut(2);
    left[0] += right[0];
    println!("7) 2번 칸 값을 0번 칸에 더함 {prices:?}");
}
