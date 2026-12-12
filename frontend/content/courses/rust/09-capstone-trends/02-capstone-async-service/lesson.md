---
title: "캡스톤 2: 비동기 키-값 서비스"
summary: "tokio와 axum으로 HTTP 키-값 저장소를 완성합니다. 라우터와 추출자, 공유 상태, JSON 오류 응답, tower oneshot을 이용한 네트워크 없는 테스트, 영속화와 운영 고려사항을 다룹니다."
duration: 70
level: 고급
tags: [rust, axum, tokio, http, rest, capstone, async, testing]
requiresKey: false
objectives:
  - "axum Router와 추출자로 REST 키-값 API의 경로·상태 코드·JSON 스키마를 설계할 수 있다"
  - "Arc<RwLock<HashMap>> 공유 상태를 잠금 범위와 함께 안전하게 사용할 수 있다"
  - "핸들러 오류를 일관된 JSON 오류 응답으로 변환할 수 있다"
  - "tower::ServiceExt::oneshot으로 네트워크 없이 HTTP 요청을 검증하는 테스트를 작성할 수 있다"
  - "종료 신호·타임아웃·영속화·관측을 포함한 서비스 운영 계획을 세울 수 있다"
---

## 왜 필요한가요?

CLI 는 한 번 실행하고 끝나지만, 서비스는 계속 떠 있으면서 여러 클라이언트의 요청을 동시에 처리합니다. 요청은 언제든 끊길 수 있고, 같은 키를 두 요청이 동시에 수정할 수 있으며, 프로세스는 배포 때마다 재시작됩니다. 이 조건에서 데이터 일관성과 오류 응답을 지키는 것이 서버 프로그래밍의 핵심입니다.

이번 캡스톤은 작은 키-값 저장소입니다. 기능은 단순하지만 실무 서비스의 뼈대를 모두 담고 있습니다.

- `PUT /kv/{key}` 로 값을 저장합니다.
- `GET /kv/{key}` 로 값을 읽습니다.
- `DELETE /kv/{key}` 로 삭제합니다.
- `GET /kv` 로 키 목록을 봅니다.
- 잘못된 키는 400, 없는 키는 404, 성공은 200 또는 204 로 응답합니다.
- 모든 오류는 같은 JSON 모양으로 돌려줍니다.

tokio 는 비동기 런타임, axum 은 HTTP 라우팅과 추출, tower 는 미들웨어와 테스트를 담당합니다. 이 조합은 현재 Rust 웹 서비스에서 가장 널리 쓰이는 축 중 하나입니다. 예제는 외부 네트워크 없이 `oneshot` 으로 요청을 직접 주입하므로, 서버를 띄우지 않고도 전체 경로를 검증할 수 있습니다.

## 핵심 개념 1: HTTP 계약 설계

REST API 의 동작은 메서드와 상태 코드로 표현됩니다.

| 요청 | 성공 | 실패 | 의미 |
|---|---|---|---|
| `GET /kv/{key}` | 200 + JSON | 404 | 안전(safe), 부수 효과 없음 |
| `PUT /kv/{key}` | 204 | 400 | 멱등(idempotent), 같은 값이면 같은 결과 |
| `DELETE /kv/{key}` | 204 | 404 | 멱등, 두 번째 삭제는 404 |
| `GET /kv` | 200 + JSON | — | 키 목록 |

`PUT` 은 "이 키의 값을 이 값으로 만들어라"는 뜻이므로 여러 번 호출해도 결과가 같습니다. `POST` 였다면 호출마다 새 리소스가 생길 수 있어 멱등성이 없습니다. 키-값 저장에는 `PUT` 이 자연스럽습니다.

상태 코드는 클라이언트의 분기 기준입니다. 성공을 모두 200 으로 돌려주면 클라이언트가 본문을 파싱해 성공 여부를 판단해야 합니다. `204 No Content` 는 본문이 없다는 뜻이므로 빈 응답과 함께 씁니다.

