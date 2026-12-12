// axum 라우터를 만들고 tower 의 oneshot 으로 요청을 보냅니다.
//
// 실제 서버를 띄우지 않아도 Router 는 Service 이므로
// 테스트에서 Request 를 직접 넣고 Response 를 검사할 수 있습니다.

use axum::body::Body;
use axum::http::{Request, StatusCode};
use axum::routing::get;
use axum::Router;
use http_body_util::BodyExt;
use tower::ServiceExt;

async fn health() -> &'static str {
    "ok"
}

async fn version() -> String {
    String::from("catalog 0.1.0")
}

#[tokio::main]
async fn main() {
    let app = Router::new()
        .route("/health", get(health))
        .route("/version", get(version));

    let response = app
        .clone()
        .oneshot(Request::builder().uri("/health").body(Body::empty()).unwrap())
        .await
        .expect("요청 실패");

    assert_eq!(response.status(), StatusCode::OK);
    let body = response.into_body().collect().await.unwrap().to_bytes();
    assert_eq!(&body[..], b"ok");

    let response = app
        .oneshot(Request::builder().uri("/version").body(Body::empty()).unwrap())
        .await
        .unwrap();
    let body = response.into_body().collect().await.unwrap().to_bytes();
    assert_eq!(String::from_utf8_lossy(&body), "catalog 0.1.0");

    // 라우터에 없는 경로는 404 입니다.
    let missing = Router::new()
        .route("/health", get(health))
        .oneshot(Request::builder().uri("/nope").body(Body::empty()).unwrap())
        .await
        .unwrap();
    assert_eq!(missing.status(), StatusCode::NOT_FOUND);

    println!("✅ 기본 라우팅과 oneshot 테스트 완료");
}
