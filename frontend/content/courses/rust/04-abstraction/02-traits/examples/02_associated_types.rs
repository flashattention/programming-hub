// 연관 타입과 연관 상수: 구현마다 하나로 정해지는 타입을 표현합니다.

trait Parser {
    type Output;
    const NAME: &'static str;

    fn parse(&self, raw: &str) -> Option<Self::Output>;

    fn parser_name(&self) -> &'static str {
        Self::NAME
    }
}

struct NumberParser;
struct CsvParser;
struct BoolParser;

impl Parser for NumberParser {
    type Output = u32;
    const NAME: &'static str = "number";

    fn parse(&self, raw: &str) -> Option<Self::Output> {
        raw.trim().parse().ok()
    }
}

impl Parser for CsvParser {
    type Output = Vec<String>;
    const NAME: &'static str = "csv";

    fn parse(&self, raw: &str) -> Option<Self::Output> {
        if raw.trim().is_empty() {
            None
        } else {
            Some(raw.split(',').map(|part| part.trim().to_string()).collect())
        }
    }
}

impl Parser for BoolParser {
    type Output = bool;
    const NAME: &'static str = "bool";

    fn parse(&self, raw: &str) -> Option<Self::Output> {
        match raw.trim().to_ascii_lowercase().as_str() {
            "true" | "yes" | "1" => Some(true),
            "false" | "no" | "0" => Some(false),
            _ => None,
        }
    }
}

// Output 을 고정한 바운드
fn first_number<P>(parser: &P, rows: &[&str]) -> Option<u32>
where
    P: Parser<Output = u32>,
{
    rows.iter().find_map(|row| parser.parse(row))
}

// 연관 타입을 그대로 반환
fn parse_all<P: Parser>(parser: &P, rows: &[&str]) -> Vec<P::Output> {
    rows.iter().filter_map(|row| parser.parse(row)).collect()
}

// 저장소: 아이템 타입이 구현마다 다릅니다.
trait Store {
    type Item;

    fn items(&self) -> &[Self::Item];

    fn count(&self) -> usize {
        self.items().len()
    }
}

struct InMemoryStore {
    rows: Vec<String>,
}

impl Store for InMemoryStore {
    type Item = String;

    fn items(&self) -> &[Self::Item] {
        &self.rows
    }
}

fn main() {
    // 1) 같은 트레이트, 다른 Output
    let number = NumberParser;
    let csv = CsvParser;
    let boolean = BoolParser;

    println!("1) number: {:?}", number.parse("42"));
    println!("   csv: {:?}", csv.parse("a, b, c"));
    println!("   bool: {:?}", boolean.parse("YES"));

    // 2) 연관 상수
    println!(
        "2) names: {} / {} / {}",
        number.parser_name(),
        csv.parser_name(),
        boolean.parser_name()
    );

    // 3) Output 을 고정한 제네릭
    let rows = ["x", "7", "9"];
    println!("3) first_number = {:?}", first_number(&number, &rows));
    println!("   parse_all number = {:?}", parse_all(&number, &rows));

    // 4) Output 타입이 호출자에게 추론됩니다.
    let booleans: Vec<bool> = parse_all(&boolean, &["true", "x", "0"]);
    println!("4) booleans = {booleans:?}");

    // 5) Store 의 연관 타입
    let store = InMemoryStore { rows: vec![String::from("a"), String::from("b")] };
    println!("5) count = {}, items = {:?}", store.count(), store.items());

    // 6) 연관 타입이 있는 트레이트도 바운드로 쓸 수 있습니다.
    fn first_item<S: Store>(store: &S) -> Option<&S::Item> {
        store.items().first()
    }
    println!("6) first_item = {:?}", first_item(&store));
}
