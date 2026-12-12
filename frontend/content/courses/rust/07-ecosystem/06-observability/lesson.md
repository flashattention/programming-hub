---
title: "로깅과 관측 — tracing"
summary: "로그·메트릭·트레이스의 역할을 구분하고, tracing 의 span 과 event 로 요청 흐름을 추적합니다. 구조화 필드와 JSON 로그, 필터·레이어 구성, 고카디널리티 함정, OpenTelemetry 연계까지 운영 관점에서 정리합니다."
duration: 60
level: 중급
tags: [rust, tracing, logging, observability, metrics, opentelemetry]
requiresKey: false
objectives:
  - "로그·메트릭·트레이스가 각각 어떤 질문에 답하는지 구분할 수 있다"
  - "tracing 의 span 과 event, 필드로 요청 흐름을 구조화해 기록할 수 있다"
  - "비동기 작업에서 span 을 .instrument() 로 전파하고 부모·자식 관계를 만들 수 있다"
  - "EnvFilter 와 레이어로 로그 수준·출력 형식을 환경별로 구성할 수 있다"
  - "메트릭 레이블의 카디널리티와 민감 정보 노출을 판단해 안전한 계측을 설계할 수 있다"
---

## 왜 필요한가요?

장애가 났을 때 가장 먼저 하는 질문은 "무엇이 느린가, 어디서 실패했나, 얼마나 자주인가"입니다. `println!` 은 이 질문에 답하지 못합니다. 출력에 시간도, 요청 ID 도, 구조도 없기 때문입니다. 로그 파일을 `grep` 으로 뒤지다 보면 같은 시각의 다른 요청과 섞이고, 프로덕션에서는 로그 양이 너무 많아 필요한 줄을 찾기 어렵습니다.

관측(observability)은 세 가지 신호를 함께 씁니다.

| 신호 | 답하는 질문 | 예 |
|---|---|---|
| 로그(log) | 무슨 일이 일어났나? | "주문 9001 결제 실패: 카드 거절" |
| 메트릭(metric) | 얼마나 자주, 얼마나 느린가? | 초당 요청 수, p99 지연, 5xx 비율 |
| 트레이스(trace) | 어느 구간이 느린가? | API → DB → 결제사 호출의 구간별 시간 |

로그만 있으면 "이 요청이 느렸다"는 알 수 있지만 전체적인 추세는 모릅니다. 메트릭만 있으면 "5xx 가 늘었다"는 알지만 어떤 요청인지 모릅니다. 트레이스만 있으면 개별 요청은 보이지만 장기 추세는 약합니다. 세 신호를 **같은 요청 ID·trace ID 로 연결**할 때 비로소 원인을 좁힐 수 있습니다.

Rust 의 `tracing` 은 이 연결을 언어 수준에서 지원합니다. `log` 크레이트처럼 문자열을 남기는 대신, **구조화된 필드**와 **span 트리**를 만듭니다. 비동기 작업에서도 span 이 `.await` 를 넘어 유지되도록 설계되어 tokio 서비스에 잘 맞습니다. 이번 강의에서는 tracing 의 사용법과 함께, 로그를 많이 남기는 것보다 **의미 있는 신호를 설계하는 것**이 왜 중요한지 다룹니다.

## 핵심 개념 1: tracing 의 두 가지 — span 과 event

`tracing` 에는 두 종류의 기록이 있습니다.

- **event**: 특정 시점에 일어난 일입니다. `info!`, `warn!`, `error!` 로 남깁니다.
- **span**: 시간 구간을 가진 작업 단위입니다. 시작과 끝이 있고, 자식 span 을 가집니다.

```rust
use tracing::{info, info_span};

let span = info_span!("checkout", order_id = 9001, customer_id = 501);
let _guard = span.enter();

info!(total_cents = 93_000, "order paid");
// _guard 가 drop 되면 span 이 닫힙니다.
```

`info_span!` 의 첫 인자는 span 이름이고, 나머지는 필드입니다. `enter()` 는 현재 스레드의 span 컨텍스트에 들어가고, 반환된 guard 가 drop 될 때 나옵니다. 같은 스레드에서 발생한 event 는 이 span 에 속합니다.

