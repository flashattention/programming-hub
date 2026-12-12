// 제네릭 함수: 하나의 구현으로 여러 타입을 처리합니다.
// 타입 추론, 터보피시, 트레이트 바운드, 단형화를 확인합니다.

use std::any::type_name;
use std::fmt::Display;

// T 는 비교(PartialOrd)와 복사(Copy)가 가능해야 합니다.
fn largest<T: PartialOrd + Copy>(values: &[T]) -> Option<T> {
    let mut best = *values.first()?;
    for value in &values[1..] {
        if *value > best {
            best = *value;
        }
    }
    Some(best)
}

fn min_max<T: PartialOrd + Copy>(values: &[T]) -> Option<(T, T)> {
    let first = *values.first()?;
    let (mut min, mut max) = (first, first);
    for &value in &values[1..] {
        if value < min {
            min = value;
        }
        if value > max {
            max = value;
        }
    }
    Some((min, max))
}

fn total<T: Copy + Into<i64>>(values: &[T]) -> i64 {
    let mut sum = 0;
    for value in values {
        sum += (*value).into();
    }
    sum
}

fn first_or<T: Clone>(values: &[T], fallback: T) -> T {
    values.first().cloned().unwrap_or(fallback)
}

fn print_all<T: Display>(values: &[T]) {
    let text: Vec<String> = values.iter().map(|v| v.to_string()).collect();
    println!("   [{}]", text.join(", "));
}

fn main() {
    // 1) 같은 함수가 정수·실수·문자열에서 동작합니다.
    println!("1) largest i32 = {:?}", largest(&[3, 9, 2]));
    println!("   largest f64 = {:?}", largest(&[1.5, 2.5, 0.5]));
    println!("   largest str = {:?}", largest(&["apple", "cherry", "banana"]));
    println!("   largest 빈 슬라이스 = {:?}", largest::<i32>(&[]));

    // 2) 타입 추론과 터보피시
    let inferred: Vec<i32> = Vec::new();
    let explicit = Vec::<u8>::new();
    println!(
        "2) inferred={} / explicit={}",
        type_name_of(&inferred),
        type_name_of(&explicit)
    );

    // 3) min_max
    println!("3) i32 = {:?}", min_max(&[3, 1, 9, 4]));
    println!("   f64 = {:?}", min_max(&[2.5, -1.0, 3.5]));
    println!("   하나 = {:?}", min_max(&[7]));

    // 4) Into 바운드로 정수 타입을 합칩니다.
    println!("4) u8 합 = {}", total(&[1u8, 2, 3]));
    println!("   i32 합 = {}", total(&[-5i32, 10, 20]));

    // 5) Clone 바운드
    let names: Vec<String> = vec![String::from("kim")];
    println!("5) first_or = {:?}", first_or(&names, String::from("guest")));
    println!("   빈 슬라이스 = {:?}", first_or(&Vec::<String>::new(), String::from("guest")));

    // 6) Display 바운드
    print_all(&[1, 2, 3]);
    print_all(&["가", "나"]);

    // 7) 단형화: 같은 함수라도 타입마다 별도 인스턴스가 만들어집니다.
    println!("7) largest::<i32> = {}", type_name::<fn(&[i32]) -> Option<i32>>());
}

fn type_name_of<T>(value: &T) -> &'static str {
    let _ = value;
    type_name::<T>()
}
