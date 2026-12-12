// 에러 응답과 tower 미들웨어를 붙인 작은 주문 API 입니다.
//
// - 핸들러의 Result<_, ApiError> 를 IntoResponse 로 변환해 일관된 JSON 오류를 만듭니다.
// - middleware::from_fn 으로 요청/응답 헤더를 조작합니다.

use axum::body::Body;
use axum::extract::{Path, Request, State};
use axum::http::{HeaderValue, StatusCode};
use axum::middleware::{self, Next};
use axum::response::{IntoResponse, Response};
use axum::routing::{get, post};
use axum::{Json, Router};
use http_body_util::BodyExt;
use serde::{Deserialize, Serialize};
use serde_json::json;
use std::sync::{Arc, Mutex};
use tower::ServiceExt;

#[derive(Debug, Clone, Serialize)]
struct Order {
    id: u64,
    sku: String,
    quantity: u32,
}

#[derive(Debug, Deserialize)]
struct NewOrder {
    sku: String,
    quantity: u32,
}

#[derive(Debug)]
enum ApiError {
    NotFound(String),
    Invalid(String),
}

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        let (status, code, message) = match self {
            ApiError::NotFound(message) => (StatusCode::NOT_FOUND, "not_found", message),
            ApiError::Invalid(message) => (StatusCode::UNPROCESSABLE_ENTITY, "invalid", message),
        };
        (status, Json(json!({ "error": code, "message": message }))).into_response()
    }
}

#[derive(Clone)]
struct AppState {
    orders: Arc<Mutex<Vec<Order>>>,
}

async fn create_order(
    State(state): State<AppState>,
    Json(input): Json<NewOrder>,
) -> Result<(StatusCode, Json<Order>), ApiError> {
    if input.sku.trim().is_empty() {
        return Err(ApiError::Invalid(String::from("sku 는 비어 있을 수 없습니다")));
    }
    if input.quantity == 0 {
        return Err(ApiError::Invalid(String::from("quantity 는 1 이상이어야 합니다")));
    }

    let mut orders = state.orders.lock().expect("락 획득");
    let order = Order {
        id: orders.len() as u64 + 1,
        sku: input.sku,
        quantity: input.quantity,
    };
    orders.push(order.clone());
    Ok((StatusCode::CREATED, Json(order)))
}

async fn get_order(
    State(state): State<AppState>,
    Path(id): Path<u64>,
) -> Result<Json<Order>, ApiError> {
    state
        .orders
        .lock()
        .expect("락 획득")
        .iter()
        .find(|order| order.id == id)
        .cloned()
        .map(Json)
        .ok_or_else(|| ApiError::NotFound(format!("주문 {id} 을 찾을 수 없습니다")))
}

// 모든 응답에 서비스 헤더를 붙이고, 요청 ID 를 로그용으로 주입합니다.
async fn tag_requests(mut request: Request, next: Next) -> Response {
    request
        .headers_mut()
        .insert("x-request-id", HeaderValue::from_static("req-1"));
    let mut response = next.run(request).await;
    response
        .headers_mut()
        .insert("x-service", HeaderValue::from_static("orders"));
    response
}

fn app(state: AppState) -> Router {
    Router::new()
        .route("/orders", post(create_order))
        .route("/orders/{id}", get(get_order))
        .layer(middleware::from_fn(tag_requests))
        .with_state(state)
}

#[tokio::main]
async fn main() {
    let state = AppState { orders: Arc::new(Mutex::new(Vec::new())) };
    let app = app(state);

    let request = Request::builder()
        .method("POST")
        .uri("/orders")
        .header("content-type", "application/json")
        .body(Body::from(r#"{"sku":"KB-01","quantity":2}"#))
        .unwrap();

    let response = app.clone().oneshot(request).await.unwrap();
    assert_eq!(response.status(), StatusCode::CREATED);
    assert_eq!(response.headers()["x-service"], "orders");
    let body = response.into_body().collect().await.unwrap().to_bytes();
    let created: serde_json::Value = serde_json::from_slice(&body).unwrap();
    assert_eq!(created["id"], 1);
    assert_eq!(created["quantity"], 2);

    let request = Request::builder()
        .method("POST")
        .uri("/orders")
        .header("content-type", "application/json")
        .body(Body::from(r#"{"sku":"MS-02","quantity":0}"#))
        .unwrap();
    let response = app.clone().oneshot(request).await.unwrap();
    assert_eq!(response.status(), StatusCode::UNPROCESSABLE_ENTITY);
    let body = response.into_body().collect().await.unwrap().to_bytes();
    let error: serde_json::Value = serde_json::from_slice(&body).unwrap();
    assert_eq!(error["error"], "invalid");
    assert!(error["message"].as_str().unwrap().contains("quantity"));

    let response = app
        .oneshot(Request::builder().uri("/orders/99").body(Body::empty()).unwrap())
        .await
        .unwrap();
    assert_eq!(response.status(), StatusCode::NOT_FOUND);

    println!("✅ 에러 응답과 미들웨어 확인 완료");
}
