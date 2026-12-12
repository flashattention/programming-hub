---
title: "웹 서비스: axum"
summary: "axum 0.8 의 라우터와 핸들러, 경로·쿼리·JSON·상태 추출자를 사용해 카탈로그 API 를 만들고, IntoResponse 로 일관된 오류 응답을 설계합니다. tower 미들웨어의 순서와 oneshot 테스트, 실제 서버 기동까지 다룹니다."
duration: 65
level: 중급
tags: [rust, axum, tokio, tower, http, api, testing]
requiresKey: false
objectives:
  - "axum Router 에 라우트를 등록하고 핸들러의 반환 타입을 설명할 수 있다"
  - "Path·Query·Json·State 추출자의 역할과 본문 추출자의 위치 제약을 설명할 수 있다"
  - "공유 상태를 Arc<Mutex<T>> 로 구성하고 핸들러에서 안전하게 사용할 수 있다"
  - "ApiError 에 IntoResponse 를 구현해 상태 코드와 JSON 오류 본문을 만들 수 있다"
  - "tower oneshot 으로 핸들러를 테스트하고 실제 서버를 기동할 수 있다"
---

## 왜 필요한가요?

Rust 로 HTTP 서비스를 만드는 이유는 보통 세 가지입니다. 지연 시간과 메모리 사용량을 낮추고, 장애가 났을 때 프로세스가 예측 가능하게 동작하고, 배포 산출물이 작아야 하는 경우입니다. axum 은 이 요구에 맞게 tokio 위에서 동작하는 웹 프레임워크입니다.

axum 의 특징은 **tower 생태계를 그대로 쓴다**는 점입니다. 라우터 자체가 `Service` 이므로, 타임아웃·압축·CORS·추적 같은 미들웨어를 조합해 붙일 수 있습니다. 또 핸들러는 평범한 async 함수이고, 인자로 받는 추출자(extractor)가 요청에서 값을 꺼냅니다. 프레임워크가 정한 특별한 타입을 상속하는 대신, 함수 시그니처가 곧 요청 계약이 됩니다.

처음 axum 을 쓰면 몇 가지에서 막힙니다. 경로 파라미터 문법이 0.8에서 `:id` 에서 `{id}` 로 바뀌었고, 본문을 읽는 추출자는 반드시 마지막 인자여야 하며, 상태를 공유하려면 `Clone` 가능한 상태 타입을 만들어야 합니다. 오류를 그냥 `String` 으로 돌려주면 500만 나가고, 미들웨어 순서를 잘못 잡으면 인증이 로깅보다 늦게 실행됩니다.

이번 강의에서는 작은 카탈로그 API 를 만들며 **요청이 들어와 응답이 나가기까지의 경로**를 따라갑니다. 라우팅, 추출, 상태, 오류, 미들웨어, 테스트를 한 흐름으로 연결하면 실무에서 axum 서비스를 읽고 고칠 수 있게 됩니다.

## 핵심 개념 1: axum 의 구성 — Router, Handler, Service

axum 의 중심은 `Router` 입니다. 경로와 핸들러를 등록하고, 최종적으로 `axum::serve` 에 넘깁니다.

```rust
use axum::{Router, routing::get};

async fn health() -> &'static str {
    "ok"
}

let app = Router::new().route("/health", get(health));
```

핸들러는 `async fn` 이고, 인자는 추출자, 반환 타입은 `IntoResponse` 를 구현하면 됩니다. `&'static str`, `String`, `StatusCode`, `Json<T>`, `(StatusCode, Json<T>)`, `Result<T, E>` 모두 응답이 됩니다.

```rust
async fn version() -> String {
    String::from("catalog 0.1.0")
}

async fn not_found() -> (StatusCode, &'static str) {
    (StatusCode::NOT_FOUND, "없음")
}
```

`Router` 는 `tower::Service<Request<Body>>` 를 구현합니다. 그래서 서버 없이도 요청을 넣어 볼 수 있습니다. 이 성질이 axum 테스트의 핵심입니다.

