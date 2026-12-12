// 트레이트 바운드와 where 절, impl Trait 인자
// 바운드는 "이 제네릭 타입이 실제로 쓰는 연산"만 나열합니다.

use std::fmt::Display;

// 바운드가 두 개 이상이면 where 절이 읽기 쉽습니다.
fn top_two<T>(values: &[T]) -> Option<(T, T)>
where
    T: PartialOrd + Copy,
{
    let mut iter = values.iter().copied();
    let first = iter.next()?;
    let second = iter.next()?;
    let (mut max1, mut max2) = if first >= second { (first, second) } else { (second, first) };

    for value in iter {
        if value > max1 {
            max2 = max1;
            max1 = value;
        } else if value > max2 {
            max2 = value;
        }
    }
    Some((max1, max2))
}

fn print_all<T: Display>(values: &[T]) {
    for value in values {
        print!("{value} ");
    }
    println!();
}

// impl Trait 인자: <T: Display> 의 축약입니다.
fn join_with_dash(values: &[impl Display]) -> String {
    values
        .iter()
        .map(|v| v.to_string())
        .collect::<Vec<_>>()
        .join("-")
}

fn sum_ints<T>(values: &[T]) -> i64
where
    T: Copy + Into<i64>,
{
    values.iter().map(|v| (*v).into()).sum()
}

fn describe<T>(label: &str, value: &T) -> String
where
    T: Display + DebugBound,
{
    format!("{label}: {} ({:?})", value, value)
}

// 로컬 트레이트로 Debug 와 Display 를 함께 요구하는 별칭을 만들 수 있습니다.
trait DebugBound: std::fmt::Debug {}
impl<T: std::fmt::Debug> DebugBound for T {}

fn main() {
    // 1) where 절이 있는 제네릭
    println!("1) top_two i32 = {:?}", top_two(&[3, 9, 2, 7, 5]));
    println!("   top_two 하나 = {:?}", top_two(&[7]));
    println!("   top_two empty = {:?}", top_two::<i32>(&[]));

    // 2) Display 바운드
    print_all(&[1, 2, 3]);
    print_all(&["가", "나", "다"]);

    // 3) impl Trait 인자
    println!("2) join = {}", join_with_dash(&["a", "b", "c"]));
    println!("   join numbers = {}", join_with_dash(&[1, 2, 3]));

    // 4) 여러 바운드 조합
    println!("3) sum u8 = {}", sum_ints(&[1u8, 2, 3]));
    println!("   sum i32 = {}", sum_ints(&[-1i32, 5]));
    println!("4) describe = {}", describe("score", &42));

    // 5) 바운드가 없으면 컴파일되지 않는 예 (주석)
    // fn broken<T>(values: &[T]) -> T { values[0] } // T: Copy 가 없어 이동 불가
    // fn broken2<T>(a: T, b: T) -> bool { a > b }  // T: PartialOrd 가 없어 비교 불가
}
