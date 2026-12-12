// axum 으로 만드는 키-값 서비스와 네트워크 없는 테스트
// Router + 공유 상태 + tower::ServiceExt::oneshot 으로 요청을 직접 주입합니다.

use axum::{
    Json, Router,
    body::Body,
    extract::{Path, State},
    http::{Method, Request, StatusCode},
    response::{IntoResponse, Response},
    routing::get,
};
use http_body_util::BodyExt;
use serde_json::{Value, json};
use std::collections::HashMap;
use std::sync::Arc;
use tokio::sync::RwLock;
use tower::ServiceExt;

type AppState = Arc<RwLock<HashMap<String, String>>>;

#[derive(serde::Deserialize)]
struct PutBody {
    value: String,
}

struct ApiError {
    status: StatusCode,
    code: &'static str,
    message: String,
}

impl ApiError {
    fn new(status: StatusCode, code: &'static str, message: impl Into<String>) -> Self {
        Self {
            status,
            code,
            message: message.into(),
        }
    }
}

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        (
            self.status,
            Json(json!({ "error": self.code, "message": self.message })),
        )
            .into_response()
    }
}

fn validate_key(key: &str) -> Result<(), ApiError> {
    let valid = !key.is_empty()
        && key.len() <= 64
        && key
            .chars()
            .all(|ch| ch.is_ascii_alphanumeric() || ch == '-' || ch == '_');
    if valid {
        Ok(())
    } else {
        Err(ApiError::new(
            StatusCode::BAD_REQUEST,
            "invalid_key",
            "키는 1~64자의 영문·숫자·-·_ 만 허용합니다",
        ))
    }
}

async fn get_value(
    State(state): State<AppState>,
    Path(key): Path<String>,
) -> Result<Json<Value>, ApiError> {
    validate_key(&key)?;
    let map = state.read().await;
    let value = map.get(&key).ok_or_else(|| {
        ApiError::new(
            StatusCode::NOT_FOUND,
            "not_found",
            format!("키 {key} 가 없습니다"),
        )
    })?;
    Ok(Json(json!({ "key": key, "value": value })))
}

async fn put_value(
    State(state): State<AppState>,
    Path(key): Path<String>,
    Json(body): Json<PutBody>,
) -> Result<StatusCode, ApiError> {
    validate_key(&key)?;
    if body.value.len() > 1_024 {
        return Err(ApiError::new(
            StatusCode::BAD_REQUEST,
            "value_too_large",
            "값은 1024바이트 이하여야 합니다",
        ));
    }
    state.write().await.insert(key, body.value);
    Ok(StatusCode::NO_CONTENT)
}

async fn delete_value(
    State(state): State<AppState>,
    Path(key): Path<String>,
) -> Result<StatusCode, ApiError> {
    validate_key(&key)?;
    let removed = state.write().await.remove(&key);
    match removed {
        Some(_) => Ok(StatusCode::NO_CONTENT),
        None => Err(ApiError::new(
            StatusCode::NOT_FOUND,
            "not_found",
            format!("키 {key} 가 없습니다"),
        )),
    }
}

async fn list_keys(State(state): State<AppState>) -> Json<Value> {
    let map = state.read().await;
    let mut keys: Vec<&str> = map.keys().map(String::as_str).collect();
    keys.sort_unstable();
    Json(json!({ "keys": keys, "count": keys.len() }))
}

fn app(state: AppState) -> Router {
    Router::new()
        .route("/kv", get(list_keys))
        .route(
            "/kv/{key}",
            get(get_value).put(put_value).delete(delete_value),
        )
        .with_state(state)
}

async fn call(
    app: &Router,
    method: Method,
    uri: &str,
    body: Option<Value>,
) -> (StatusCode, Option<Value>) {
    let request = Request::builder()
        .method(method)
        .uri(uri)
        .header("content-type", "application/json")
        .body(match body {
            Some(value) => Body::from(value.to_string()),
            None => Body::empty(),
        })
        .expect("요청 생성");

    let response = app.clone().oneshot(request).await.expect("서비스 호출");
    let status = response.status();
    let bytes = response
        .into_body()
        .collect()
        .await
        .expect("본문 수집")
        .to_bytes();
    let json = if bytes.is_empty() {
        None
    } else {
        serde_json::from_slice(&bytes).ok()
    };
    (status, json)
}

#[tokio::main]
async fn main() {
    let state: AppState = Arc::new(RwLock::new(HashMap::new()));
    let app = app(state);

    // 1) 저장 → 조회
    let (status, _) = call(
        &app,
        Method::PUT,
        "/kv/order-1001",
        Some(json!({"value": "paid"})),
    )
    .await;
    assert_eq!(status, StatusCode::NO_CONTENT, "PUT 은 204");
    let (status, body) = call(&app, Method::GET, "/kv/order-1001", None).await;
    assert_eq!(status, StatusCode::OK, "GET 은 200");
    println!("1) 조회: {status} {body:?}");

    // 2) 목록은 정렬되어야 합니다.
    call(&app, Method::PUT, "/kv/alpha", Some(json!({"value": "1"}))).await;
    call(&app, Method::PUT, "/kv/zeta", Some(json!({"value": "2"}))).await;
    let (_, body) = call(&app, Method::GET, "/kv", None).await;
    println!("2) 목록: {body:?}");

    // 3) 없는 키는 404
    let (status, body) = call(&app, Method::GET, "/kv/missing", None).await;
    println!("3) 없는 키: {status} {body:?}");
    assert_eq!(status, StatusCode::NOT_FOUND);

    // 4) 잘못된 키는 400
    let long_key = "x".repeat(65);
    let (status, body) = call(&app, Method::GET, &format!("/kv/{long_key}"), None).await;
    println!("4) 잘못된 키: {status} {body:?}");
    assert_eq!(status, StatusCode::BAD_REQUEST);

    // 5) 삭제 후 재삭제는 404
    let (status, _) = call(&app, Method::DELETE, "/kv/alpha", None).await;
    assert_eq!(status, StatusCode::NO_CONTENT, "첫 삭제는 204");
    let (status, _) = call(&app, Method::DELETE, "/kv/alpha", None).await;
    println!("5) 재삭제: {status}");
    assert_eq!(status, StatusCode::NOT_FOUND);

    // 6) 값 길이 제한
    let big = "y".repeat(1_025);
    let (status, body) = call(&app, Method::PUT, "/kv/big", Some(json!({"value": big}))).await;
    println!("6) 큰 값: {status} {body:?}");
    assert_eq!(status, StatusCode::BAD_REQUEST);
}
