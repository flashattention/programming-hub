// 정답: 송장(invoice)을 타입 상태로 관리하고 금액을 뉴타입으로 감싸기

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
    let digits = n.to_string();
    let mut out = String::with_capacity(digits.len() + digits.len() / 3);
    for (index, ch) in digits.chars().enumerate() {
        if index > 0 && (digits.len() - index) % 3 == 0 {
            out.push(',');
        }
        out.push(ch);
    }
    out
}

impl fmt::Display for Cents {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}원", with_commas(self.won()))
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
        self.lines.iter().copied().fold(Cents(0), |acc, line| acc + line)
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
        if self.lines.is_empty() {
            return Err(String::from("청구 항목이 없습니다"));
        }
        Ok(Invoice {
            number: self.number,
            lines: self.lines,
            state: PhantomData,
        })
    }
}

impl Invoice<Issued> {
    fn pay(self, paid: Cents) -> Result<Invoice<Paid>, String> {
        let total = self.total();
        if paid.0 < total.0 {
            return Err(String::from("결제 금액이 부족합니다"));
        }
        if paid.0 > total.0 {
            return Err(String::from("결제 금액이 총액을 초과합니다"));
        }
        Ok(Invoice {
            number: self.number,
            lines: self.lines,
            state: PhantomData,
        })
    }
}

impl Invoice<Paid> {
    fn receipt(&self) -> String {
        format!("{} | {} 결제 완료", self.number, self.total())
    }
}

fn stub_guard() {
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
