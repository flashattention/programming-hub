// 정답: 장바구니 구조체와 메서드
//
// 아래 타입과 메서드를 완성하세요. 지금 코드는 컴파일은 되지만 계산이 틀려서
// 자가 채점에서 실패합니다. 함수 시그니처와 채점 구역은 바꾸지 마세요.
//
// 1. Item::new(sku, unit_price)
//    수량 1인 항목을 만듭니다.
// 2. Item::with_quantity(self, quantity) -> Self
//    소비형 빌더입니다. 수량을 바꾼 항목을 돌려줍니다.
// 3. Item::subtotal(&self) -> u32
//    단가 × 수량.
// 4. Cart::new(customer)
//    빈 장바구니. 할인율은 0.
// 5. Cart::add(&mut self, item)
//    항목을 뒤에 추가합니다.
// 6. Cart::subtotal(&self) -> u32
//    모든 항목의 subtotal 합계.
// 7. Cart::total(&self) -> u32
//    할인 적용 후 금액. 원 단위에서 내림: subtotal × (100 - discount) / 100.
// 8. Cart::most_expensive(&self) -> Option<&Item>
//    subtotal 이 가장 큰 항목의 참조. 같으면 앞의 항목. 비어 있으면 None.
//    복사본이 아니라 items 안의 원소를 가리켜야 합니다.
// 9. Cart::apply_discount(&mut self, percent)
//    할인율을 설정하되 최대 90까지만 허용합니다(91 이상은 90).
// 10. Cart::merge(&mut self, other: Cart)
//    other 를 소비해 항목을 합칩니다. 같은 sku 는 수량을 더하고, 새 sku 는 뒤에 추가합니다.

#[derive(Debug, Clone, PartialEq)]
struct Item {
    sku: String,
    unit_price: u32,
    quantity: u32,
}

impl Item {
    fn new(sku: &str, unit_price: u32) -> Self {
        Self {
            sku: sku.to_string(),
            unit_price,
            quantity: 1,
        }
    }

    fn with_quantity(mut self, quantity: u32) -> Self {
        self.quantity = quantity;
        self
    }

    fn subtotal(&self) -> u32 {
        self.unit_price * self.quantity
    }
}

#[derive(Debug, Clone, PartialEq)]
struct Cart {
    customer: String,
    items: Vec<Item>,
    discount_percent: u8,
}

impl Cart {
    fn new(customer: &str) -> Self {
        Self {
            customer: customer.to_string(),
            items: Vec::new(),
            discount_percent: 0,
        }
    }

    fn add(&mut self, item: Item) {
        self.items.push(item);
    }

    fn subtotal(&self) -> u32 {
        self.items.iter().map(Item::subtotal).sum()
    }

    fn total(&self) -> u32 {
        self.subtotal() * (100 - self.discount_percent as u32) / 100
    }

    fn most_expensive(&self) -> Option<&Item> {
        // max_by_key 는 같은 최댓값이 여럿이면 마지막을 돌려주므로,
        // '같으면 앞의 것'을 지키려고 직접 순회합니다.
        let mut best: Option<&Item> = None;
        for item in &self.items {
            if best.is_none() || item.subtotal() > best.unwrap().subtotal() {
                best = Some(item);
            }
        }
        best
    }

    fn apply_discount(&mut self, percent: u8) {
        self.discount_percent = percent.min(90);
    }

    fn merge(&mut self, other: Cart) {
        for incoming in other.items {
            if let Some(existing) = self.items.iter_mut().find(|item| item.sku == incoming.sku) {
                existing.quantity += incoming.quantity;
            } else {
                self.items.push(incoming);
            }
        }
    }
}

fn sample_cart() -> Cart {
    let mut cart = Cart::new("kim");
    cart.add(Item::new("A", 1_000).with_quantity(2));
    cart.add(Item::new("B", 2_500));
    cart.add(Item::new("C", 500).with_quantity(4));
    cart
}

fn main() {
    // ---- 자가 채점
    let blank = Cart::new("lee");
    assert_eq!(blank.customer, "lee", "Cart::new: 고객 이름을 저장하세요");
    assert!(blank.items.is_empty(), "Cart::new: 항목은 비어 있어야 합니다");
    assert_eq!(blank.discount_percent, 0, "Cart::new: 할인율은 0이어야 합니다");
    assert_eq!(blank.subtotal(), 0, "Cart::subtotal: 빈 장바구니는 0");
    assert!(blank.most_expensive().is_none(), "Cart::most_expensive: 빈 장바구니는 None");

    let mut cart = sample_cart();
    assert_eq!(cart.items.len(), 3, "Cart::add: 항목 세 개가 들어가야 합니다");
    assert_eq!(cart.items[0].quantity, 2, "Item::with_quantity: 수량이 반영되지 않았습니다");
    assert_eq!(cart.items[0].subtotal(), 2_000, "Item::subtotal: 단가 × 수량이어야 합니다");
    assert_eq!(cart.subtotal(), 6_500, "Cart::subtotal: 2000 + 2500 + 2000 = 6500");

    let top = cart.most_expensive();
    assert!(top.is_some(), "Cart::most_expensive: 항목이 있는데 None 입니다");
    let top = top.unwrap();
    assert_eq!(top.sku, "B", "Cart::most_expensive: subtotal 이 가장 큰 항목은 B(2500)입니다");
    assert!(std::ptr::eq(top, &cart.items[1]), "Cart::most_expensive: items 안의 원소를 가리키는 참조여야 합니다");

    // 같은 subtotal 이면 앞의 항목
    let mut tie = Cart::new("park");
    tie.add(Item::new("FIRST", 1_000).with_quantity(2));
    tie.add(Item::new("SECOND", 2_000));
    assert_eq!(tie.most_expensive().unwrap().sku, "FIRST", "Cart::most_expensive: 같으면 앞의 항목이어야 합니다");

    cart.apply_discount(10);
    assert_eq!(cart.discount_percent, 10, "Cart::apply_discount: 할인율이 저장되지 않았습니다");
    assert_eq!(cart.total(), 5_850, "Cart::total: 6500 × 90 / 100 = 5850");
    cart.apply_discount(200);
    assert_eq!(cart.discount_percent, 90, "Cart::apply_discount: 90을 넘으면 90으로 제한하세요");
    assert_eq!(cart.total(), 650, "Cart::total: 6500 × 10 / 100 = 650");
    cart.apply_discount(0);
    assert_eq!(cart.total(), 6_500, "Cart::total: 할인 0이면 subtotal 과 같아야 합니다");

    let mut other = Cart::new("kim");
    other.add(Item::new("A", 1_000).with_quantity(1));
    other.add(Item::new("D", 300).with_quantity(3));
    cart.merge(other);
    assert_eq!(cart.items.len(), 4, "Cart::merge: 같은 sku 는 새로 추가하지 말고 수량을 더하세요");
    assert_eq!(cart.items[0].quantity, 3, "Cart::merge: A 의 수량은 2 + 1 = 3");
    assert_eq!(cart.items[3].sku, "D", "Cart::merge: 새 sku 는 뒤에 추가합니다");
    assert_eq!(cart.subtotal(), 8_400, "Cart::merge: 합계는 3000 + 2500 + 2000 + 900 = 8400");
    assert_eq!(cart.most_expensive().unwrap().sku, "A", "Cart::merge 뒤 가장 비싼 항목은 A(3000)입니다");

    println!("✅ 모든 테스트 통과!");
}
