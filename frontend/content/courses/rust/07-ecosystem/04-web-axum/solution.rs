// 정답: 카탈로그 HTTP API 완성하기
//
// axum 0.8 과 tokio 로 다음 API 를 완성하세요. 서버를 띄우지 않고
// tower::ServiceExt::oneshot 으로 요청을 넣어 채점합니다.
//
// 라우트
//   GET  /health              → 200, 본문 "ok"
//   GET  /items               → 200, JSON 배열. ?max_cents= 이하만 필터
//   GET  /items/{sku}         → 200, JSON 객체. 없으면 404 + {"error":"not_found",...}
//   POST /items               → 201, 생성된 항목 JSON. 잘못된 입력은 422 + {"error":"invalid",...}
//
// 규칙
// 1. NewItem 의 sku·name 은 trim 후 비어 있으면 안 되고, price_cents 는 1 이상입니다.
// 2. 생성 id 는 현재 목록 길이 + 1 입니다.
// 3. 모든 응답에 x-api-version: 1 헤더를 붙입니다(미들웨어).
// 4. ApiError::into_response 는 상태 코드와 JSON 본문을 함께 만듭니다.
//
// 채점 구역은 바꾸지 마세요.

use axum::body::Body;
use axum::extract::{Path, Query, Request, State};
use axum::http::{HeaderValue, StatusCode};
use axum::middleware::{self, Next};
use axum::response::{IntoResponse, Response};
use axum::routing::get;
use axum::{Json, Router};
use http_body_util::BodyExt;
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::sync::{Arc, Mutex};
use tower::ServiceExt;

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
struct Item {
    id: u64,
    sku: String,
    name: String,
    price_cents: u32,
}

#[derive(Debug, Deserialize)]
struct NewItem {
    sku: String,
    name: String,
    price_cents: u32,
}

#[derive(Debug, Deserialize)]
struct ListQuery {
    max_cents: Option<u32>,
}

#[derive(Clone)]
struct AppState {
    items: Arc<Mutex<Vec<Item>>>,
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

async fn health() -> &'static str {
    "ok"
}

async fn list_items(
    State(state): State<AppState>,
    Query(query): Query<ListQuery>,
) -> Json<Vec<Item>> {
    let max = query.max_cents.unwrap_or(u32::MAX);
    let items = state.items.lock().expect("락 획득");
    Json(items.iter().filter(|item| item.price_cents <= max).cloned().collect())
}

async fn get_item(
    State(state): State<AppState>,
    Path(sku): Path<String>,
) -> Result<Json<Item>, ApiError> {
    state
        .items
        .lock()
        .expect("락 획득")
        .iter()
        .find(|item| item.sku == sku)
        .cloned()
        .map(Json)
        .ok_or_else(|| ApiError::NotFound(format!("상품 {sku} 을 찾을 수 없습니다")))
}

async fn create_item(
    State(state): State<AppState>,
    Json(input): Json<NewItem>,
) -> Result<(StatusCode, Json<Item>), ApiError> {
    let sku = input.sku.trim();
    let name = input.name.trim();

    if sku.is_empty() {
        return Err(ApiError::Invalid(String::from("sku 는 비어 있을 수 없습니다")));
    }
    if name.is_empty() {
        return Err(ApiError::Invalid(String::from("name 은 비어 있을 수 없습니다")));
    }
    if input.price_cents == 0 {
        return Err(ApiError::Invalid(String::from("price_cents 는 1 이상이어야 합니다")));
    }

    let mut items = state.items.lock().expect("락 획득");
    let item = Item {
        id: items.len() as u64 + 1,
        sku: sku.to_string(),
        name: name.to_string(),
        price_cents: input.price_cents,
    };
    items.push(item.clone());
    Ok((StatusCode::CREATED, Json(item)))
}

async fn add_version_header(request: Request, next: Next) -> Response {
    let mut response = next.run(request).await;
    response
        .headers_mut()
        .insert("x-api-version", HeaderValue::from_static("1"));
    response
}

fn app(state: AppState) -> Router {
    Router::new()
        .route("/health", get(health))
        .route("/items", get(list_items).post(create_item))
        .route("/items/{sku}", get(get_item))
        .layer(middleware::from_fn(add_version_header))
        .with_state(state)
}

