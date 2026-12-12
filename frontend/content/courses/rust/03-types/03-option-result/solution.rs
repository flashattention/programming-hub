// 정답: Option 과 Result 로 주문 처리하기
//
// 아래 함수를 완성하세요. 지금 코드는 컴파일은 되지만 검증과 재고 처리가 빠져 있어서
// 자가 채점에서 실패합니다. 함수 시그니처와 채점 구역은 바꾸지 마세요.
//
// 1. find_product(products, sku) -> Option<&Product>
//    sku 가 정확히 일치하는 상품의 참조. 없으면 None.
// 2. parse_qty(raw) -> Result<u32, String>
//    앞뒤 공백을 제거하고 u32 로 파싱합니다. 1..=100 만 허용.
//    에러 메시지는 각각 "수량이 숫자가 아닙니다", "수량은 1 이상이어야 합니다",
//    "수량은 100 이하여야 합니다" 를 포함해야 합니다.
// 3. line_total(products, sku, qty) -> Result<u32, String>
//    상품을 찾고, 수량을 파싱하고, 재고가 충분한지 확인한 뒤 price × qty.
//    상품이 없으면 "상품을 찾을 수 없습니다", 재고가 모자라면 "재고가 부족합니다"
//    를 포함한 에러. 재고는 바꾸지 않습니다.
// 4. apply_order(products, sku, qty) -> Result<u32, String>
//    line_total 과 같은 검증을 한 뒤, 재고를 qty 만큼 줄이고 금액을 돌려줍니다.
//    실패하면 재고를 바꾸지 않습니다.
// 5. cheapest_in_stock(products) -> Option<&Product>
//    재고가 1 이상인 상품 중 가장 싼 것. 가격이 같으면 앞의 것. 없으면 None.
// 6. first_available_sku(products) -> Option<&str>
//    재고가 1 이상인 첫 상품의 sku.

#[derive(Debug, Clone, PartialEq)]
struct Product {
    sku: String,
    price: u32,
    stock: u32,
}

fn find_product<'a>(products: &'a [Product], sku: &str) -> Option<&'a Product> {
    products.iter().find(|product| product.sku == sku)
}

fn parse_qty(raw: &str) -> Result<u32, String> {
    let quantity: u32 = raw
        .trim()
        .parse()
        .map_err(|_| format!("수량이 숫자가 아닙니다: {raw:?}"))?;

    if quantity == 0 {
        return Err(String::from("수량은 1 이상이어야 합니다"));
    }
    if quantity > 100 {
        return Err(String::from("수량은 100 이하여야 합니다"));
    }
    Ok(quantity)
}

fn line_total(products: &[Product], sku: &str, qty: &str) -> Result<u32, String> {
    let quantity = parse_qty(qty)?;
    let product = find_product(products, sku)
        .ok_or_else(|| format!("상품을 찾을 수 없습니다: {sku}"))?;
    if product.stock < quantity {
        return Err(format!("재고가 부족합니다: {sku} (재고 {}, 요청 {quantity})", product.stock));
    }
    Ok(product.price * quantity)
}

fn apply_order(products: &mut [Product], sku: &str, qty: &str) -> Result<u32, String> {
    let quantity = parse_qty(qty)?;
    let index = products
        .iter()
        .position(|product| product.sku == sku)
        .ok_or_else(|| format!("상품을 찾을 수 없습니다: {sku}"))?;

    if products[index].stock < quantity {
        return Err(format!(
            "재고가 부족합니다: {sku} (재고 {}, 요청 {quantity})",
            products[index].stock
        ));
    }

    products[index].stock -= quantity;
    Ok(products[index].price * quantity)
}

fn cheapest_in_stock(products: &[Product]) -> Option<&Product> {
    let mut cheapest: Option<&Product> = None;
    for product in products {
        if product.stock == 0 {
            continue;
        }
        if cheapest.is_none() || product.price < cheapest.unwrap().price {
            cheapest = Some(product);
        }
    }
    cheapest
}

fn first_available_sku(products: &[Product]) -> Option<&str> {
    products
        .iter()
        .find(|product| product.stock > 0)
        .map(|product| product.sku.as_str())
}

