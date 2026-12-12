// tracing 의 span 과 event 기본 사용법입니다.
//
// - event: info!, warn!, error! 같은 매크로로 "지금 일어난 일"을 남깁니다.
// - span: 여러 event 를 하나의 작업 단위로 묶습니다. enter/exit 구간이 로그에 표시됩니다.
//
// 출력은 stderr 로 나갑니다. 실행하면 타임스탬프와 함께 로그가 보입니다.

use tracing::{debug, info, info_span, warn};
use tracing_subscriber::fmt;

fn main() {
    fmt()
        .with_max_level(tracing::Level::INFO)
        .with_target(false)
        .without_time()
        .init();

    info!(service = "catalog", version = "0.1.0", "서비스 시작");

    let request = info_span!("request", request_id = "req-1", route = "/orders");
    let _guard = request.enter();

    info!(order_id = 9001, total_cents = 93_000, "주문 생성");
    debug!(cache = "miss", "캐시 조회"); // INFO 레벨에서는 출력되지 않습니다.
    warn!(remaining = 3, "재고가 적습니다");

    // guard 를 먼저 풀고 다음 span 으로 넘어갑니다.
    drop(_guard);

    let batch = info_span!("batch", job = "settlement");
    batch.in_scope(|| {
        info!(rows = 42, "정산 배치 처리");
    });

    println!("✅ span·event 출력 확인 완료 (위 로그는 stderr)");
}