event 의 필드는 `key = value` 로 적습니다. 문자열은 그대로, `Display` 는 `%`, `Debug` 는 `?` 를 붙입니다.

```rust
#[derive(Debug)]
struct Customer { id: u64, name: String }

let customer = Customer { id: 501, name: String::from("김서연") };
info!(customer_id = customer.id, customer = ?customer, "고객 조회");
info!(customer_name = %customer.name, "이름만 문자열로");
info!(order_id = 9001, "주문 조회");
```

필드를 문자열에 섞지 않는 것이 핵심입니다. `info!("order {} paid", id)` 는 로그 수집기에서 `order_id` 로 검색할 수 없습니다. `info!(order_id = id, "order paid")` 는 JSON 으로 내보낼 때 `{"order_id":9001}` 이 됩니다.

레벨은 다섯 단계입니다.

| 레벨 | 쓰는 경우 |
|---|---|
| `ERROR` | 요청 실패, 데이터 손실, 즉시 조치 필요 |
| `WARN` | 회복했지만 주의가 필요한 상황(재시도, 한도 근접) |
| `INFO` | 정상 상태 변화, 요청 완료 요약 |
| `DEBUG` | 개발·장애 분석용 상세 |
| `TRACE` | 프레임워크 내부 수준의 매우 상세한 기록 |

운영 기본은 `INFO` 입니다. `DEBUG` 를 항상 켜면 비용과 노이즈가 커집니다. 대신 장애 조사 때 `RUST_LOG=debug` 로 올리거나, 특정 모듈만 상세히 켭니다.

> [!NOTE]
> span 은 `enter()` 없이도 `in_scope` 로 감쌀 수 있습니다. `span.in_scope(|| { ... })` 는 클로저 동안만 컨텍스트를 적용합니다. 비동기 코드에서는 스레드가 바뀔 수 있으므로 `enter()` guard 를 `.await` 너머로 들고 가지 말고 `.instrument(span)` 을 씁니다.

## 핵심 개념 2: 비동기에서 span 전파

`enter()` 는 스레드 로컬 컨텍스트를 씁니다. async 작업은 `.await` 에서 다른 스레드로 옮겨갈 수 있으므로, guard 를 그대로 들고 가면 span 이 엉뚱한 작업에 붙을 수 있습니다. `tracing::Instrument` 트레이트를 쓰면 future 자체에 span 을 붙입니다.

```rust
use tracing::{Instrument, info, info_span};

async fn handle_order(order_id: u64) {
    info!("start");
    tokio::task::yield_now().await;
    info!("done");
}

let span = info_span!("http_request", request_id = "req-1", route = "/orders");
handle_order(9001).instrument(span).await;
```

이렇게 하면 `handle_order` 안의 event 와 그 안에서 만든 자식 span 이 모두 `http_request` 아래에 들어갑니다. `#[tracing::instrument]` 속성 매크로를 쓰면 함수 인자를 자동으로 필드로 잡습니다.

```rust
#[tracing::instrument(skip(state), fields(order_id = order.id))]
async fn process(state: AppState, order: Order) -> Result<(), AppError> {
    // order_id 필드가 span 에 붙고, state 는 기록하지 않습니다.
    Ok(())
}
```

`skip` 은 크기가 크거나 민감한 인자를 제외합니다. `fields(...)` 로 원하는 필드만 추가합니다. 모든 인자를 자동 기록하면 비밀번호·토큰이 로그에 남을 수 있으니, 기본은 명시적으로 고르는 편이 안전합니다.

```mermaid
flowchart TD
    A["http_request<br/>request_id=req-1"] --> B["db.query<br/>table=orders"]
    A --> C["payment.charge<br/>provider=pg"]
    C --> D["retry<br/>attempt=2"]
    A --> E["response<br/>status=200"]
```

span 트리는 이렇게 요청 하나의 구간을 보여 줍니다. DB 조회가 느린지, 결제사 호출이 느린지, 재시도가 있었는지 한눈에 알 수 있습니다. 로그만으로는 이 구조를 복원하기 어렵습니다.