```rust
use axum::body::Body;
use axum::http::{Request, StatusCode};
use http_body_util::BodyExt;
use tower::ServiceExt;

let response = app
    .oneshot(Request::builder().uri("/health").body(Body::empty()).unwrap())
    .await
    .unwrap();

assert_eq!(response.status(), StatusCode::OK);
let body = response.into_body().collect().await.unwrap().to_bytes();
```

`oneshot` 은 서비스를 한 번 호출하고 소비합니다. 그래서 `app.clone()` 으로 여러 요청을 보냅니다. 실제 서버는 내부에서 라우터를 복제해 요청마다 사용합니다.

```mermaid
flowchart LR
    A["TCP 요청"] --> B["hyper"]
    B --> C["tower 레이어<br/>타임아웃·추적"]
    C --> D["axum Router"]
    D --> E["추출자<br/>Path·Query·Json·State"]
    E --> F["핸들러 async fn"]
    F --> G["IntoResponse"]
    G --> H["HTTP 응답"]
```

실제 서버는 다음과 같이 띄웁니다.

```rust
#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    let app = Router::new().route("/health", get(health));
    let listener = tokio::net::TcpListener::bind("127.0.0.1:3000").await?;
    axum::serve(listener, app).await?;
    Ok(())
}
```

`axum::serve` 는 연결마다 라우터를 복제해 처리합니다. 종료 신호를 받아 정리하려면 `with_graceful_shutdown` 을 붙입니다.

## 핵심 개념 2: 라우팅과 경로 파라미터

axum 0.8 의 경로 파라미터는 중괄호를 씁니다.

```rust
let app = Router::new()
    .route("/", get(index))
    .route("/items", get(list_items).post(create_item))
    .route("/items/{sku}", get(get_item).delete(delete_item))
    .route("/files/{*path}", get(serve_file));
```

- `/items/{sku}` 는 한 조각을 `Path<String>` 으로 받습니다.
- `/files/{*path}` 는 나머지 전체 경로를 받습니다. `Path<String>` 에 슬래시가 포함됩니다.
- 같은 경로에 메서드별 핸들러를 체이닝합니다.
- 등록하지 않은 경로는 404, 등록했지만 메서드가 다르면 405 입니다.

경로 파라미터를 여러 개 받으려면 튜플로 받습니다.

```rust
async fn get_review(Path((sku, review_id)): Path<(String, u64)>) -> String {
    format!("{sku}/{review_id}")
}
```

경로 순서와 중복에 주의합니다. `/items/{sku}` 와 `/items/special` 이 함께 있으면 정적 경로가 우선합니다. 지나치게 많은 정적 경로는 라우팅 테이블을 복잡하게 만들므로, 정말 고정된 경로만 둡니다.

라우터를 여러 파일로 나눌 때는 `Router::merge` 또는 `nest` 를 씁니다.

```rust
let api = Router::new()
    .route("/items", get(list_items))
    .route("/items/{sku}", get(get_item));

let app = Router::new()
    .route("/health", get(health))
    .nest("/api/v1", api);
```

`nest` 는 경로 접두사를 붙이고, `merge` 는 라우트를 합칩니다. 버전별 API 를 나눌 때 `nest("/api/v1", v1)`·`nest("/api/v2", v2)` 가 읽기 좋습니다.

## 핵심 개념 3: 추출자 — 요청에서 값 꺼내기

추출자는 핸들러 인자에서 요청의 일부를 꺼냅니다. 자주 쓰는 것은 다음과 같습니다.

| 추출자 | 꺼내는 것 | 실패 시 |
|---|---|---|
| `Path<T>` | 경로 파라미터 | 400 |
| `Query<T>` | 쿼리 문자열 | 400 |
| `Json<T>` | JSON 본문 | 400/415/422 |
| `State<S>` | 공유 상태 | 없음 |
| `HeaderMap` | 헤더 전체 | 없음 |
| `Extension<T>` | 레이어가 넣은 값 | 500 |
| `Request` | 요청 전체 | 없음 |

