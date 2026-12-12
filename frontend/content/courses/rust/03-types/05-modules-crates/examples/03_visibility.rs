// 가시성: 기본 비공개, pub(super), pub(crate), 공개 필드와 비공개 필드
// 모듈은 실제 접근 경계이므로, 같은 파일이라도 규칙이 적용됩니다.

mod shop {
    pub mod catalog {
        #[derive(Debug, Clone)]
        pub struct Product {
            pub sku: String,
            price: u32, // 비공개: 이 모듈 밖에서는 읽거나 쓸 수 없습니다.
        }

        impl Product {
            pub fn new(sku: &str, price: u32) -> Self {
                Self { sku: sku.to_string(), price }
            }

            pub fn price(&self) -> u32 {
                self.price
            }

            // pub(super): 부모(shop)와 그 자손에게만 보입니다.
            pub(super) fn normalize(raw: &str) -> String {
                raw.trim().to_ascii_uppercase()
            }

            // 비공개: catalog 모듈과 자식만 사용합니다.
            fn validate(sku: &str) -> bool {
                !sku.is_empty()
            }

            pub fn try_new(raw: &str, price: u32) -> Option<Self> {
                let sku = Self::normalize(raw);
                if Self::validate(&sku) {
                    Some(Self { sku, price })
                } else {
                    None
                }
            }
        }
    }

    pub mod checkout {
        use super::catalog::{self, Product};

        pub fn quote(product: &Product, quantity: u32) -> u32 {
            product.price() * quantity
        }

        // pub(super) 항목은 형제 모듈에서 접근할 수 있습니다.
        pub fn normalized_label(raw: &str) -> String {
            catalog::Product::normalize(raw)
        }
    }

    pub fn summary(product: &catalog::Product) -> String {
        format!("{} = {}원", product.sku, product.price())
    }
}

use shop::catalog::Product;

fn main() {
    // 1) 공개 생성자와 접근자
    let product = Product::new("A-1", 1_000);
    println!("1) {:?} / price={}", product, product.price());

    // 2) 다른 모듈에서 pub(super) 를 거쳐 정규화
    println!("2) {}", shop::checkout::normalized_label(" b-2 "));

    // 3) 비공개 validate 는 catalog 밖에서 호출할 수 없습니다.
    // Product::validate("A-1"); // E0603: associated function is private

    // 4) 비공개 필드는 직접 읽을 수 없습니다.
    // println!("{}", product.price); // E0616: field `price` is private

    // 5) 검증이 필요한 생성은 Option 을 돌려주는 생성자로
    println!("5) {:?}", Product::try_new("  ", 500));
    println!("   {:?}", Product::try_new(" c-3 ", 500));

    // 6) 부모 모듈의 함수는 자식의 공개 항목을 사용합니다.
    println!("6) {}", shop::summary(&product));
}
