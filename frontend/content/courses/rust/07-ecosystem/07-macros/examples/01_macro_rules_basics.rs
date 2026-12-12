// macro_rules! 의 기본 형태입니다.
//
// 매크로는 "코드를 받아 코드를 돌려주는 함수"입니다.
// $x:expr 처럼 조각의 종류를 지정하고, 반복은 $(...)* 로 씁니다.

// 식 하나를 받아 제곱합니다. 괄호로 감싸 연산자 우선순위 문제를 막습니다.
macro_rules! square {
    ($x:expr) => {
        ($x) * ($x)
    };
}

// 여러 인자를 받아 합칩니다. 빈 경우와 하나 이상인 경우를 나눕니다.
macro_rules! sum_all {
    () => { 0 };
    ($($value:expr),+ $(,)?) => {{
        let mut total = 0;
        $( total += $value; )+
        total
    }};
}

// HashMap 리터럴을 만듭니다.
macro_rules! map {
    ($($key:expr => $value:expr),* $(,)?) => {{
        let mut map = std::collections::HashMap::new();
        $( map.insert($key, $value); )*
        map
    }};
}

// 로그 태그를 대문자로 출력합니다. stringify! 는 토큰을 문자열로 바꿉니다.
macro_rules! tagged {
    ($tag:ident, $($arg:tt)*) => {
        println!("[{}] {}", stringify!($tag).to_uppercase(), format!($($arg)*))
    };
}

fn main() {
    assert_eq!(square!(4), 16);
    assert_eq!(square!(1 + 2), 9);
    assert_eq!(sum_all!(), 0);
    assert_eq!(sum_all!(1), 1);
    assert_eq!(sum_all!(1, 2, 3,), 6);

    let prices = map! {
        "KB-01" => 39_000,
        "MS-02" => 15_000,
    };
    assert_eq!(prices.len(), 2);
    assert_eq!(prices["KB-01"], 39_000);

    let empty: std::collections::HashMap<&str, i32> = map! {};
    assert!(empty.is_empty());

    tagged!(info, "주문 {}건 처리", 3);
    tagged!(warn, "재고 {}개 남음", 2);

    println!("✅ 기본 macro_rules! 확인 완료");
}