`Query<T>` 와 `Json<T>` 의 `T` 는 `Deserialize` 를 구현해야 합니다. `Json<T>` 응답의 `T` 는 `Serialize` 가 필요합니다.

```rust
#[derive(Debug, Deserialize)]
struct ListQuery {
    min_cents: Option<u32>,
    limit: Option<usize>,
}

async fn list(Query(query): Query<ListQuery>) -> Json<Vec<Item>> {
    let min = query.min_cents.unwrap_or(0);
    // ...
}
```

**본문을 소비하는 추출자는 마지막에 둡니다.** `Json<T>` 는 요청 본문을 읽어 소비하므로, 그 뒤에 다른 추출자를 두면 컴파일 오류가 납니다. `State`·`Path`·`Query` 는 본문을 읽지 않으므로 앞에 옵니다.

```rust
// 올바른 순서
async fn create(
    State(state): State<AppState>,
    Json(input): Json<NewItem>,
) -> Result<(StatusCode, Json<Item>), ApiError> { /* ... */ }
```

`Json` 은 `Content-Type: application/json` 을 요구합니다. 빠지면 415, 문법이 틀리면 400, 타입이 맞지 않으면 422 로 거부됩니다. 이 기본 동작을 알고 있으면 직접 검증 코드를 줄일 수 있습니다.

본문 크기 제한도 있습니다. axum 은 기본적으로 요청 본문을 2MB 로 제한합니다. 큰 업로드가 필요하면 `DefaultBodyLimit::max(...)` 레이어로 조정합니다.

> [!WARNING]
> 쿼리 문자열은 `+` 를 공백으로, `%20` 을 공백으로 해석합니다. 한글 검색어를 직접 만들 때는 URL 인코딩이 필요합니다. `serde_urlencoded` 가 axum 내부에서 처리하지만, 클라이언트가 인코딩을 빠뜨리면 값이 깨집니다.

## 핵심 개념 4: 공유 상태

핸들러는 동시에 여러 개 실행됩니다. 데이터베이스 풀이나 캐시를 공유하려면 `Clone` 가능한 상태 타입을 만들고 `.with_state(state)` 로 라우터에 넣습니다.

```rust
use std::sync::{Arc, Mutex};

#[derive(Clone)]
struct AppState {
    items: Arc<Mutex<Vec<Item>>>,
}

let state = AppState { items: Arc::new(Mutex::new(vec![])) };
let app = Router::new()
    .route("/items", get(list_items).post(create_item))
    .with_state(state);
```

`State<AppState>` 로 꺼내면 됩니다. `Arc` 는 여러 핸들러가 같은 데이터를 가리키게 하고, `Mutex` 는 동시 접근을 직렬화합니다.

```rust
async fn create(
    State(state): State<AppState>,
    Json(input): Json<NewItem>,
) -> Result<(StatusCode, Json<Item>), ApiError> {
    let mut items = state.items.lock().expect("락 획득");
    // ... 짧게 수정
    Ok((StatusCode::CREATED, Json(item)))
}
```

**async 함수 안에서 `std::sync::Mutex` 를 오래 잡지 않습니다.** `.await` 를 넘겨 락을 들고 있으면 다른 작업이 막히고, 심하면 데드락이 됩니다. 락을 잡은 채로 I/O 를 하지 말고, 필요한 값을 복사한 뒤 락을 풉니다.

```rust
let snapshot = {
    let items = state.items.lock().expect("락 획득");
    items.clone()
}; // 락 해제
process(snapshot).await;
```

`tokio::sync::Mutex` 는 `.await` 를 넘겨 락을 유지해야 할 때 씁니다. 비동기 락은 비용이 더 크므로, 짧은 임계 구역에는 `std::sync::Mutex` 나 `parking_lot::Mutex` 가 낫습니다. 읽기가 많으면 `RwLock` 을 검토합니다.

