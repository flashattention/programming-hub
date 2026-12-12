// 정답: 세 가지 macro_rules! 를 완성하세요.
//
// 아래 매크로는 지금 컴파일은 되지만 결과가 틀려서 자가 채점에서 실패합니다.
// 채점 구역은 바꾸지 마세요.
//
// 1. sum_all!
//    - 인자가 없으면 0
//    - 쉼표로 구분된 식을 모두 더한 값을 식으로 돌려줍니다.
//    - 마지막 쉼표를 허용합니다.
//    - 예: sum_all!(), sum_all!(1), sum_all!(1, 2 + 3, 4)
//
// 2. make_map!
//    - `key => value` 쌍을 받아 std::collections::HashMap 을 만듭니다.
//    - 마지막 쉼표를 허용하고, 빈 호출은 빈 map 을 만듭니다.
//
// 3. assert_between!
//    - assert_between!(value, low, high) 는 low <= value <= high 가 아니면 패닉합니다.
//    - 실패 메시지에 value·low·high 를 포함해 무엇이 문제인지 알려 주세요.

use std::collections::HashMap;

macro_rules! sum_all {
    () => { 0 };
    ($($value:expr),+ $(,)?) => {{
        let mut total = 0;
        $( total += $value; )+
        total
    }};
}

macro_rules! make_map {
    ($($key:expr => $value:expr),* $(,)?) => {{
        let mut map = HashMap::new();
        $( map.insert($key, $value); )*
        map
    }};
}

macro_rules! assert_between {
    ($value:expr, $low:expr, $high:expr) => {{
        let __value = $value;
        let __low = $low;
        let __high = $high;
        assert!(
            __low <= __value && __value <= __high,
            "값이 범위를 벗어났습니다: value={}, low={}, high={}",
            __value,
            __low,
            __high
        );
    }};
}

fn main() {
    // ---- 자가 채점
    assert_eq!(sum_all!(), 0, "빈 합은 0");
    assert_eq!(sum_all!(7), 7, "한 항목");
    assert_eq!(sum_all!(1, 2, 3), 6, "여러 항목");
    assert_eq!(sum_all!(1, 2 + 3, 4), 10, "식도 항목이 됩니다");
    assert_eq!(sum_all!(10, 20,), 30, "마지막 쉼표 허용");

    let prices: HashMap<&str, i32> = make_map! {
        "KB-01" => 39_000,
        "MS-02" => 15_000,
    };
    assert_eq!(prices.len(), 2, "두 쌍");
    assert_eq!(prices.get("KB-01"), Some(&39_000), "키-값 매핑");
    assert_eq!(prices.get("MS-02"), Some(&15_000), "키-값 매핑 2");

    let single: HashMap<i32, &str> = make_map! { 1 => "one", };
    assert_eq!(single.get(&1), Some(&"one"), "한 쌍과 마지막 쉼표");

    let empty: HashMap<&str, i32> = make_map! {};
    assert!(empty.is_empty(), "빈 map");

    // 범위 안이면 패닉하지 않습니다.
    assert_between!(5, 1, 10);
    assert_between!(1, 1, 1);

    // 범위 밖이면 패닉해야 합니다. 패닉 메시지는 화면에 보이지 않게 잠시 끕니다.
    let previous = std::panic::take_hook();
    std::panic::set_hook(Box::new(|_| {}));

    let too_low = std::panic::catch_unwind(|| assert_between!(0, 1, 3));
    let too_high = std::panic::catch_unwind(|| assert_between!(4, 1, 3));

    std::panic::set_hook(previous);

    assert!(too_low.is_err(), "low 보다 작으면 패닉해야 합니다");
    assert!(too_high.is_err(), "high 보다 크면 패닉해야 합니다");

    println!("✅ 모든 테스트 통과!");
}