오류 응답의 스키마도 계약입니다.

```json
{ "error": "not_found", "message": "키 order-1001 이 없습니다" }
```

`error` 는 기계가 분기할 수 있는 안정적인 코드, `message` 는 사람이 읽는 설명입니다. 코드는 바꾸지 않고 메시지만 다듬습니다. 내부 구현 정보(스택 트레이스, SQL)는 응답에 넣지 않습니다.

> [!IMPORTANT]
> 입력 검증은 핸들러 안에서 명시적으로 합니다. 키 길이·허용 문자·값 크기를 제한하지 않으면 메모리 고갈이나 로그 오염으로 이어집니다. axum 의 추출자는 JSON 형식만 검사하고, 도메인 규칙은 개발자가 책임집니다.

## 핵심 개념 2: axum 라우터와 추출자

axum 0.8 의 경로 매개변수는 `{key}` 문법을 씁니다.

```rust
use axum::{Router, routing::get};

fn app(state: AppState) -> Router {
    Router::new()
        .route("/kv", get(list_keys))
        .route("/kv/{key}", get(get_value).put(put_value).delete(delete_value))
        .with_state(state)
}
```

핸들러는 추출자를 인자로 받고, 반환 타입이 응답으로 변환됩니다.

```rust
async fn get_value(
    State(state): State<AppState>,
    Path(key): Path<String>,
) -> Result<Json<Value>, ApiError> {
    let map = state.read().await;
    let value = map.get(&key).ok_or_else(|| ApiError::not_found(&key))?;
    Ok(Json(json!({ "key": key, "value": value })))
}
```

추출자 순서에는 규칙이 있습니다. **본문을 소비하는 추출자(`Json`, `Form`, `Bytes`)는 마지막에** 둡니다. 본문은 한 번만 읽을 수 있기 때문입니다. `State`, `Path`, `Query`, `HeaderMap` 은 본문을 쓰지 않으므로 앞에 옵니다.

```rust
async fn put_value(
    State(state): State<AppState>,
    Path(key): Path<String>,
    Json(body): Json<PutBody>,
) -> Result<StatusCode, ApiError> { /* ... */ }
```

`Json<PutBody>` 는 `Content-Type: application/json` 과 역직렬화를 함께 처리합니다. 형식이 잘못되면 axum 이 자동으로 400/422 응답을 만듭니다. 이 자동 응답과 우리가 만드는 `ApiError` 응답의 모양이 다를 수 있으므로, 클라이언트 계약을 하나로 유지하려면 커스텀 추출자나 거부(rejection) 매핑을 검토합니다.

`Router` 는 상태를 `with_state` 로 주입하고, 핸들러는 `State<T>` 로 받습니다. 상태 타입은 `Clone` 이어야 하며, 보통 `Arc` 로 감쌉니다. 라우터 자체도 `Clone` 이라 테스트에서 요청마다 복제할 수 있습니다.

```mermaid
flowchart LR
    C["클라이언트"] --> R["axum Router"]
    R --> P["Path / Query 추출"]
    P --> H["핸들러"]
    H --> S["State<br/>공유 HashMap (Arc/RwLock)"]
    S --> H
    H --> E{"결과"}
    E -->|Ok| J["JSON / 204"]
    E -->|Err| X["ApiError → JSON"]
    J --> C
    X --> C
```

## 핵심 개념 3: 공유 상태와 잠금

여러 요청이 같은 `HashMap` 을 읽고 씁니다. 단일 스레드 비동기 런타임에서도 핸들러는 동시에 실행될 수 있으므로 동기화가 필요합니다.

```rust
use std::collections::HashMap;
use std::sync::Arc;
use tokio::sync::RwLock;

type AppState = Arc<RwLock<HashMap<String, String>>>;
```