상태에 데이터베이스 풀을 넣는 것이 일반적입니다. `sqlx::PgPool` 이나 `r2d2` 풀은 이미 내부적으로 `Clone` 가능한 핸들이므로 `Arc` 로 한 번 더 감쌀 필요가 없습니다.

## 핵심 개념 5: 오류 응답 — IntoResponse

핸들러가 `Result<T, E>` 를 돌려주면 `T` 는 성공 응답, `E` 는 오류 응답이 됩니다. `E` 가 `IntoResponse` 를 구현해야 합니다.

```rust
#[derive(Debug)]
enum ApiError {
    NotFound(String),
    Invalid(String),
    Internal(String),
}

impl IntoResponse for ApiError {
    fn into_response(self) -> Response {
        let (status, code, message) = match self {
            ApiError::NotFound(message) => (StatusCode::NOT_FOUND, "not_found", message),
            ApiError::Invalid(message) => (StatusCode::UNPROCESSABLE_ENTITY, "invalid", message),
            ApiError::Internal(message) => (StatusCode::INTERNAL_SERVER_ERROR, "internal", message),
        };
        (status, Json(json!({ "error": code, "message": message }))).into_response()
    }
}
```

이렇게 하면 모든 오류가 같은 JSON 모양을 갖습니다. 클라이언트는 `error` 코드로 분기하고, 사람은 `message` 를 읽습니다. 내부 오류의 상세 내용을 그대로 노출하지 않도록 `Internal` 은 로그에만 자세히 남기고 응답에는 일반 문구를 쓰는 편이 안전합니다.

`?` 연산자와 함께 쓰려면 `From` 구현을 추가합니다.

```rust
impl From<sqlx::Error> for ApiError {
    fn from(err: sqlx::Error) -> Self {
        ApiError::Internal(format!("DB 오류: {err}"))
    }
}
```

그러면 핸들러에서 `let row = sqlx::query(...).fetch_one(&pool).await?;` 처럼 쓸 수 있습니다. 단, 모든 DB 오류를 500으로 바꾸면 "없음"과 "장애"를 구분하지 못합니다. `RowNotFound` 는 404, 나머지는 500으로 나누는 식으로 매핑합니다.

상태 코드 선택은 API 계약입니다.

| 상황 | 코드 |
|---|---|
| 조회 성공 | 200 |
| 생성 성공 | 201 (+ `Location` 헤더 선택) |
| 본문 없이 성공 | 204 |
| 잘못된 문법·필수 값 누락 | 400 |
| 인증 없음 / 권한 없음 | 401 / 403 |
| 리소스 없음 | 404 |
| 메서드 미지원 | 405 |
| 의미상 검증 실패 | 422 |
| 서버 내부 오류 | 500 |

`Json` 추출 실패는 axum 이 400/415/422 로 처리합니다. 그 위에 도메인 검증(가격 0, 수량 음수)을 추가해 422 로 응답합니다.

## 핵심 개념 6: tower 미들웨어와 레이어 순서

미들웨어는 요청/응답을 가로채 공통 처리를 합니다. axum 에서는 `tower` 레이어를 `.layer()` 로 붙입니다.

```rust
use axum::middleware::{self, Next};
use axum::extract::Request;
use axum::response::Response;

async fn tag_requests(mut request: Request, next: Next) -> Response {
    request.headers_mut().insert("x-request-id", "req-1".parse().unwrap());
    let mut response = next.run(request).await;
    response.headers_mut().insert("x-service", "orders".parse().unwrap());
    response
}

let app = Router::new()
    .route("/orders", get(list_orders))
    .layer(middleware::from_fn(tag_requests));
```

`from_fn` 은 함수 하나를 레이어로 바꿉니다. 상태가 필요하면 `from_fn_with_state` 를 씁니다.

