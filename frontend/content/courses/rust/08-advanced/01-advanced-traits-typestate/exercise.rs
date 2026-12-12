// 실습: 송장(invoice)을 타입 상태로 관리하고 금액을 뉴타입으로 감싸기
//
// 지금 코드는 컴파일은 되지만 자가 채점에서 실패합니다. TODO 를 채우세요.
// 트레이트·구조체 시그니처와 채점 구역은 바꾸지 마세요.
//
// 1. with_commas(n): 세 자리마다 쉼표를 넣은 문자열. 12300 → "12,300"
// 2. Display for Cents: 원 단위로 바꾸고 "원"을 붙입니다. 12300 cents → "123원"
//    (테스트는 from_won 으로 만든 값만 사용합니다. from_won(12300) → "12,300원")
// 3. Invoice::<S>::total(): 모든 line 의 합계
// 4. Invoice::<Draft>::issue(): line 이 하나도 없으면 Err("청구 항목이 없습니다")
// 5. Invoice::<Issued>::pay(paid): 총액보다 적으면 Err("결제 금액이 부족합니다"),
//    많으면 Err("결제 금액이 총액을 초과합니다"), 같으면 Invoice<Paid> 로 전이
// 6. Invoice::<Paid>::receipt(): "INV-2026-001 | 12,300원 결제 완료" 형식
//
// 힌트: 상태 전이는 self 를 소비하고 새 PhantomData 를 채워 반환합니다.

use std::fmt;
use std::marker::PhantomData;
use std::ops::Add;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct Cents(u64);

impl Cents {
    fn from_won(won: u64) -> Self {
        Cents(won * 100)
    }

    fn won(self) -> u64 {
        self.0 / 100
    }
}

impl Add for Cents {
    type Output = Cents;

    fn add(self, rhs: Cents) -> Cents {
        Cents(self.0 + rhs.0)
    }
}

fn with_commas(n: u64) -> String {
    // TODO: 세 자리 콤마
    n.to_string()
}

impl fmt::Display for Cents {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        // TODO: with_commas(self.won()) + "원"
        write!(f, "{}원", self.won())
    }
}

trait StateLabel {
    const LABEL: &'static str;
}

#[derive(Debug)]
struct Draft;
#[derive(Debug)]
struct Issued;
#[derive(Debug)]
struct Paid;

impl StateLabel for Draft {
    const LABEL: &'static str = "작성 중";
}

impl StateLabel for Issued {
    const LABEL: &'static str = "발급됨";
}

impl StateLabel for Paid {
    const LABEL: &'static str = "결제 완료";
}

#[derive(Debug)]
struct Invoice<S> {
    number: String,
    lines: Vec<Cents>,
    state: PhantomData<S>,
}

impl<S> Invoice<S> {
    fn number(&self) -> &str {
        &self.number
    }

    fn total(&self) -> Cents {
        // TODO: lines 의 합계
        Cents(0)
    }

    fn label(&self) -> &'static str
    where
        S: StateLabel,
    {
        S::LABEL
    }
}

impl Invoice<Draft> {
    fn new(number: &str) -> Self {
        Self {
            number: number.to_string(),
            lines: Vec::new(),
            state: PhantomData,
        }
    }

    fn add_line(mut self, amount: Cents) -> Self {
        self.lines.push(amount);
        self
    }

    fn issue(self) -> Result<Invoice<Issued>, String> {
        // TODO: 빈 송장 거부
        Ok(Invoice {
            number: self.number,
            lines: self.lines,
            state: PhantomData,
        })
    }
}

impl Invoice<Issued> {
    fn pay(self, paid: Cents) -> Result<Invoice<Paid>, String> {
        // TODO: 총액과 비교해 전이 또는 Err
        let _ = paid;
        Ok(Invoice {
            number: self.number,
            lines: self.lines,
            state: PhantomData,
        })
    }
}

impl Invoice<Paid> {
    fn receipt(&self) -> String {
        // TODO: "번호 | 금액 결제 완료"
        String::new()
    }
}

fn stub_guard() {
    // 시그니처가 바뀌지 않았는지 확인하는 용도입니다. 직접 쓰지 마세요.
    let _ = Invoice::<Draft>::new("X").label();
}

fn main() {
    stub_guard();

    // ---- 자가 채점
    assert_eq!(with_commas(0), "0", "with_commas: 0");
    assert_eq!(with_commas(999), "999", "with_commas: 세 자리 미만");
    assert_eq!(with_commas(1_000), "1,000", "with_commas: 네 자리");
    assert_eq!(with_commas(12_300), "12,300", "with_commas: 다섯 자리");
    assert_eq!(
        with_commas(1_234_567),
        "1,234,567",
        "with_commas: 일곱 자리"
    );

    assert_eq!(
        Cents::from_won(12_300).to_string(),
        "12,300원",
        "Display: 원 단위와 콤마"
    );
    assert_eq!(
        Cents::from_won(999).to_string(),
        "999원",
        "Display: 세 자리 미만"
    );

    let draft = Invoice::<Draft>::new("INV-2026-001")
        .add_line(Cents::from_won(10_000))
        .add_line(Cents::from_won(2_300));
    assert_eq!(draft.total(), Cents::from_won(12_300), "total: 합계");
    assert_eq!(draft.number(), "INV-2026-001", "number");
    assert_eq!(draft.label(), "작성 중", "label: Draft");

    let issued = draft.issue().expect("항목이 있으면 발급되어야 합니다");
    assert_eq!(issued.label(), "발급됨", "label: Issued");
    assert_eq!(issued.total(), Cents::from_won(12_300), "issue 후 금액 유지");

    let empty = Invoice::<Draft>::new("INV-EMPTY").issue();
    assert!(empty.is_err(), "issue: 빈 송장은 실패해야 합니다");
    assert!(
        empty.unwrap_err().contains("항목"),
        "issue: 오류 메시지에 '항목'이 들어가야 합니다"
    );

    let short = Invoice::<Draft>::new("INV-2026-002")
        .add_line(Cents::from_won(5_000))
        .issue()
        .unwrap();
    let short_err = short.pay(Cents::from_won(4_000)).unwrap_err();
    assert!(
        short_err.contains("부족"),
        "pay: 부족한 결제는 '부족'을 알려야 합니다"
    );

    let over = Invoice::<Draft>::new("INV-2026-003")
        .add_line(Cents::from_won(5_000))
        .issue()
        .unwrap();
    let over_err = over.pay(Cents::from_won(6_000)).unwrap_err();
    assert!(
        over_err.contains("초과"),
        "pay: 초과 결제는 '초과'를 알려야 합니다"
    );

    let paid = Invoice::<Draft>::new("INV-2026-001")
        .add_line(Cents::from_won(10_000))
        .add_line(Cents::from_won(2_300))
        .issue()
        .unwrap()
        .pay(Cents::from_won(12_300))
        .expect("정확한 금액은 결제되어야 합니다");
    assert_eq!(paid.label(), "결제 완료", "label: Paid");
    assert_eq!(
        paid.receipt(),
        "INV-2026-001 | 12,300원 결제 완료",
        "receipt: 형식"
    );

    println!("✅ 모든 테스트 통과!");
}