`tokio::sync::RwLock` 은 비동기 aware 잠금입니다. 잠금을 기다리는 동안 스레드를 막지 않고 다른 태스크를 실행할 수 있습니다. 반면 `std::sync::Mutex` 는 짧은 임계 구역에서는 더 빠르지만, 잠금을 잡은 채 `.await` 를 하면 런타임 스레드를 막을 수 있습니다.

잠금 범위를 최소화합니다.

```rust
// 좋은 예: 잠금을 잡고 값을 복제한 뒤 놓습니다.
let value = {
    let map = state.read().await;
    map.get(&key).cloned()
};

// 나쁜 예: 잠금을 잡은 채 느린 작업을 합니다.
let map = state.read().await;
let rendered = expensive_render(&map); // 잠금 유지
```

`cloned()` 로 값을 복사하면 잠금을 빨리 놓을 수 있습니다. 값이 크면 복사 비용이 커지므로, `Arc<str>` 로 공유하거나 잠금 밖에서 필요한 부분만 복사하는 방법을 검토합니다.

`RwLock` 은 읽기 동시성을 허용하지만, 쓰기가 많으면 `Mutex` 가 더 단순하고 빠를 수 있습니다. 경합이 심한 경우 `dashmap` 같은 샤드 기반 맵을 쓰기도 합니다. 다만 여러 키를 원자적으로 갱신해야 한다면 샤드 맵만으로는 부족하므로, 별도 잠금이나 트랜잭션이 필요합니다.

> [!WARNING]
> 잠금을 잡은 채 다른 잠금을 잡으면 데드락 위험이 있습니다. 잠금 순서를 정하고 문서화하세요. 또 핸들러가 패닉하면 `std::sync::Mutex` 는 중독(poisoning)되지만 `tokio::sync` 잠금은 그렇지 않습니다. 어느 쪽이든 패닉은 서비스 품질에 영향을 줍니다.

## 핵심 개념 4: 오류 응답

핸들러가 `Result<T, ApiError>` 를 반환하면 `?` 로 오류를 전파할 수 있습니다. `ApiError` 가 `IntoResponse` 를 구현하면 axum 이 응답으로 변환합니다.

```rust
struct ApiError {
    status: StatusCode,
    code: &'static str,
    message: String,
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
```

상태 코드 매핑은 일관되게 유지합니다.

- `400 Bad Request`: 키 형식 오류, 값 크기 초과.
- `404 Not Found`: 키 없음.
- `409 Conflict`: 버전 충돌(낙관적 잠금을 도입한다면).
- `413 Payload Too Large`: 본문 자체가 너무 큼(서버 설정).
- `500 Internal Server Error`: 예상하지 못한 오류. 내부 정보를 노출하지 않습니다.

`anyhow` 를 핸들러에 그대로 쓰면 상태 코드를 정하기 어렵습니다. 도메인 오류는 `thiserror` 로 타입을 만들고, `IntoResponse` 에서 상태 코드로 매핑하는 편이 좋습니다.

```rust
enum KvError {
    InvalidKey,
    NotFound,
    TooLarge,
}
```

패닉은 500 으로 이어지고 연결이 끊길 수 있습니다. 입력 검증과 `Result` 로 정상 경로를 처리하고, 패닉은 정말 예상하지 못한 경우로 남깁니다.

## 핵심 개념 5: 네트워크 없는 테스트

서버를 띄우고 HTTP 클라이언트로 호출하는 통합 테스트는 느리고 포트 충돌에 취약합니다. axum 은 `tower::ServiceExt::oneshot` 으로 요청을 직접 주입할 수 있습니다.

```rust
use tower::ServiceExt;

let response = app
    .clone()
    .oneshot(
        Request::builder()
            .method(Method::GET)
            .uri("/kv/order-1001")
            .body(Body::empty())
            .unwrap(),
    )
    .await
    .unwrap();
```

본문은 `http_body_util::BodyExt::collect` 로 모읍니다.

```rust
let status = response.status();
let bytes = response.into_body().collect().await.unwrap().to_bytes();
let json: Value = serde_json::from_slice(&bytes).unwrap();
```

