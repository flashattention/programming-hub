// thiserror 로 라이브러리 에러를, anyhow 로 애플리케이션 맥락을 다루기
// 도메인 계층은 구체 에러를, 최상위 오케스트레이션은 anyhow::Result 를 씁니다.

use anyhow::{Context, Result, bail};
use thiserror::Error;

#[derive(Debug, Error)]
#[error("저장소를 사용할 수 없습니다")]
struct StorageError;

#[derive(Debug, Error)]
enum OrderError {
    #[error("장바구니가 비어 있습니다")]
    EmptyCart,

    #[error("알 수 없는 상품입니다: {0}")]
    UnknownSku(String),

    #[error("재고가 부족합니다: {sku} (요청 {requested}, 재고 {available})")]
    OutOfStock { sku: String, requested: u32, available: u32 },

    #[error("저장소 오류")]
    Storage(#[from] StorageError),
}

#[derive(Debug)]
struct Order {
    id: u64,
    items: Vec<String>,
}

// 도메인 계층: 구체 에러를 반환합니다.
fn parse_order(raw: &str) -> Result<Order, OrderError> {
    match raw {
        "empty" => Err(OrderError::EmptyCart),
        "unknown" => Err(OrderError::UnknownSku(String::from("Z-9"))),
        "stock" => Err(OrderError::OutOfStock {
            sku: String::from("A-1"),
            requested: 5,
            available: 2,
        }),
        "storage" => Err(OrderError::Storage(StorageError)),
        _ => Ok(Order { id: 7, items: vec![String::from("A-1"), String::from("B-2")] }),
    }
}

fn validate(order: &Order) -> Result<(), OrderError> {
    if order.items.is_empty() {
        return Err(OrderError::EmptyCart);
    }
    Ok(())
}

fn save(order: &Order) -> Result<(), OrderError> {
    if order.id == 0 {
        return Err(StorageError.into());
    }
    let _ = order;
    Ok(())
}

// 애플리케이션 계층: anyhow 로 맥락을 쌓습니다.
fn load_order(raw: &str, id: u64) -> Result<Order> {
    if id == 0 {
        bail!("주문 id 는 0일 수 없습니다");
    }

    let order = parse_order(raw).context("주문을 해석할 수 없습니다")?;
    validate(&order).with_context(|| format!("주문 {} 검증에 실패했습니다", order.id))?;
    save(&order).context("주문 저장에 실패했습니다")?;
    Ok(order)
}

fn main() {
    // 1) 정상 경로
    match load_order("ok", 7) {
        Ok(order) => println!("1) 성공: {order:?}"),
        Err(error) => println!("1) 실패: {error:#}"),
    }

    // 2) 도메인 에러가 anyhow 맥락과 함께 쌓입니다.
    for raw in ["empty", "unknown", "stock", "storage"] {
        let error = load_order(raw, 7).unwrap_err();
        println!("2) {raw}: {error:#}");
        for cause in error.chain().skip(1) {
            println!("   원인: {cause}");
        }
    }

    // 3) bail! 로 즉석 에러
    let error = load_order("ok", 0).unwrap_err();
    println!("3) id=0: {error}");

    // 4) anyhow::Error 에서 구체 에러를 꺼내 분기할 수 있습니다.
    let error = load_order("stock", 7).unwrap_err();
    if let Some(order_error) = error.downcast_ref::<OrderError>() {
        match order_error {
            OrderError::OutOfStock { sku, requested, available } => {
                println!("4) 재고 부족: {sku} 요청 {requested} 재고 {available}");
            }
            other => println!("4) 다른 주문 오류: {other}"),
        }
    }

    // 5) thiserror 의 From 변환: ? 로 StorageError → OrderError
    let converted = save(&Order { id: 0, items: vec![String::from("A-1")] });
    println!("5) save 결과: {converted:?}");
}