레이어 순서는 **등록한 순서의 역순으로 요청을 통과**합니다. `.layer(a).layer(b)` 이면 요청은 `b → a → 핸들러`, 응답은 `핸들러 → a → b` 순입니다. 그래서 바깥쪽에 두고 싶은 것(로깅, 추적)을 나중에 붙입니다. 순서를 헷갈리면 인증이 로깅보다 늦게 돌거나, 타임아웃이 압축 안쪽에 들어갑니다.

```mermaid
flowchart LR
    R["요청"] --> B["layer b<br/>로그"]
    B --> A["layer a<br/>인증"]
    A --> H["핸들러"]
    H --> A2["a 응답 처리"]
    A2 --> B2["b 응답 처리"]
    B2 --> S["응답"]
```

자주 쓰는 레이어는 다음과 같습니다.

| 목적 | 크레이트/타입 | 비고 |
|---|---|---|
| 추적·로그 | `tower-http::trace::TraceLayer` | 요청 ID, 지연 시간 |
| CORS | `tower_http::cors::CorsLayer` | 브라우저 API |
| 압축 | `tower_http::compression::CompressionLayer` | gzip·br |
| 타임아웃 | `tower_http::timeout::TimeoutLayer` | 느린 핸들러 차단 |
| 본문 제한 | `DefaultBodyLimit` | 업로드 크기 |
| 정적 파일 | `tower_http::services::ServeDir` | 프런트 배포 |

이 샌드박스에는 `tower-http` 가 없으므로 본문에서는 개념으로만 다룹니다. `tower` 의 `ServiceBuilder` 로 여러 레이어를 묶을 수 있습니다.

미들웨어에서 상태를 공유하려면 라우터 상태와 별도로 `Extension` 을 쓰거나 `from_fn_with_state` 를 사용합니다. 인증 미들웨어가 사용자 정보를 요청 확장에 넣고 핸들러가 `Extension<CurrentUser>` 로 꺼내는 패턴이 흔합니다.

## 핵심 개념 7: 테스트와 운영

핸들러 테스트는 `oneshot` 으로 충분합니다. 실제 소켓을 열지 않아 빠르고, 병렬 실행에도 안전합니다.

```rust
#[tokio::test]
async fn rejects_zero_price() {
    let response = app()
        .oneshot(
            Request::builder()
                .method("POST")
                .uri("/items")
                .header("content-type", "application/json")
                .body(Body::from(r#"{"sku":"A","name":"A","price_cents":0}"#))
                .unwrap(),
        )
        .await
        .unwrap();
    assert_eq!(response.status(), StatusCode::UNPROCESSABLE_ENTITY);
}
```

테스트에서 상태를 매번 새로 만듭니다. `Arc<Mutex<...>>` 를 전역으로 공유하면 테스트 순서에 따라 결과가 달라집니다.

실제 서버를 상대로 통합 테스트를 하려면 포트 0으로 바인딩해 OS 가 빈 포트를 고르게 합니다.

```rust
let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
let addr = listener.local_addr().unwrap();
tokio::spawn(async move { axum::serve(listener, app).await.unwrap() });
let url = format!("http://{addr}/health");
```

외부 네트워크가 없는 환경에서는 `127.0.0.1` 만 사용합니다. 이 샌드박스는 네트워크가 차단되어 있지만 로컬 소켓은 허용됩니다.

운영에서는 다음을 확인합니다.

- **타임아웃을 건다.** 클라이언트가 느리면 워커가 묶입니다. `TimeoutLayer` 와 DB 쿼리 타임아웃을 함께 둡니다.
- **본문 크기를 제한한다.** 기본 2MB 로 충분한지, 업로드 API 가 있는지 확인합니다.
- **헬스 체크를 둔다.** `/health` 는 의존성 없이 빠르게, `/ready` 는 DB 연결까지 확인합니다.
- ** graceful shutdown 을 구현한다.** SIGTERM 을 받으면 새 연결을 받지 않고 진행 중 요청을 마무리합니다.
- **에러 로그에 요청 ID 를 남긴다.** 미들웨어에서 ID 를 만들고 응답 헤더와 로그에 같은 값을 넣습니다.