이 방식은 라우팅, 추출, 핸들러, 상태, 직렬화를 모두 실제 코드로 검증합니다. 소켓과 TLS 만 빠집니다. 테스트 행렬은 다음과 같이 구성합니다.

- 정상 저장·조회·삭제.
- 없는 키 조회·삭제.
- 잘못된 키(빈 문자열, 너무 김, 허용되지 않는 문자).
- 값 크기 경계(1024 허용, 1025 거부).
- 목록 정렬과 개수.
- 동시 요청(같은 키에 PUT 두 개) 후 최종 값이 둘 중 하나인지.

`#[tokio::test]` 를 쓰면 테스트마다 런타임을 만들 수 있습니다. 상태를 공유하면 테스트 간 간섭이 생기므로, 테스트마다 새 `AppState` 를 만듭니다.

```rust
#[tokio::test]
async fn put_then_get() {
    let app = app(Arc::new(RwLock::new(HashMap::new())));
    // ...
}
```

## 핵심 개념 6: 영속화와 운영

메모리 저장소는 재시작하면 데이터가 사라집니다. 영속화가 필요하면 `rusqlite` 로 간단한 테이블을 만들 수 있습니다.

```sql
CREATE TABLE IF NOT EXISTS kv (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
```

쓰기마다 SQLite 에 반영하면 내구성이 생기지만, 요청마다 디스크 I/O 가 발생합니다. 처리량이 중요하면 배치 커밋이나 WAL 모드를 검토합니다. 여러 인스턴스로 확장하려면 SQLite 대신 외부 데이터베이스가 필요합니다.

운영에서 빠뜨리기 쉬운 것들입니다.

- **우아한 종료(graceful shutdown)**: 종료 신호를 받으면 새 요청을 받지 않고 진행 중인 요청을 기다립니다. `axum::serve(...).with_graceful_shutdown(signal)` 을 사용합니다.
- **타임아웃**: 핸들러가 오래 걸리면 `tower::timeout` 이나 `tokio::time::timeout` 으로 상한을 둡니다.
- **관측**: `tracing` 으로 요청 ID, 경로, 상태 코드, 지연을 기록합니다. 민감한 값은 로그에 남기지 않습니다.
- **헬스 체크**: `/healthz` 같은 경로로 프로세스와 의존성 상태를 알립니다.
- **인증·권한**: 키-값 저장소라도 누구나 읽고 쓸 수 있으면 안 됩니다. 토큰 검증 미들웨어를 둡니다.
- **요청 크기 제한**: `DefaultBodyLimit` 등으로 본문 크기를 제한해 메모리 고갈을 막습니다.
- **동시성 제한**: 과도한 연결과 작업을 막기 위해 세마포어나 tower 의 동시성 제한 레이어를 검토합니다.

```rust
let listener = tokio::net::TcpListener::bind("127.0.0.1:3000").await?;
axum::serve(listener, app)
    .with_graceful_shutdown(async {
        tokio::signal::ctrl_c().await.ok();
    })
    .await?;
```

이 코드는 실제 서버를 띄울 때의 모양입니다. 예제와 테스트에서는 네트워크를 열지 않고 `oneshot` 으로 검증합니다.

▶ 오른쪽 IDE의 `examples/01_axum_kv.rs` 를 실행해 보세요. 저장·조회·목록·404·400·삭제를 모두 `oneshot` 으로 검증합니다.

▶ `examples/02_tokio_tasks.rs` 에서는 `JoinSet`, `timeout`, 취소, `watch` 종료 신호를 확인합니다.

## 실무에서는

