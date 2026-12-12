// 반복($(...))으로 여러 항목을 한 번에 처리하고, 매크로로 타입과 impl 을 생성합니다.
//
// 매크로는 컴파일 타임에 펼쳐지므로 런타임 비용이 없습니다.
// 대신 펼친 코드가 커지면 바이너리 크기와 컴파일 시간이 늘어납니다.

macro_rules! count {
    () => { 0usize };
    ($head:expr $(, $tail:expr)*) => {
        1 + count!($($tail),*)
    };
}

// enum 과 label·all 메서드를 함께 생성합니다.
macro_rules! define_status {
    ($name:ident { $($variant:ident => $label:literal),+ $(,)? }) => {
        #[derive(Debug, Clone, Copy, PartialEq, Eq)]
        enum $name {
            $($variant),+
        }

        impl $name {
            fn label(self) -> &'static str {
                match self {
                    $(Self::$variant => $label),+
                }
            }

            fn all() -> Vec<Self> {
                vec![$(Self::$variant),+]
            }
        }
    };
}

define_status!(OrderStatus {
    Pending => "결제 대기",
    Paid => "결제 완료",
    Shipped => "배송 중",
    Cancelled => "취소",
});

// 각 항목에 접두사를 붙여 Vec<String> 을 만듭니다.
macro_rules! prefixed {
    ($prefix:expr; $($item:expr),* $(,)?) => {
        vec![$(format!("{}{}", $prefix, $item)),*]
    };
}

fn main() {
    assert_eq!(count!(), 0);
    assert_eq!(count!(1), 1);
    assert_eq!(count!(1, 2, 3), 3);

    assert_eq!(OrderStatus::all().len(), 4);
    assert_eq!(OrderStatus::Paid.label(), "결제 완료");
    assert_eq!(OrderStatus::Shipped.label(), "배송 중");

    let skus = prefixed!("SKU-"; "A1", "B2", "C3");
    assert_eq!(skus, vec!["SKU-A1", "SKU-B2", "SKU-C3"]);

    // 매크로가 만든 타입도 평범한 타입처럼 쓸 수 있습니다.
    let statuses: Vec<&str> = OrderStatus::all().into_iter().map(OrderStatus::label).collect();
    assert_eq!(statuses[0], "결제 대기");

    println!("✅ 반복과 코드 생성 매크로 확인 완료");
}
