// 공유 상태, 경로 파라미터, 쿼리 추출자, JSON 응답을 함께 사용합니다.
//
// axum 0.8 의 경로 파라미터 문법은 `{name}` 입니다. (0.7 의 `:name` 이 아닙니다.)

use axum::body::Body;
use axum::extract::{Path, Query, State};
use axum::http::{Request, StatusCode};
use axum::routing::get;
use axum::{Json, Router};
use http_body_util::BodyExt;
use serde::{Deserialize, Serialize};
use std::sync::Arc;
use tower::ServiceExt;

#[derive(Debug, Clone, Serialize, Deserialize)]
struct Product {
    sku: String,
    name: String,
    price_cents: u32,
}

#[derive(Clone)]
struct AppState {
    products: Arc<Vec<Product>>,
}

#[derive(Debug, Deserialize)]
struct ListQuery {
    min_cents: Option<u32>,
    limit: Option<usize>,
}

async fn list_products(
    State(state): State<AppState>,
    Query(query): Query<ListQuery>,
) -> Json<Vec<Product>> {
    let min = query.min_cents.unwrap_or(0);
    let limit = query.limit.unwrap_or(usize::MAX);
    let rows: Vec<Product> = state
        .products
        .iter()
        .filter(|product| product.price_cents >= min)
        .take(limit)
        .cloned()
        .collect();
    Json(rows)
}

async fn get_product(
    State(state): State<AppState>,
    Path(sku): Path<String>,
) -> Result<Json<Product>, StatusCode> {
    state
        .products
        .iter()
        .find(|product| product.sku == sku)
        .cloned()
        .map(Json)
        .ok_or(StatusCode::NOT_FOUND)
}

#[tokio::main]
async fn main() {
    let state = AppState {
        products: Arc::new(vec![
            Product { sku: String::from("KB-01"), name: String::from("기계식 키보드"), price_cents: 39_000 },
            Product { sku: String::from("MS-02"), name: String::from("무선 마우스"), price_cents: 15_000 },
            Product { sku: String::from("CB-03"), name: String::from("USB-C 케이블"), price_cents: 8_000 },
        ]),
    };

    let app = Router::new()
        .route("/products", get(list_products))
        .route("/products/{sku}", get(get_product))
        .with_state(state);

    let response = app
        .clone()
        .oneshot(Request::builder().uri("/products/KB-01").body(Body::empty()).unwrap())
        .await
        .unwrap();
    assert_eq!(response.status(), StatusCode::OK);
    let body = response.into_body().collect().await.unwrap().to_bytes();
    let product: Product = serde_json::from_slice(&body).expect("JSON 응답");
    assert_eq!(product.name, "기계식 키보드");
    assert_eq!(product.price_cents, 39_000);

    // 쿼리 추출자: min_cents 이상, limit 개까지
    let response = app
        .clone()
        .oneshot(
            Request::builder()
                .uri("/products?min_cents=10000&limit=1")
                .body(Body::empty())
                .unwrap(),
        )
        .await
        .unwrap();
    let body = response.into_body().collect().await.unwrap().to_bytes();
    let rows: Vec<Product> = serde_json::from_slice(&body).expect("목록 JSON");
    assert_eq!(rows.len(), 1);
    assert_eq!(rows[0].sku, "KB-01");

    // 없는 상품은 404
    let response = app
        .oneshot(Request::builder().uri("/products/NONE").body(Body::empty()).unwrap())
        .await
        .unwrap();
    assert_eq!(response.status(), StatusCode::NOT_FOUND);

    println!("✅ 상태·경로·쿼리 추출 확인 완료");
}