- **핸들러는 얇게, 도메인은 순수하게.** HTTP 추출과 응답 변환은 핸들러에 두고, 저장소 로직은 별도 타입으로 분리합니다. 그러면 네트워크 없이 단위 테스트할 수 있습니다.
- **상태를 명시적으로 주입합니다.** 전역 변수 대신 `AppState` 로 넘기면 테스트에서 가짜 저장소를 넣을 수 있습니다. 트레이트 객체나 제네릭으로 저장소를 추상화하는 방법도 있습니다.
- **잠금 범위를 코드 리뷰 항목으로.** `.await` 를 사이에 두고 잠금을 잡고 있지 않은지 확인합니다. `tokio::sync` 잠금은 `Send` 경계와 함께 컴파일 오류로 드러나는 경우가 많지만, 논리적 경합은 컴파일러가 잡지 못합니다.
- **오류 코드를 문서화합니다.** `error` 문자열은 클라이언트가 의존하는 계약입니다. 테스트로 고정하고, 변경 시 버전을 올립니다.
- **영속화는 요구사항부터.** 재시작 후 데이터가 살아야 하는가, 여러 인스턴스가 필요한가, 쓰기 처리량은 얼마인가에 따라 SQLite·PostgreSQL·Redis 선택이 달라집니다.
- **관측을 처음부터.** 요청 수, 오류율, p95 지연, 활성 연결 수를 노출합니다. 장애가 난 뒤에 로그를 추가하면 늦습니다.
- **배포 환경의 네트워크를 확인합니다.** 컨테이너에서는 `0.0.0.0` 바인딩이 필요할 수 있고, 리버스 프록시 뒤에서는 클라이언트 IP 와 TLS 종료를 프록시가 담당합니다.
- **비동기 런타임을 막지 않습니다.** 동기 파일 I/O, CPU 집중 작업은 `spawn_blocking` 으로 보냅니다. 핸들러 안의 `std::thread::sleep` 은 금지입니다.

> [!TIP]
> 서비스의 첫 테스트는 "해피 패스"보다 "오류 경로"로 시작하세요. 없는 키, 잘못된 키, 너무 큰 값, 중복 삭제를 먼저 고정하면 계약이 흔들리지 않습니다.

## 정리

- HTTP 계약은 메서드·상태 코드·JSON 스키마로 표현합니다. `PUT`/`DELETE` 의 멱등성과 오류 코드를 일관되게 유지합니다.
- axum 은 Router, 추출자, `IntoResponse` 로 요청과 응답을 조립합니다. 본문 추출자는 마지막에 둡니다.
- 공유 상태는 `Arc<RwLock<...>>` 로 두고 잠금 범위를 최소화합니다. 잠금을 잡은 채 `.await` 하지 않습니다.
- 핸들러 오류는 도메인 타입에서 상태 코드와 JSON 응답으로 매핑합니다. 내부 정보를 노출하지 않습니다.
- `tower::ServiceExt::oneshot` 과 `BodyExt::collect` 로 네트워크 없이 전체 요청 경로를 테스트합니다.
- 영속화·우아한 종료·타임아웃·관측·인증은 서비스의 일부입니다. 처음부터 설계에 넣습니다.

## 다음 강의 예고

다음 강의 [Rust 최신 트렌드](/courses/rust/09-capstone-trends/03-rust-trends)에서는 2026년 12월 기준 Rust 언어와 생태계의 변화를 정리합니다. 2024 에디션 이후의 언어 기능, async 생태계, 리눅스 커널·클라우드·AI 인프라에서의 채택, 채용 시장의 요구사를 확인하고, 이 코스에서 배운 내용을 어떤 순서로 심화할지 로드맵을 만듭니다.

## 더 읽을거리

- [axum — Documentation and examples](https://docs.rs/axum/latest/axum/)
- [tokio — Tutorial](https://tokio.rs/tokio/tutorial)
- [tower — Service trait and middleware](https://docs.rs/tower/latest/tower/)
- [RFC 9110 — HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110)
- [axum example — graceful shutdown](https://github.com/tokio-rs/axum/tree/main/examples/graceful-shutdown)
- [Microsoft REST API Guidelines — error responses](https://github.com/microsoft/api-guidelines)