async fn read_json(response: Response) -> Value {
    let bytes = response.into_body().collect().await.unwrap().to_bytes();
    serde_json::from_slice(&bytes).expect("JSON 본문")
}

#[tokio::main]
async fn main() {
    // ---- 자가 채점
    let state = AppState {
        items: Arc::new(Mutex::new(vec![
            Item { id: 1, sku: String::from("KB-01"), name: String::from("키보드"), price_cents: 39_000 },
            Item { id: 2, sku: String::from("MS-02"), name: String::from("마우스"), price_cents: 15_000 },
            Item { id: 3, sku: String::from("CB-03"), name: String::from("케이블"), price_cents: 8_000 },
        ])),
    };
    let app = app(state);

    let response = app
        .clone()
        .oneshot(Request::builder().uri("/health").body(Body::empty()).unwrap())
        .await
        .unwrap();
    assert_eq!(response.status(), StatusCode::OK, "health 상태");
    assert_eq!(response.headers()["x-api-version"], "1", "health 버전 헤더");
    let bytes = response.into_body().collect().await.unwrap().to_bytes();
    assert_eq!(&bytes[..], b"ok", "health 본문");

    let response = app
        .clone()
        .oneshot(Request::builder().uri("/items").body(Body::empty()).unwrap())
        .await
        .unwrap();
    assert_eq!(response.status(), StatusCode::OK, "목록 상태");
    let rows = read_json(response).await;
    assert_eq!(rows.as_array().unwrap().len(), 3, "전체 목록 3개");

    let response = app
        .clone()
        .oneshot(Request::builder().uri("/items?max_cents=15000").body(Body::empty()).unwrap())
        .await
        .unwrap();
    let rows = read_json(response).await;
    let skus: Vec<&str> = rows.as_array().unwrap().iter().map(|r| r["sku"].as_str().unwrap()).collect();
    assert_eq!(skus, vec!["MS-02", "CB-03"], "max_cents 필터와 순서");

    let response = app
        .clone()
        .oneshot(Request::builder().uri("/items/MS-02").body(Body::empty()).unwrap())
        .await
        .unwrap();
    assert_eq!(response.status(), StatusCode::OK, "단건 상태");
    let item = read_json(response).await;
    assert_eq!(item["name"], "마우스", "단건 본문");

    let response = app
        .clone()
        .oneshot(Request::builder().uri("/items/NONE").body(Body::empty()).unwrap())
        .await
        .unwrap();
    assert_eq!(response.status(), StatusCode::NOT_FOUND, "없는 sku 는 404");
    let error = read_json(response).await;
    assert_eq!(error["error"], "not_found", "404 오류 코드");
    assert!(error["message"].as_str().unwrap().contains("NONE"), "404 설명에 sku 포함");

    let request = Request::builder()
        .method("POST")
        .uri("/items")
        .header("content-type", "application/json")
        .body(Body::from(r#"{"sku":"HD-04","name":"헤드셋","price_cents":52000}"#))
        .unwrap();
    let response = app.clone().oneshot(request).await.unwrap();
    assert_eq!(response.status(), StatusCode::CREATED, "생성 상태 201");
    assert_eq!(response.headers()["x-api-version"], "1", "생성 응답 버전 헤더");
    let created = read_json(response).await;
    assert_eq!(created["id"], 4, "생성 id 는 길이 + 1");
    assert_eq!(created["sku"], "HD-04", "생성 sku");

    let request = Request::builder()
        .method("POST")
        .uri("/items")
        .header("content-type", "application/json")
        .body(Body::from(r#"{"sku":"BAD-1","name":"나쁜 상품","price_cents":0}"#))
        .unwrap();
    let response = app.clone().oneshot(request).await.unwrap();
    assert_eq!(response.status(), StatusCode::UNPROCESSABLE_ENTITY, "가격 0은 422");
    let error = read_json(response).await;
    assert_eq!(error["error"], "invalid", "422 오류 코드");

    let request = Request::builder()
        .method("POST")
        .uri("/items")
        .header("content-type", "application/json")
        .body(Body::from(r#"{"sku":"  ","name":"공백","price_cents":1000}"#))
        .unwrap();
    let response = app.oneshot(request).await.unwrap();
    assert_eq!(response.status(), StatusCode::UNPROCESSABLE_ENTITY, "빈 sku 는 422");

    println!("✅ 모든 테스트 통과!");
}
