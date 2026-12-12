// 고아 규칙, 뉴타입, blanket impl, 수퍼트레이트
// 현재 크레이트의 트레이트나 타입 중 하나가 있어야 구현할 수 있습니다.

use std::fmt::{self, Display};

// 1) 로컬 트레이트는 외부 타입(String)에도 구현할 수 있습니다.
trait Describe {
    fn describe(&self) -> String;
}

impl Describe for String {
    fn describe(&self) -> String {
        format!("문자열 {}자", self.chars().count())
    }
}

// 2) 로컬 타입은 외부 트레이트(Display)를 구현할 수 있습니다.
struct Wrapper(Vec<u8>);

impl Display for Wrapper {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{} bytes", self.0.len())
    }
}

impl Describe for Wrapper {
    fn describe(&self) -> String {
        format!("바이트 래퍼 {}", self.0.len())
    }
}

// 3) blanket impl: Display 를 구현한 모든 타입에 Loggable 을 제공합니다.
trait Loggable {
    fn log(&self);
}

impl<T: Display> Loggable for T {
    fn log(&self) {
        println!("[log] {self}");
    }
}

// 4) 수퍼트레이트: Named 를 구현하려면 Display 도 필요합니다.
trait Named: Display {
    fn name(&self) -> &str;

    fn announce(&self) -> String {
        format!("{} ({})", self.name(), self)
    }
}

impl Named for Wrapper {
    fn name(&self) -> &str {
        "wrapper"
    }
}

fn show_named<T: Named>(value: &T) {
    println!("  {}", value.announce());
}

fn main() {
    // 1) 외부 타입 + 로컬 트레이트
    let text = String::from("안녕하세요");
    println!("1) {}", text.describe());

    // 2) 뉴타입 + 외부 트레이트
    let wrapper = Wrapper(vec![1, 2, 3]);
    println!("2) Display: {wrapper} / Describe: {}", wrapper.describe());

    // 3) blanket impl 이 자동으로 적용됩니다.
    println!("3) blanket:");
    42.log();
    wrapper.log();
    String::from("문자열").log();

    // 4) 수퍼트레이트
    println!("4) Named:");
    show_named(&wrapper);

    // 5) 뉴타입은 내부 타입의 메서드를 자동으로 노출하지 않습니다.
    // println!("{}", wrapper.len()); // 메서드 없음 — 필요하면 직접 구현
    println!("5) 내부 길이: {}", wrapper.0.len());

    // 6) 같은 타입에 같은 트레이트를 두 번 구현할 수 없습니다(일관성).
    // impl Describe for Wrapper { ... } // E0119
}
