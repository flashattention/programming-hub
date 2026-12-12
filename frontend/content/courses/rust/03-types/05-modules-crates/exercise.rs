// 실습: 상점 모듈 트리와 공개 경계
//
// 아래 모듈 구조를 완성하세요. 지금 코드는 컴파일은 되지만 정규화·재고·할인 계산이
// 빠져 있어서 자가 채점에서 실패합니다. 모듈 이름, 함수 시그니처, 채점 구역은 바꾸지 마세요.
//
// shop::catalog
//   Product::new(raw_sku, price, stock) — sku 를 normalize 한 상품
//   Product::in_stock(&self) -> bool     — stock > 0
//   normalize(raw) -> String             — trim 후 대문자 (pub(crate))
//   find(products, raw_sku) -> Option<&Product> — normalize 한 sku 로 조회
// shop::pricing
//   line_total(product, quantity) -> Option<u32>
//     quantity 가 0 이거나 재고보다 크면 None, 아니면 price × quantity
//   apply_discount(cents, percent) -> u32 (pub(crate))
//     percent 는 최대 90으로 제한하고, cents × (100 - percent) / 100
// shop::checkout
//   Receipt { sku, quantity, total } (모두 pub)
//   place_order(products, raw_sku, quantity, discount_percent) -> Option<Receipt>
//     조회·재고 확인·할인을 모두 통과하면 영수증, 아니면 None
// shop 루트에서 Product, find, Receipt, place_order 를 재내보내기하세요.

mod shop {
    pub mod catalog {
        #[derive(Debug, Clone, PartialEq)]
        pub struct Product {
            pub sku: String,
            pub price: u32,
            pub stock: u32,
        }

        impl Product {
            pub fn new(raw_sku: &str, price: u32, stock: u32) -> Self {
                // TODO: normalize 한 sku 로 상품을 만드세요
                Self { sku: raw_sku.to_string(), price, stock }
            }

            pub fn in_stock(&self) -> bool {
                // TODO: 재고가 있는가
                true
            }
        }

        pub(crate) fn normalize(raw: &str) -> String {
            // TODO: trim + 대문자
            raw.to_string()
        }

        pub fn find<'a>(products: &'a [Product], raw_sku: &str) -> Option<&'a Product> {
            // TODO: normalize 한 sku 로 조회하세요
            let _ = raw_sku;
            products.first()
        }
    }

    pub mod pricing {
        use super::catalog::Product;

        pub fn line_total(product: &Product, quantity: u32) -> Option<u32> {
            // TODO: 수량 0과 재고 부족을 None 으로
            Some(product.price * quantity)
        }

        pub(crate) fn apply_discount(cents: u32, percent: u8) -> u32 {
            // TODO: 최대 90% 할인 적용
            let _ = percent;
            cents
        }
    }

    pub mod checkout {
        use super::catalog::{self, Product};
        use super::pricing;

        #[derive(Debug, Clone, PartialEq)]
        pub struct Receipt {
            pub sku: String,
            pub quantity: u32,
            pub total: u32,
        }

        pub fn place_order(
            products: &[Product],
            raw_sku: &str,
            quantity: u32,
            discount_percent: u8,
        ) -> Option<Receipt> {
            // TODO: 조회 → 재고 확인 → 할인 → 영수증
            let product = catalog::find(products, raw_sku)?;
            let subtotal = pricing::line_total(product, quantity)?;
            Some(Receipt {
                sku: raw_sku.to_string(),
                quantity,
                total: subtotal,
            })
        }
    }

    // TODO: 공개 API 재내보내기
    pub use catalog::{Product, find};
    pub use checkout::{Receipt, place_order};
}

use shop::{Product, Receipt, find, place_order};

fn sample() -> Vec<Product> {
    vec![
        Product::new(" a-1 ", 1_000, 5),
        Product::new("b-2", 2_500, 0),
        Product::new("c-3", 500, 10),
    ]
}

fn main() {
    // ---- 자가 채점
    let products = sample();
    assert_eq!(products[0].sku, "A-1", "Product::new: sku 를 trim + 대문자로 정규화하세요");
    assert_eq!(products[1].sku, "B-2", "Product::new: 두 번째 상품 sku");
    assert_eq!(shop::catalog::normalize(" c-3 "), "C-3", "normalize: trim + 대문자");
    assert!(products[0].in_stock(), "in_stock: 재고 5는 true");
    assert!(!products[1].in_stock(), "in_stock: 재고 0은 false");

    let found = find(&products, "a-1").unwrap();
    assert_eq!(found.sku, "A-1", "find: 소문자 입력도 정규화해서 찾아야 합니다");
    assert!(std::ptr::eq(found, &products[0]), "find: products 안의 원소를 가리켜야 합니다");
    assert_eq!(find(&products, " B-2 ").unwrap().price, 2_500, "find: 공백과 대소문자를 무시");
    assert!(find(&products, "z-9").is_none(), "find: 없는 sku 는 None");

    assert_eq!(shop::pricing::line_total(&products[0], 3), Some(3_000), "line_total: 1000 × 3");
    assert_eq!(shop::pricing::line_total(&products[0], 0), None, "line_total: 수량 0은 None");
    assert_eq!(shop::pricing::line_total(&products[0], 6), None, "line_total: 재고 5보다 큰 수량은 None");
    assert_eq!(shop::pricing::line_total(&products[1], 1), None, "line_total: 품절 상품은 None");

    assert_eq!(shop::pricing::apply_discount(1_000, 10), 900, "apply_discount: 10% 할인");
    assert_eq!(shop::pricing::apply_discount(1_000, 0), 1_000, "apply_discount: 0%");
    assert_eq!(shop::pricing::apply_discount(1_000, 200), 100, "apply_discount: 최대 90%로 제한");

    let receipt = place_order(&products, " a-1 ", 2, 10).unwrap();
    assert_eq!(
        receipt,
        Receipt { sku: String::from("A-1"), quantity: 2, total: 1_800 },
        "place_order: sku 정규화 + 2000의 10% 할인 = 1800"
    );
    assert_eq!(place_order(&products, "a-1", 0, 0), None, "place_order: 수량 0은 None");
    assert_eq!(place_order(&products, "a-1", 6, 0), None, "place_order: 재고 부족은 None");
    assert_eq!(place_order(&products, "b-2", 1, 0), None, "place_order: 품절은 None");
    assert_eq!(place_order(&products, "z-9", 1, 0), None, "place_order: 없는 상품은 None");

    let full = place_order(&products, "c-3", 10, 0).unwrap();
    assert_eq!(full.total, 5_000, "place_order: 재고 전부 주문");
    assert_eq!(full.quantity, 10, "place_order: 수량");
    assert_eq!(full.sku, "C-3", "place_order: 정규화된 sku");

    // 재내보내기 경로 확인
    let _: Option<&Product> = shop::find(&products, "A-1");
    let _: Option<Receipt> = shop::place_order(&products, "A-1", 1, 0);

    println!("✅ 모든 테스트 통과!");
}