부모를 명시하려면 `parent` 필드를 씁니다. 백그라운드 작업을 요청과 분리하고 싶을 때 유용합니다.

```rust
let root = info_span!("batch_job", job_id = "settle-2026-12-01");
let child = info_span!(parent: &root, "chunk", index = 3);
```

## 핵심 개념 3: 구조화 로그와 JSON

운영 환경에서는 로그를 사람이 읽는 것보다 수집기가 읽는 경우가 많습니다. JSON 한 줄이 한 이벤트인 **JSON Lines** 형식이 일반적입니다. `tracing-subscriber` 의 `json()` 레이어가 이 형식을 만듭니다.

```rust
tracing_subscriber::fmt()
    .json()
    .with_ansi(false)
    .with_current_span(true)
    .with_span_list(true)
    .init();
```

`with_current_span` 은 event 가 속한 현재 span 의 필드를, `with_span_list` 는 조상 span 목록을 포함합니다. 출력은 대략 다음과 같습니다.

```json
{"timestamp":"2026-12-01T09:00:00Z","level":"INFO","fields":{"message":"order paid","order_id":9001},"span":{"request_id":"req-1"},"target":"checkout"}
```

필드 이름은 안정적으로 유지합니다. 대시보드와 알림이 `order_id` 를 기준으로 걸려 있는데 이름을 `orderId` 로 바꾸면 조용히 깨집니다. 로그 스키마도 API 처럼 계약입니다.

사람이 읽기 좋은 형식과 기계가 읽기 좋은 형식을 환경별로 나눕니다.

```rust
let filter = tracing_subscriber::EnvFilter::try_from_default_env()
    .unwrap_or_else(|_| tracing_subscriber::EnvFilter::new("info"));

if std::env::var("LOG_FORMAT").as_deref() == Ok("json") {
    tracing_subscriber::fmt().json().with_env_filter(filter).init();
} else {
    tracing_subscriber::fmt().with_env_filter(filter).init();
}
```

`EnvFilter` 는 `RUST_LOG` 문법을 지원합니다. `RUST_LOG=info,my_app::db=debug,tower_http=warn` 처럼 모듈별로 조절합니다. 이 기능은 장애 때 재배포 없이 로그 수준을 올리는 데 유용합니다. 다만 대상(target) 이름이 모듈 경로이므로, 라이브러리 구조를 바꾸면 필터도 함께 바뀝니다.

> [!WARNING]
> 로그에 비밀번호·토큰·주민등록번호·카드번호를 남기지 않습니다. 요청 본문을 통째로 로그에 찍는 미들웨어는 특히 위험합니다. 이메일·전화번호는 마스킹하고, 결제 정보는 아예 기록하지 않습니다. 디버그 로그도 운영에서 수집될 수 있다고 가정합니다.

## 핵심 개념 4: 레이어와 필터 구성

`tracing-subscriber` 는 **레이어**를 조합할 수 있습니다. 한 이벤트를 콘솔에는 사람이 읽게, 파일에는 JSON 으로, 동시에 다른 필터로 보낼 수 있습니다.

```rust
use tracing_subscriber::{Layer, filter::LevelFilter, layer::SubscriberExt, util::SubscriberInitExt};

let console = tracing_subscriber::fmt::layer()
    .with_target(false)
    .with_filter(LevelFilter::INFO);

let debug_file = tracing_subscriber::fmt::layer()
    .json()
    .with_writer(std::io::stderr)
    .with_filter(LevelFilter::DEBUG);

tracing_subscriber::registry()
    .with(console)
    .with(debug_file)
    .init();
```

`registry()` 가 기본 구독자이고, `.with(layer)` 로 기능을 쌓습니다. 각 레이어에 `with_filter` 를 붙이면 레이어별로 수준을 다르게 할 수 있습니다. 전역 필터 하나만 쓰는 것보다 유연하지만, 너무 많은 레이어는 복잡해집니다. 보통 콘솔·파일·OTel 세 개면 충분합니다.