fn sample() -> Vec<Product> {
    vec![
        Product { sku: String::from("A-1"), price: 1_000, stock: 5 },
        Product { sku: String::from("B-2"), price: 2_500, stock: 0 },
        Product { sku: String::from("C-3"), price: 500, stock: 10 },
        Product { sku: String::from("D-4"), price: 500, stock: 2 },
    ]
}

fn main() {
    // ---- 자가 채점
    let products = sample();
    let a = find_product(&products, "A-1");
    assert!(a.is_some(), "find_product: A-1 이 있는데 None 입니다");
    assert!(std::ptr::eq(a.unwrap(), &products[0]), "find_product: products 안의 원소를 가리켜야 합니다");
    assert_eq!(find_product(&products, "C-3").unwrap().price, 500, "find_product: sku 로 찾아야 합니다");
    assert!(find_product(&products, "Z-9").is_none(), "find_product: 없는 sku 는 None");

    assert_eq!(parse_qty("3"), Ok(3), "parse_qty: 정상 값");
    assert_eq!(parse_qty(" 7 "), Ok(7), "parse_qty: 앞뒤 공백을 제거하세요");
    assert_eq!(parse_qty("100"), Ok(100), "parse_qty: 100은 허용");
    for bad in ["", "0", "101", "-1", "abc", "1.5"] {
        let err = parse_qty(bad).unwrap_err();
        assert!(err.contains("수량"), "parse_qty: {bad:?} 의 에러에 '수량'이 들어가야 합니다 (실제: {err})");
    }
    assert!(parse_qty("0").is_err(), "parse_qty: 0은 거부");
    assert!(parse_qty("101").is_err(), "parse_qty: 101은 거부");

    assert_eq!(line_total(&products, "A-1", "3"), Ok(3_000), "line_total: 1000 × 3");
    assert_eq!(line_total(&products, "C-3", "1"), Ok(500), "line_total: 500 × 1");
    let err = line_total(&products, "B-2", "1").unwrap_err();
    assert!(err.contains("재고"), "line_total: 품절 상품은 재고 부족 에러여야 합니다 (실제: {err})");
    let err = line_total(&products, "Z-9", "1").unwrap_err();
    assert!(err.contains("찾을 수"), "line_total: 없는 상품은 '찾을 수 없습니다' 에러여야 합니다 (실제: {err})");
    assert!(line_total(&products, "A-1", "6").is_err(), "line_total: 재고보다 많은 수량은 거부");
    assert_eq!(find_product(&products, "A-1").unwrap().stock, 5, "line_total: 재고를 바꾸면 안 됩니다");

    let mut cart = sample();
    assert_eq!(apply_order(&mut cart, "A-1", "2"), Ok(2_000), "apply_order: 1000 × 2");
    assert_eq!(cart[0].stock, 3, "apply_order: 재고를 2만큼 줄여야 합니다");
    assert!(apply_order(&mut cart, "A-1", "4").is_err(), "apply_order: 남은 재고 3보다 큰 주문은 거부");
    assert_eq!(cart[0].stock, 3, "apply_order: 실패하면 재고가 그대로여야 합니다");
    assert_eq!(apply_order(&mut cart, "C-3", "10"), Ok(5_000), "apply_order: 재고 전부 주문");
    assert_eq!(cart[2].stock, 0, "apply_order: 재고가 0이 되어야 합니다");
    assert!(apply_order(&mut cart, "C-3", "1").is_err(), "apply_order: 재고 0이면 거부");

    let fresh = sample();
    let cheap = cheapest_in_stock(&fresh).unwrap();
    assert_eq!(cheap.sku, "C-3", "cheapest_in_stock: 품절 B-2 를 건너뛰고 최저가 C-3");
    assert!(std::ptr::eq(cheap, &fresh[2]), "cheapest_in_stock: 원소를 가리키는 참조여야 합니다");
    let mut no_stock = sample();
    for product in &mut no_stock {
        product.stock = 0;
    }
    assert!(cheapest_in_stock(&no_stock).is_none(), "cheapest_in_stock: 재고가 없으면 None");
    assert_eq!(first_available_sku(&fresh), Some("A-1"), "first_available_sku: 재고가 있는 첫 상품");
    assert_eq!(first_available_sku(&no_stock), None, "first_available_sku: 전부 품절이면 None");

    println!("✅ 모든 테스트 통과!");
}
