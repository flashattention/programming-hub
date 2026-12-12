// impl 블록과 메서드 receiver: &self, &mut self, self, 연관 함수, 소비형 빌더
// 호출 뒤에 원래 값을 쓸 수 있는지가 receiver 에 따라 어떻게 달라지는지 봅니다.

#[derive(Debug, Clone, PartialEq)]
struct CartItem {
    sku: String,
    unit_price: u32,
    quantity: u32,
}

impl CartItem {
    // 연관 함수: self 가 없습니다. CartItem::new(...) 로 호출합니다.
    fn new(sku: &str, unit_price: u32) -> Self {
        Self {
            sku: sku.to_string(),
            unit_price,
            quantity: 1,
        }
    }

    // &self: 읽기만 하므로 여러 번 호출해도 값이 이동하지 않습니다.
    fn subtotal(&self) -> u32 {
        self.unit_price * self.quantity
    }

    // &mut self: 필드를 고칩니다. 호출한 쪽의 값이 실제로 바뀝니다.
    fn add(&mut self, n: u32) {
        self.quantity += n;
    }

    // self: 값을 소비합니다. 호출 뒤 원래 변수는 이동되어 사용할 수 없습니다.
    fn into_line(self) -> String {
        format!("{} x {} = {}원", self.sku, self.quantity, self.subtotal())
    }

    // 소비형 빌더: self 를 받아 고친 뒤 돌려줍니다.
    fn with_quantity(mut self, quantity: u32) -> Self {
        self.quantity = quantity;
        self
    }
}

// 같은 타입에 impl 블록을 여러 번 쓸 수 있습니다.
impl CartItem {
    fn unit_price_with_tax(&self, tax_percent: u32) -> u32 {
        self.unit_price * (100 + tax_percent) / 100
    }

    fn is_empty(&self) -> bool {
        self.quantity == 0
    }
}

fn main() {
    let mut item = CartItem::new("KB-01", 39_000);
    println!("1) {} / 수량 {} / 합계 {}", item.sku, item.quantity, item.subtotal());

    item.add(2);
    println!("2) add(2) 후 수량 {} / 합계 {}", item.quantity, item.subtotal());

    // 소비형 빌더 체이닝
    let gift = CartItem::new("GIFT-1", 0).with_quantity(2);
    println!("3) 선물: {:?}", gift);

    // into_line 은 gift 를 소비하므로 clone 을 넘겨 원본을 살려 둡니다.
    println!("4) {}", gift.clone().into_line());
    println!("   into_line 뒤에도 gift 사용 가능: {:?}", gift);

    // 연관 함수는 타입 이름으로 호출합니다.
    let empty = CartItem::new("EMPTY-1", 1_000).with_quantity(0);
    println!("5) 빈 항목? {} / 세금 포함 단가 {}", empty.is_empty(), gift.unit_price_with_tax(10));

    // &mut 메서드는 같은 값에 동시에 두 개를 만들 수 없습니다.
    // 아래 코드의 주석을 풀면 E0499 가 납니다.
    // let a = &mut item;
    // let b = &mut item;
    // a.add(1);
    // b.add(1);
    println!("6) 최종 항목: {:?}", item);
}