테스트에서는 출력을 캡처해 검증합니다. `fmt().with_writer(buffer)` 에 `MakeWriter` 를 구현한 버퍼를 넘기면 로그를 메모리에 모을 수 있습니다. 샌드박스 예제가 이 방식을 씁니다. 전역 구독자는 프로세스당 한 번만 설정할 수 있으므로, 테스트에서는 `tracing::subscriber::with_default` 로 스코프를 한정하는 방법도 있습니다.

```rust
let subscriber = tracing_subscriber::fmt().with_writer(buffer).finish();
tracing::subscriber::with_default(subscriber, || {
    info!(order_id = 1, "test event");
});
```

라이브러리를 만든다면 전역 구독자를 `init()` 하지 않습니다. 라이브러리는 `tracing` 매크로만 쓰고, 구독자 설정은 애플리케이션이 결정하게 합니다. 그래야 라이브러리를 쓰는 서비스가 자기 로깅 정책을 유지할 수 있습니다.

## 핵심 개념 5: 메트릭 — 숫자로 추세 보기

로그는 개별 사건, 메트릭은 집계입니다. 메트릭의 기본 타입은 다음과 같습니다.

| 타입 | 의미 | 예 |
|---|---|---|
| counter | 단조 증가 | 요청 수, 오류 수 |
| gauge | 오르내리는 현재 값 | 대기 연결 수, 큐 길이 |
| histogram | 분포 | 지연 시간, 요청 크기 |

서비스 모니터링에는 **RED** 방법이 실용적입니다.

- **Rate**: 초당 요청 수
- **Errors**: 실패 요청 수 또는 비율
- **Duration**: 지연 시간 분포(p50, p95, p99)

리소스 관점에서는 **USE**(Utilization, Saturation, Errors)를 봅니다. CPU 사용률, 큐 대기, 오류율입니다.

메트릭 레이블은 **낮은 카디널리티**를 유지해야 합니다. `status=500`, `route=/orders/{id}`, `method=GET` 은 괜찮습니다. `user_id`, `request_id`, `order_id` 를 레이블로 넣으면 값마다 시계열이 생겨 저장소가 폭발합니다. 개별 요청 추적은 트레이스와 로그의 역할입니다.

```rust
use std::sync::atomic::{AtomicU64, Ordering};

#[derive(Default)]
struct Metrics {
    requests: AtomicU64,
    errors: AtomicU64,
    total_ms: AtomicU64,
}

impl Metrics {
    fn record(&self, duration_ms: u64, status: u16) {
        self.requests.fetch_add(1, Ordering::Relaxed);
        self.total_ms.fetch_add(duration_ms, Ordering::Relaxed);
        if status >= 500 {
            self.errors.fetch_add(1, Ordering::Relaxed);
        }
    }
}
```

프로세스 안의 원자 카운터는 빠르지만, 여러 인스턴스의 값을 합치려면 외부 시스템으로 내보내야 합니다. Prometheus 형식이면 `/metrics` 엔드포인트에 텍스트로 노출하고, OTel 이면 SDK 의 meter 로 기록합니다. 이 샌드박스에는 메트릭 크레이트가 없으므로 원자 카운터로 개념을 보여 줍니다.

지연 시간은 평균보다 **백분위**가 중요합니다. 평균 50ms 라도 p99 가 2초면 일부 사용자는 매우 느립니다. 히스토그램 버킷을 정할 때는 SLO 경계(예: 100ms, 300ms, 1s)를 포함합니다.

## 핵심 개념 6: OpenTelemetry 와 컨텍스트 전파

여러 서비스가 얽히면 요청이 A → B → C 로 이어집니다. 이때 trace ID 가 서비스 경계를 넘어 전파되어야 전체 흐름을 볼 수 있습니다. **OpenTelemetry(OTel)** 는 트레이스·메트릭·로그의 표준 API 와 전송 형식을 정의합니다.

Rust 에서는 `tracing` 을 OTel 로 내보내는 `tracing-opentelemetry` 조합을 흔히 씁니다. 애플리케이션은 계속 `tracing` 매크로를 쓰고, 레이어가 span 을 OTel span 으로 변환합니다.