▶ 오른쪽 IDE의 `examples/01_router_oneshot.rs` 를 실행해 보세요. 라우터를 서비스로 호출해 상태 코드와 본문을 검사합니다.

▶ `examples/02_state_extractors.rs` 에서는 공유 상태, 경로 파라미터, 쿼리, JSON 응답을 함께 사용합니다.

▶ `examples/03_errors_middleware.rs` 에서는 커스텀 오류 응답과 미들웨어 헤더를 확인합니다.

## 실무에서는

- **핸들러는 얇게, 도메인은 두껍게.** 핸들러는 추출·검증·응답 변환만 하고, 계산과 저장은 별도 모듈에 둡니다. 그래야 HTTP 없이 도메인을 테스트할 수 있습니다.
- **DTO 와 도메인 타입을 분리합니다.** 요청 JSON 구조가 바뀌어도 내부 모델이 흔들리지 않게 `NewItem` 같은 입력 타입을 따로 둡니다.
- **오류 코드를 문서화합니다.** `error` 문자열은 클라이언트가 분기하는 값이므로 임의로 바꾸지 않습니다. OpenAPI 에 예시를 넣습니다.
- **상태에 비밀을 넣지 않습니다.** 설정·DB 풀은 넣어도 되지만, 요청별 사용자 정보는 `Extension` 이나 추출자로 전달합니다.
- **`unwrap` 을 핸들러에서 쓰지 않습니다.** 락 획득 실패, 직렬화 실패는 500 으로 변환하고 로그를 남깁니다. `expect` 는 정말 불가능한 경우에만 씁니다.
- **부하 테스트로 한계를 확인합니다.** 연결 수, 본문 크기, DB 풀 크기가 함께 병목을 만듭니다. 큐가 무한정 쌓이지 않도록 백프레셔를 둡니다.
- **CORS 는 명시적으로 설정합니다.** `CorsLayer::permissive()` 는 개발용입니다. 운영에서는 허용 origin·메서드·헤더를 좁힙니다.

## 정리

- axum 의 `Router` 는 tower `Service` 이고, 핸들러는 추출자를 인자로 받고 `IntoResponse` 를 반환하는 async 함수입니다.
- 경로 파라미터는 0.8에서 `{name}` 문법을 쓰고, `nest`·`merge` 로 라우터를 조립합니다.
- `Path`·`Query`·`Json`·`State` 추출자로 요청을 꺼내며, 본문을 소비하는 `Json` 은 마지막 인자에 둡니다.
- 공유 상태는 `Clone` 가능한 상태 타입과 `with_state` 로 넣고, 락은 짧게 잡으며 `.await` 를 넘기지 않습니다.
- `ApiError` 에 `IntoResponse` 를 구현해 상태 코드와 일관된 JSON 오류를 만듭니다.
- 미들웨어는 tower 레이어로 붙이고, 등록 순서의 역순으로 요청이 통과한다는 점을 기억합니다.
- `oneshot` 으로 소켓 없이 핸들러를 테스트하고, 실제 서버는 `TcpListener` + `axum::serve` 로 띄웁니다.

## 다음 강의 예고

HTTP API 가 생겼으니 데이터를 저장할 차례입니다. 다음 강의 [데이터베이스](/courses/rust/07-ecosystem/05-database) 에서는 rusqlite 로 SQL 을 실행하고, 트랜잭션·준비된 문장·에러 매핑을 다룹니다. sqlx·Diesel·SeaORM 의 선택 기준과 마이그레이션·커넥션 풀도 함께 살펴봅니다.

## 더 읽을거리

- [axum — Documentation](https://docs.rs/axum/latest/axum/)
- [axum — Examples](https://github.com/tokio-rs/axum/tree/main/examples)
- [tower — Service trait](https://docs.rs/tower/latest/tower/trait.Service.html)
- [Tokio — Tutorial](https://tokio.rs/tokio/tutorial)
- [MDN — HTTP response status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status)
