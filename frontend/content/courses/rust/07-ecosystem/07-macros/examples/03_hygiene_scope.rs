// 위생(hygiene)과 스코프를 확인합니다.
//
// macro_rules! 로 정의한 식별자와 호출한 쪽의 식별자는 서로 다른 문법적 문맥을 가집니다.
// 그래서 매크로 내부의 `value` 가 호출자의 `value` 를 가리지 않습니다.

macro_rules! with_temp {
    ($body:expr) => {{
        let value = 100;
        $body
    }};
}

// 호출자 변수와 이름이 같아도 안전합니다.
macro_rules! double_caller {
    ($name:ident) => {
        $name * 2
    };
}

// $crate 는 매크로가 정의된 크레이트를 가리킵니다.
// 다른 크레이트에서 매크로를 쓸 때 경로를 올바르게 찾기 위해 사용합니다.
macro_rules! make_vec {
    ($($value:expr),* $(,)?) => {
        $crate::__private_vec![$($value),*]
    };
}

// 보조 매크로는 공개하지 않습니다. 실제 라이브러리에서는 hidden 모듈에 둡니다.
#[doc(hidden)]
#[macro_export]
macro_rules! __private_vec {
    ($($value:expr),* $(,)?) => {
        vec![$($value),*]
    };
}

macro_rules! vec_of_strings {
    ($($value:expr),* $(,)?) => {
        vec![$(String::from($value)),*]
    };
}

fn main() {
    let value = 7;
    let result = with_temp!(value);
    assert_eq!(result, 7, "매크로 내부 value 가 아니라 호출자의 value 를 씁니다");
    assert_eq!(value, 7, "호출자 변수는 바뀌지 않습니다");

    let number = 21;
    assert_eq!(double_caller!(number), 42);
    assert_eq!(number, 21, "매크로는 복사만 하고 이동시키지 않습니다");

    let items = vec_of_strings!("주문", "배송", "취소");
    assert_eq!(items, vec!["주문", "배송", "취소"]);

    // 매크로 정의는 텍스트 순서를 따릅니다. 아래 주석을 풀면 컴파일 오류가 납니다.
    // later!();

    println!("✅ 위생과 스코프 확인 완료");
}

// 이 매크로는 main 이후에 정의되어 main 에서 사용할 수 없습니다.
// macro_rules! later { () => { println!("later"); }; }