```rust
use opentelemetry::trace::TracerProvider;
use opentelemetry_sdk::trace::SdkTracerProvider;
use tracing_subscriber::layer::SubscriberExt;
use tracing_subscriber::util::SubscriberInitExt;

// 개념 예시: 크레이트 버전에 따라 builder 이름이 다를 수 있습니다.
let exporter = opentelemetry_otlp::SpanExporter::builder()
    .with_tonic()
    .build()?;
let provider = SdkTracerProvider::builder()
    .with_batch_exporter(exporter)
    .build();
let tracer = provider.tracer("catalog");

tracing_subscriber::registry()
    .with(tracing_opentelemetry::layer().with_tracer(tracer))
    .with(tracing_subscriber::fmt::layer())
    .init();
```

프로세스가 끝나기 전에 `provider.shutdown()` 을 호출해 배치된 span 을 내보내야 마지막 구간이 유실되지 않습니다.

HTTP 경계에서는 `traceparent` 헤더(W3C Trace Context)로 컨텍스트를 주고받습니다. 클라이언트가 보낸 trace ID 를 이어받아야 분산 트레이스가 끊기지 않습니다. `tower-http` 의 `TraceLayer` 는 요청 span 을 만들고, OTel 레이어가 헤더에서 부모 컨텍스트를 추출합니다.

샘플링도 중요합니다. 모든 요청의 트레이스를 저장하면 비용이 큽니다. 보통 1~10%를 샘플링하고, 오류·느린 요청은 우선 보존하는 **tail sampling** 을 씁니다. 샘플링해도 메트릭과 오류 로그는 모두 남깁니다.

```mermaid
flowchart LR
    A["서비스 A"] -->|"traceparent"| B["서비스 B"]
    B -->|"traceparent"| C["서비스 C"]
    A -.-> D["OTel Collector"]
    B -.-> D
    C -.-> D
    D --> E["저장·조회<br/>Jaeger·Tempo"]
```

OTel Collector 를 중간에 두면 백엔드를 바꿔도 애플리케이션 코드를 고치지 않아도 됩니다. Collector 에서 샘플링·배치·재시도·속성 필터링을 처리합니다.

> [!IMPORTANT]
> trace ID 를 로그에 남깁니다. 로그와 트레이스를 연결하는 유일한 열쇠입니다. `tracing-opentelemetry` 를 쓰면 현재 span 의 trace ID 를 필드로 넣을 수 있습니다. 장애 대응 문서에 "trace ID 로 조회" 경로를 적어 둡니다.

## 핵심 개념 7: 무엇을 로그로 남길 것인가

로그를 많이 남기는 것과 관측이 좋은 것은 다릅니다. 다음 기준이 도움이 됩니다.

- **상태 변화와 결정을 남깁니다.** 주문 생성, 결제 승인, 재고 차감, 외부 호출 실패처럼 "왜 이 결과가 나왔는지"를 설명하는 사건입니다.
- **반복되는 정상 경로는 요약합니다.** 요청마다 시작·종료를 모두 남기면 양이 폭발합니다. 완료 시 한 줄에 상태·지연·핵심 ID 를 담습니다.
- **오류에는 맥락을 붙입니다.** 입력 ID, 시도 횟수, 외부 서비스 이름, 오류 코드를 필드로 넣습니다. 스택 트레이스만으로는 재현이 어렵습니다.
- **비밀과 개인정보를 마스킹합니다.** 이메일은 첫 글자만, 카드번호는 끝 네 자리만 남기는 식입니다. 원문이 필요하면 암호화된 별도 저장소를 씁니다.
- **요청 ID 를 전 구간에 전파합니다.** 진입점에서 만들고 응답 헤더와 모든 로그에 넣습니다.

로그 비용도 고려합니다. JSON 로그는 사람용보다 크고, 필드가 많을수록 저장 비용이 늘어납니다. `INFO` 에서는 요약 필드만, `DEBUG` 에서 상세를 남기는 식으로 계층을 나눕니다.

