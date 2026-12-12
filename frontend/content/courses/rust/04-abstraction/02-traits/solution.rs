// 정답: 트레이트로 할인 규칙과 카탈로그 추상화하기
//
// 아래 트레이트와 구현을 완성하세요. 지금 코드는 컴파일은 되지만 계산과 조회가 비어 있어서
// 자가 채점에서 실패합니다. 트레이트 시그니처와 채점 구역은 바꾸지 마세요.
//
// 1. Discount::apply(&self, cents) -> u32
//    PercentOff { percent } 는 percent 를 최대 90으로 제한해 cents × (100 - percent) / 100.
//    FixedOff { amount } 는 cents.saturating_sub(amount).
// 2. Discount::label(&self) -> String
//    기본값은 "할인". PercentOff 는 "<제한된 percent>% 할인" 으로 재정의.
// 3. final_price(cents, discount: &impl Discount) -> u32
// 4. Catalog 연관 타입
//    VecCatalog 는 Product 를 Item 으로 합니다.
//    get 은 sku 가 정확히 일치하는 상품의 참조, count 는 개수.
// 5. all_skus<C: Catalog>(catalog) -> Vec<String>
//    C::Item: HasSku 인 경우 모든 sku 를 순서대로.
// 6. cheapest<C: Catalog>(catalog) -> Option<&C::Item>
//    C::Item: Priced 인 경우 최저가 상품의 참조. 같거나 비어 있으면 각각 첫 상품/None.

trait Discount {
    fn apply(&self, cents: u32) -> u32;

    fn label(&self) -> String {
        String::from("할인")
    }
}

struct PercentOff {
    percent: u8,
}

impl Discount for PercentOff {
    fn apply(&self, cents: u32) -> u32 {
        let percent = self.percent.min(90) as u32;
        cents * (100 - percent) / 100
    }

    fn label(&self) -> String {
        format!("{}% 할인", self.percent.min(90))
    }
}

struct FixedOff {
    amount: u32,
}

impl Discount for FixedOff {
    fn apply(&self, cents: u32) -> u32 {
        cents.saturating_sub(self.amount)
    }
}

fn final_price(cents: u32, discount: &impl Discount) -> u32 {
    discount.apply(cents)
}

fn describe(discount: &impl Discount) -> String {
    format!("{} → {}원", discount.label(), discount.apply(10_000))
}

#[derive(Debug, Clone, PartialEq)]
struct Product {
    sku: String,
    price: u32,
}

trait HasSku {
    fn sku(&self) -> &str;
}

trait Priced {
    fn price(&self) -> u32;
}

impl HasSku for Product {
    fn sku(&self) -> &str {
        &self.sku
    }
}

impl Priced for Product {
    fn price(&self) -> u32 {
        self.price
    }
}

trait Catalog {
    type Item;

    fn items(&self) -> &[Self::Item];

    fn get(&self, sku: &str) -> Option<&Self::Item>;

    fn count(&self) -> usize {
        self.items().len()
    }
}

struct VecCatalog {
    rows: Vec<Product>,
}

impl Catalog for VecCatalog {
    type Item = Product;

    fn items(&self) -> &[Self::Item] {
        &self.rows
    }

    fn get(&self, sku: &str) -> Option<&Self::Item> {
        self.rows.iter().find(|product| product.sku == sku)
    }
}

fn all_skus<C>(catalog: &C) -> Vec<String>
where
    C: Catalog,
    C::Item: HasSku,
{
    catalog.items().iter().map(|item| item.sku().to_string()).collect()
}

fn cheapest<C>(catalog: &C) -> Option<&C::Item>
where
    C: Catalog,
    C::Item: Priced,
{
    let mut best: Option<&C::Item> = None;
    for item in catalog.items() {
        if best.is_none() || item.price() < best.unwrap().price() {
            best = Some(item);
        }
    }
    best
}

fn sample() -> VecCatalog {
    VecCatalog {
        rows: vec![
            Product { sku: String::from("A-1"), price: 1_000 },
            Product { sku: String::from("B-2"), price: 2_500 },
            Product { sku: String::from("C-3"), price: 500 },
            Product { sku: String::from("D-4"), price: 500 },
        ],
    }
}

fn main() {
    // ---- 자가 채점
    let ten = PercentOff { percent: 10 };
    let ninety = PercentOff { percent: 200 };
    let fixed = FixedOff { amount: 250 };

    assert_eq!(ten.apply(1_000), 900, "PercentOff::apply: 10% 할인");
    assert_eq!(ninety.apply(1_000), 100, "PercentOff::apply: 최대 90%로 제한");
    assert_eq!(PercentOff { percent: 0 }.apply(1_000), 1_000, "PercentOff::apply: 0%");
    assert_eq!(fixed.apply(1_000), 750, "FixedOff::apply: 250원 할인");
    assert_eq!(fixed.apply(200), 0, "FixedOff::apply: 0 아래로 내려가지 않아야 합니다");

    assert_eq!(ten.label(), "10% 할인", "PercentOff::label: 재정의가 필요합니다");
    assert_eq!(ninety.label(), "90% 할인", "PercentOff::label: 제한된 percent 를 쓰세요");
    assert_eq!(fixed.label(), "할인", "FixedOff::label: 기본 구현을 사용해야 합니다");

    assert_eq!(final_price(5_000, &ten), 4_500, "final_price: 10% 할인");
    assert_eq!(final_price(5_000, &fixed), 4_750, "final_price: 정액 할인");
    assert_eq!(describe(&ten), "10% 할인 → 9000원", "describe: label 과 apply 를 함께 사용");

    let catalog = sample();
    let found = catalog.get("B-2").unwrap();
    assert_eq!(found.price, 2_500, "Catalog::get: sku 가 일치하는 상품");
    assert!(std::ptr::eq(found, &catalog.rows[1]), "Catalog::get: rows 안의 원소를 가리켜야 합니다");
    assert!(catalog.get("Z-9").is_none(), "Catalog::get: 없는 sku 는 None");
    assert_eq!(catalog.count(), 4, "Catalog::count: 상품 개수");
    assert_eq!(
        all_skus(&catalog),
        vec!["A-1", "B-2", "C-3", "D-4"],
        "all_skus: 모든 sku 를 순서대로"
    );

    let cheap = cheapest(&catalog).unwrap();
    assert_eq!(cheap.sku(), "C-3", "cheapest: 최저가가 여럿이면 첫 상품");
    assert_eq!(cheap.price(), 500, "cheapest: 가격");
    assert!(std::ptr::eq(cheap, &catalog.rows[2]), "cheapest: rows 안의 원소를 가리켜야 합니다");

    let empty = VecCatalog { rows: Vec::new() };
    assert_eq!(empty.count(), 0, "Catalog::count: 빈 카탈로그");
    assert!(all_skus(&empty).is_empty(), "all_skus: 빈 카탈로그");
    assert!(cheapest(&empty).is_none(), "cheapest: 빈 카탈로그는 None");

    println!("✅ 모든 테스트 통과!");
}
