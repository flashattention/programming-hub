// 한 파일 안의 모듈 트리: mod, super, pub(crate), 재내보내기
// 실제 프로젝트에서는 각 모듈을 파일로 나누지만, 구조와 경로 규칙은 같습니다.

mod shop {
    pub mod catalog {
        #[derive(Debug, Clone, PartialEq)]
        pub struct Product {
            pub sku: String,
            pub price: u32,
        }

        pub(crate) fn normalize(raw: &str) -> String {
            raw.trim().to_ascii_uppercase()
        }

        pub fn find<'a>(products: &'a [Product], raw_sku: &str) -> Option<&'a Product> {
            let sku = normalize(raw_sku);
            products.iter().find(|product| product.sku == sku)
        }
    }

    pub mod checkout {
        use super::catalog::{self, Product};

        pub fn total(product: &Product, quantity: u32) -> u32 {
            product.price * quantity
        }

        // pub(crate): 크레이트 안 어디서나 접근할 수 있지만 밖에는 공개되지 않습니다.
        pub(crate) fn audit(message: &str) {
            println!("[audit] {message}");
        }

        pub fn quote(products: &[Product], sku: &str, quantity: u32) -> Option<u32> {
            let product = catalog::find(products, sku)?;
            audit(&format!("견적 {sku} x {quantity}"));
            Some(total(product, quantity))
        }
    }

    // 파사드: 내부 모듈 구조를 감추고 공개 이름을 정리합니다.
    pub use catalog::{Product, find};
    pub use checkout::quote;
}

use shop::{Product, find, quote};

fn main() {
    let products = vec![
        Product { sku: String::from("A-1"), price: 1_000 },
        Product { sku: String::from("B-2"), price: 2_500 },
    ];

    // 1) 재내보내기 덕분에 shop::Product, shop::find 로 접근합니다.
    let found = find(&products, " a-1 ").unwrap();
    println!("1) 찾음: {:?}", found);

    // 2) 자식 모듈은 super 로 형제를 찾습니다.
    println!("2) 견적: {:?}", quote(&products, "b-2", 2));

    // 3) pub(crate) 항목은 크레이트 어디서나 접근할 수 있습니다.
    println!("3) 정규화: {}", shop::catalog::normalize(" c-3 "));
    shop::checkout::audit("main 에서 직접 호출");

    // 4) 모듈 경로를 그대로 쓸 수도 있습니다.
    println!("4) 경로 호출: {:?}", shop::checkout::quote(&products, "A-1", 3));

    // 5) 중첩 모듈의 경로
    println!(
        "5) catalog::find 와 shop::catalog::find 는 같은 함수: {:?}",
        shop::catalog::find(&products, "B-2").map(|p| &p.sku)
    );
}
