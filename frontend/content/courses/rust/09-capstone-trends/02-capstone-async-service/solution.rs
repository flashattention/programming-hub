// 정답: axum 키-값 서비스의 핸들러 완성하기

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

    // ---- 자가 채점
    let (status, _) = call(
        &app,
        Method::PUT,
        "/kv/order-1001",
        Some(json!({"value": "paid"})),
    )
    .await;
    assert_eq!(status, StatusCode::NO_CONTENT, "PUT: 성공은 204");

    let (status, body) = call(&app, Method::GET, "/kv/order-1001", None).await;
    assert_eq!(status, StatusCode::OK, "GET: 저장한 키는 200");
    assert_eq!(
        body.as_ref().and_then(|value| value.get("value")),
        Some(&json!("paid")),
        "GET: 값이 일치해야 합니다"
    );

    call(&app, Method::PUT, "/kv/alpha", Some(json!({"value": "1"}))).await;
    call(&app, Method::PUT, "/kv/zeta", Some(json!({"value": "2"}))).await;
    let (status, body) = call(&app, Method::GET, "/kv", None).await;
    assert_eq!(status, StatusCode::OK, "LIST: 200");
    assert_eq!(
        body.as_ref().and_then(|value| value.get("keys")),
        Some(&json!(["alpha", "order-1001", "zeta"])),
        "LIST: 키를 사전순으로 정렬"
    );
    assert_eq!(
        body.as_ref().and_then(|value| value.get("count")),
        Some(&json!(3)),
        "LIST: 개수"
    );

    let (status, body) = call(&app, Method::GET, "/kv/missing", None).await;
    assert_eq!(status, StatusCode::NOT_FOUND, "GET: 없는 키는 404");
    assert_eq!(
        body.as_ref().and_then(|value| value.get("error")),
        Some(&json!("not_found")),
        "GET: 오류 코드"
    );

    let long_key = "x".repeat(65);
    let (status, body) = call(&app, Method::GET, &format!("/kv/{long_key}"), None).await;
    assert_eq!(status, StatusCode::BAD_REQUEST, "KEY: 65자는 400");
    assert_eq!(
        body.as_ref().and_then(|value| value.get("error")),
        Some(&json!("invalid_key")),
        "KEY: 오류 코드"
    );

    let big = "y".repeat(1_025);
    let (status, body) = call(&app, Method::PUT, "/kv/big", Some(json!({"value": big}))).await;
    assert_eq!(status, StatusCode::BAD_REQUEST, "VALUE: 1025바이트는 400");
    assert_eq!(
        body.as_ref().and_then(|value| value.get("error")),
        Some(&json!("value_too_large")),
        "VALUE: 오류 코드"
    );

    let exact = "z".repeat(1_024);
    let (status, _) = call(&app, Method::PUT, "/kv/exact", Some(json!({"value": exact}))).await;
    assert_eq!(status, StatusCode::NO_CONTENT, "VALUE: 1024바이트는 허용");

    let (status, _) = call(&app, Method::DELETE, "/kv/alpha", None).await;
    assert_eq!(status, StatusCode::NO_CONTENT, "DELETE: 성공은 204");
    let (status, _) = call(&app, Method::GET, "/kv/alpha", None).await;
    assert_eq!(status, StatusCode::NOT_FOUND, "DELETE: 삭제 후 조회는 404");
    let (status, _) = call(&app, Method::DELETE, "/kv/alpha", None).await;
    assert_eq!(status, StatusCode::NOT_FOUND, "DELETE: 재삭제는 404");

    let (_, body) = call(&app, Method::GET, "/kv", None).await;
    assert_eq!(
        body.as_ref().and_then(|value| value.get("count")),
        Some(&json!(3)),
        "LIST: 최종 키 3개"
    );

    println!("✅ 모든 테스트 통과!");
}
