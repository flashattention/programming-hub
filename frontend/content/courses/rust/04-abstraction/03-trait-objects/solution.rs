// 정답: 트레이트 객체로 포맷터 파이프라인 만들기
//
// 아래 트레이트와 구조체를 완성하세요. 지금 코드는 컴파일은 되지만 출력이 틀려서
// 자가 채점에서 실패합니다. 트레이트 시그니처와 채점 구역은 바꾸지 마세요.
//
// 1. CsvFormatter::format(row)
//    쉼표로 이어 붙입니다. 예) ["A-1", "2"] → "A-1,2"
// 2. JsonFormatter::format(row)
//    {"키":"값",...} 형식. 예) ["A-1", "2"] → {"A-1":"2"}
//    키와 값에 큰따옴표가 들어오는 경우는 테스트하지 않습니다.
// 3. UpperFormatter::format(row)
//    각 조각을 대문자로 바꾸고 "-" 로 잇습니다. 예) ["a", "b"] → "A-B"
// 4. render(formatters, row) -> Vec<String>
//    등록 순서대로 각 포맷터의 결과를 모읍니다.
// 5. find(formatters, name) -> Option<&dyn Formatter>
//    이름이 일치하는 첫 포맷터의 트레이트 객체 참조. 없으면 None.

trait Formatter {
    fn name(&self) -> &str;
    fn format(&self, row: &[&str]) -> String;
}

struct CsvFormatter;
struct JsonFormatter;
struct UpperFormatter;

impl Formatter for CsvFormatter {
    fn name(&self) -> &str {
        "csv"
    }

    fn format(&self, row: &[&str]) -> String {
        row.join(",")
    }
}

impl Formatter for JsonFormatter {
    fn name(&self) -> &str {
        "json"
    }

    fn format(&self, row: &[&str]) -> String {
        let mut out = String::from("{");
        for (index, pair) in row.chunks(2).enumerate() {
            if index > 0 {
                out.push(',');
            }
            let key = pair[0];
            let value = pair.get(1).copied().unwrap_or("");
            out.push_str(&format!("\"{key}\":\"{value}\""));
        }
        out.push('}');
        out
    }
}

impl Formatter for UpperFormatter {
    fn name(&self) -> &str {
        "upper"
    }

    fn format(&self, row: &[&str]) -> String {
        let parts: Vec<String> = row.iter().map(|part| part.to_uppercase()).collect();
        parts.join("-")
    }
}

fn render(formatters: &[Box<dyn Formatter>], row: &[&str]) -> Vec<String> {
    formatters.iter().map(|formatter| formatter.format(row)).collect()
}

fn find<'a>(formatters: &'a [Box<dyn Formatter>], name: &str) -> Option<&'a dyn Formatter> {
    formatters
        .iter()
        .find(|formatter| formatter.name() == name)
        .map(|formatter| formatter.as_ref())
}

fn pipeline() -> Vec<Box<dyn Formatter>> {
    vec![
        Box::new(CsvFormatter),
        Box::new(JsonFormatter),
        Box::new(UpperFormatter),
    ]
}

fn main() {
    // ---- 자가 채점
    assert_eq!(CsvFormatter.format(&["A-1", "2"]), "A-1,2", "CsvFormatter: 쉼표로 연결");
    assert_eq!(CsvFormatter.format(&["x"]), "x", "CsvFormatter: 한 조각");
    assert_eq!(
        JsonFormatter.format(&["A-1", "2"]),
        "{\"A-1\":\"2\"}",
        "JsonFormatter: 키/값 형식"
    );
    assert_eq!(
        JsonFormatter.format(&["sku", "qty"]),
        "{\"sku\":\"qty\"}",
        "JsonFormatter: 키와 값"
    );
    assert_eq!(UpperFormatter.format(&["a", "b"]), "A-B", "UpperFormatter: 대문자 + '-'");
    assert_eq!(UpperFormatter.format(&["hello"]), "HELLO", "UpperFormatter: 한 조각");

    let formatters = pipeline();
    assert_eq!(formatters.len(), 3, "pipeline: 포맷터 세 개");
    let rendered = render(&formatters, &["A-1", "2"]);
    assert_eq!(
        rendered,
        vec!["A-1,2", "{\"A-1\":\"2\"}", "A-1-2"],
        "render: 등록 순서대로 결과를 모아야 합니다"
    );
    assert_eq!(render(&[], &["x"]), Vec::<String>::new(), "render: 빈 파이프라인");

    let json = find(&formatters, "json").unwrap();
    assert_eq!(json.name(), "json", "find: 이름으로 찾기");
    assert_eq!(json.format(&["a", "b"]), "{\"a\":\"b\"}", "find: 찾은 객체로 포맷");
    assert!(find(&formatters, "xml").is_none(), "find: 없는 이름은 None");
    assert!(find(&[], "csv").is_none(), "find: 빈 파이프라인은 None");

    // &dyn Trait 로 직접 호출
    let dynamic: &dyn Formatter = formatters[2].as_ref();
    assert_eq!(dynamic.format(&["a", "b"]), "A-B", "&dyn Formatter 호출");

    println!("✅ 모든 테스트 통과!");
}
