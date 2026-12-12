// 객체 안전성: dyn 으로 쓸 수 있는 트레이트의 조건
// Self: Sized 메서드, 연관 타입을 지정한 dyn, 객체 안전성을 해치는 메서드의 예를 봅니다.

trait Parser {
    type Output;

    fn parse(&self, raw: &str) -> Option<Self::Output>;
    fn name(&self) -> &str;
}

struct NumberParser;
struct ClampedParser;

impl Parser for NumberParser {
    type Output = u32;

    fn parse(&self, raw: &str) -> Option<Self::Output> {
        raw.trim().parse().ok()
    }

    fn name(&self) -> &str {
        "number"
    }
}

impl Parser for ClampedParser {
    type Output = u32;

    fn parse(&self, raw: &str) -> Option<Self::Output> {
        let value: u32 = raw.trim().parse().ok()?;
        Some(value.min(100))
    }

    fn name(&self) -> &str {
        "clamped"
    }
}

trait Formatter {
    fn format(&self, value: &str) -> String;

    // Self: Sized 덕분에 이 메서드는 vtable 에 들어가지 않습니다.
    fn boxed(self) -> Box<dyn Formatter>
    where
        Self: Sized + 'static,
    {
        Box::new(self)
    }
}

struct Upper;
struct Quoted;

impl Formatter for Upper {
    fn format(&self, value: &str) -> String {
        value.to_uppercase()
    }
}

impl Formatter for Quoted {
    fn format(&self, value: &str) -> String {
        format!("\"{value}\"")
    }
}

fn use_parser(parser: &dyn Parser<Output = u32>, raw: &str) -> String {
    match parser.parse(raw) {
        Some(value) => format!("{}: {value}", parser.name()),
        None => format!("{}: 실패", parser.name()),
    }
}

// 객체 안전성을 해치는 트레이트의 예 (컴파일하려면 주석을 해제하지 마세요)
// trait Bad {
//     fn generic<T>(&self, value: T);
//     fn clone_self(&self) -> Self;
//     const LIMIT: usize;
// }

fn main() {
    // 1) 연관 타입을 지정한 dyn
    let parsers: Vec<Box<dyn Parser<Output = u32>>> = vec![
        Box::new(NumberParser),
        Box::new(ClampedParser),
    ];
    for parser in &parsers {
        println!("1) {}", use_parser(parser.as_ref(), "150"));
    }

    // 2) &dyn 으로도 같은 일을 합니다.
    let number = NumberParser;
    let dynamic: &dyn Parser<Output = u32> = &number;
    println!("2) {}", use_parser(dynamic, "42"));

    // 3) Self: Sized 메서드는 구체 타입에서 호출할 수 있습니다.
    let boxed: Box<dyn Formatter> = Upper.boxed();
    println!("3) boxed Upper = {}", boxed.format("hello"));

    // 4) dyn Formatter 컬렉션
    let formatters: Vec<Box<dyn Formatter>> = vec![
        Box::new(Upper),
        Box::new(Quoted),
    ];
    for formatter in &formatters {
        println!("4) {}", formatter.format("hello"));
    }

    // 5) 객체 안전성 덕분에 dyn 은 크기가 정해진 fat pointer 입니다.
    println!(
        "5) &dyn Formatter={}B, Box<dyn Formatter>={}B",
        std::mem::size_of::<&dyn Formatter>(),
        std::mem::size_of::<Box<dyn Formatter>>()
    );

    // 6) dyn Parser 의 실제 구현을 디버깅할 때
    println!(
        "6) parsers[0] 실제 타입: {}",
        std::any::type_name_of_val(&parsers[0])
    );
}