▶ 오른쪽 IDE의 `examples/01_spans_events.rs` 를 실행해 보세요. span 안의 event 와 span 밖의 event 가 어떻게 다르게 출력되는지 확인합니다.

▶ `examples/02_structured_json.rs` 에서는 로그를 메모리 버퍼에 JSON 으로 모아 필드와 span 정보를 검증합니다.

▶ `examples/03_async_spans_metrics.rs` 에서는 `.await` 를 넘는 span 전파와 요청 메트릭 집계를 확인합니다.

## 실무에서는

- **구조화 필드를 강제합니다.** 코드 리뷰에서 `info!("... {}", x)` 대신 `info!(x, "...")` 를 요구합니다. 검색·집계·알림이 필드에 의존합니다.
- **로그 스키마를 문서화합니다.** `request_id`, `route`, `status`, `duration_ms`, `error_code` 같은 공통 필드를 정하고 서비스마다 같은 이름을 씁니다.
- **오류 로그에 민감 정보를 넣지 않습니다.** DB 오류 메시지에는 쿼리와 값이 포함될 수 있습니다. 사용자 응답에는 일반 문구를, 내부 로그에는 정제된 원인을 남깁니다.
- **알림은 메트릭으로 겁니다.** 로그 패턴 알림은 오탐과 누락이 많습니다. 5xx 비율, p99 지연, 큐 길이 같은 메트릭에 SLO 기반 알림을 둡니다.
- **대시보드는 요청 흐름 순서로 만듭니다.** 진입 트래픽 → 서비스 지연 → DB 지연 → 외부 의존성 → 오류율. 장애 때 어디부터 볼지 정해집니다.
- **카디널리티를 감시합니다.** 메트릭 레이블에 ID 를 넣지 않고, 트레이스 샘플링 비율을 조정합니다. 저장 비용이 급증하면 대개 이 두 곳이 원인입니다.
- **구독자 초기화를 한곳에 둡니다.** `main` 초기에 로깅을 설정하고, 라이브러리에는 `init()` 을 넣지 않습니다. 테스트에서는 `with_default` 로 격리합니다.

## 정리

- 로그는 사건, 메트릭은 집계, 트레이스는 구간입니다. 같은 요청 ID·trace ID 로 연결할 때 원인 분석이 빨라집니다.
- tracing 의 event 는 시점, span 은 구간입니다. 필드를 key=value 로 두어 구조화하고, 문자열 보간으로 필드를 숨기지 않습니다.
- async 에서는 `.instrument(span)` 으로 future 에 span 을 붙입니다. `enter()` guard 를 `.await` 너머로 들고 가지 않습니다.
- JSON 로그와 `EnvFilter` 로 환경별 출력을 구성하고, 필드 이름을 계약처럼 유지합니다.
- 메트릭은 counter·gauge·histogram 으로 나누고, RED/USE 관점과 낮은 카디널리티 레이블을 지킵니다.
- OpenTelemetry 는 서비스 경계를 넘는 trace 전파와 표준 export 를 제공하며, 샘플링과 Collector 로 비용을 조절합니다.
- 좋은 관측은 로그 양이 아니라 **의미 있는 상태 변화·오류 맥락·집계**를 남기는 것입니다.

## 다음 강의 예고

다음 강의 [매크로](/courses/rust/07-ecosystem/07-macros) 에서는 `macro_rules!` 로 반복 코드를 줄이고, 위생(hygiene)과 절차적 매크로의 구조를 읽는 법을 배웁니다. 이번 강의에서 쓴 `info!`·`json!` 같은 매크로가 어떻게 만들어지는지 이해하면 라이브러리 코드를 읽는 눈이 넓어집니다.

## 더 읽을거리

- [tracing — Documentation](https://docs.rs/tracing/latest/tracing/)
- [tracing-subscriber — Documentation](https://docs.rs/tracing-subscriber/latest/tracing_subscriber/)
- [OpenTelemetry — Rust](https://opentelemetry.io/docs/languages/rust/)
- [Google SRE Book — Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/)
- [W3C Trace Context](https://www.w3.org/TR/trace-context/)
