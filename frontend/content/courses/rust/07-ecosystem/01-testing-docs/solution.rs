// 정답: 주문 CSV 한 줄을 파싱하고 합계를 구하는 코드를 완성하세요.
//
// 배송 관리 시스템에서 다음과 같은 주문 내역을 받았다고 가정합니다.
//
//   "KB-01,2,39000"
//   "MS-02,1,15000"
//
// 형식은 `SKU,수량,단가` 이며 공백이 섞여 있어도 됩니다.
// 아래 함수를 완성하면 자가 채점이 통과합니다. 채점 구역은 바꾸지 마세요.
//
// 1. InvoiceLine::new 는 sku·quantity·unit_cents 를 그대로 담습니다.
// 2. parse_line
//    - 쉼표로 정확히 세 조각이어야 합니다. 아니면 Err.
//    - sku 는 앞뒤 공백을 제거하고 비어 있으면 Err.
//    - 수량은 u32 로 파싱하고 0이면 Err.
//    - 단가는 u32 로 파싱합니다. 실패하면 Err.
//    - 오류 메시지는 자유롭게 정하되, 어떤 입력이 문제인지 담아 주세요.
// 3. line_total 은 수량 × 단가를 u32 로 계산합니다.
// 4. invoice_total 은 모든 줄의 합계를 더합니다. 빈 목록은 0원입니다.

#[derive(Debug, Clone, PartialEq, Eq)]
struct InvoiceLine {
    sku: String,
    quantity: u32,
    unit_cents: u32,
}

impl InvoiceLine {
    fn new(sku: &str, quantity: u32, unit_cents: u32) -> Self {
        Self {
            sku: sku.to_string(),
            quantity,
            unit_cents,
        }
    }
}

fn parse_line(raw: &str) -> Result<InvoiceLine, String> {
    let parts: Vec<&str> = raw.split(',').collect();
    if parts.len() != 3 {
        return Err(format!(
            "쉼표로 구분된 세 값이 필요합니다. 입력: {raw:?}, 조각 수: {}",
            parts.len()
        ));
    }

    let sku = parts[0].trim();
    if sku.is_empty() {
        return Err(String::from("SKU 가 비어 있습니다"));
    }

    let quantity = parts[1]
        .trim()
        .parse::<u32>()
        .map_err(|e| format!("수량을 숫자로 읽을 수 없습니다: {e}"))?;
    if quantity == 0 {
        return Err(String::from("수량은 1 이상이어야 합니다"));
    }

    let unit_cents = parts[2]
        .trim()
        .parse::<u32>()
        .map_err(|e| format!("단가를 숫자로 읽을 수 없습니다: {e}"))?;

    Ok(InvoiceLine::new(sku, quantity, unit_cents))
}

fn line_total(line: &InvoiceLine) -> u32 {
    line.quantity * line.unit_cents
}

fn invoice_total(lines: &[InvoiceLine]) -> u32 {
    lines.iter().map(line_total).sum()
}

fn main() {
    // ---- 자가 채점
    let line = parse_line(" KB-01 , 2 , 39000 ").expect("정상 입력은 파싱되어야 합니다");
    assert_eq!(line, InvoiceLine::new("KB-01", 2, 39_000), "parse_line: 공백 제거와 필드 순서");
    assert_eq!(line_total(&line), 78_000, "line_total: 수량 × 단가");

    let second = parse_line("MS-02,1,15000").expect("정상 입력");
    let total = invoice_total(&[line.clone(), second]);
    assert_eq!(total, 93_000, "invoice_total: 두 줄 합계");
    assert_eq!(invoice_total(&[]), 0, "invoice_total: 빈 목록은 0원");
    assert_eq!(line_total(&InvoiceLine::new("GIFT", 3, 0)), 0, "line_total: 0원 상품");

    assert!(parse_line("KB-01,2").is_err(), "parse_line: 조각이 2개면 오류");
    assert!(parse_line("KB-01,2,100,extra").is_err(), "parse_line: 조각이 4개면 오류");
    assert!(parse_line("   ,2,100").is_err(), "parse_line: 빈 SKU 는 오류");
    assert!(parse_line("KB-01,0,100").is_err(), "parse_line: 수량 0은 오류");
    assert!(parse_line("KB-01,two,100").is_err(), "parse_line: 숫자가 아닌 수량은 오류");
    assert!(parse_line("KB-01,2,abc").is_err(), "parse_line: 숫자가 아닌 단가는 오류");

    println!("✅ 모든 테스트 통과!");
}
