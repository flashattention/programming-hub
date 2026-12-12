// Debug 와 Display: 개발자용 구조 출력과 사용자용 형식
// derive Debug, 수동 Display, 폭·정렬, 민감 정보 가리기를 확인합니다.

use std::fmt;

#[derive(Debug, PartialEq)]
struct Money(u32);

impl fmt::Display for Money {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let text = self.0.to_string();
        let mut reversed = String::new();
        for (index, ch) in text.chars().rev().enumerate() {
            if index > 0 && index % 3 == 0 {
                reversed.push(',');
            }
            reversed.push(ch);
        }
        let grouped: String = reversed.chars().rev().collect();
        write!(f, "{grouped}원")
    }
}

#[derive(Debug)]
struct Order {
    id: u64,
    total: Money,
    items: Vec<String>,
}

struct Token(String);

// 민감 정보는 Debug 에서 가립니다.
impl fmt::Debug for Token {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "Token(***)")
    }
}

fn main() {
    let price = Money(1_234_000);
    println!("1) Display: {price}");
    println!("   Debug: {price:?}");
    println!("   Debug pretty: {price:#?}");

    // 2) 폭·정렬·채우기
    println!("2) [{price:>12}] [{price:<12}] [{price:^12}]");
    println!("   [{price:*^12}]");

    // 3) 구조체의 Debug
    let order = Order {
        id: 7,
        total: Money(39_000),
        items: vec![String::from("A-1"), String::from("B-2")],
    };
    println!("3) {order:?}");
    println!("   {order:#?}");

    // 4) Display 는 to_string() 을 자동으로 제공합니다.
    let text = price.to_string();
    println!("4) to_string = {text}, chars = {}", text.chars().count());

    // 5) 민감 정보 가리기
    let token = Token(String::from("secret-value"));
    println!("5) {token:?}");

    // 6) assert_eq! 도 Debug 를 사용합니다.
    assert_eq!(Money(1_000), Money(1_000));
    println!("6) 비교 통과");
}
