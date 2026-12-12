// OnceLock 과 LazyLock: 전역 값을 한 번만 초기화하고 이후에는 공유합니다.
// 실행: rustc --edition 2024 examples/03_once_lock.rs && ./03_once_lock

use std::collections::HashMap;
use std::sync::{LazyLock, OnceLock};
use std::sync::atomic::{AtomicUsize, Ordering};

static INIT_CALLS: AtomicUsize = AtomicUsize::new(0);

#[derive(Debug)]
struct Config {
    service: &'static str,
    retries: u32,
}

// OnceLock: "아직 없으면 초기화, 있으면 그대로" 를 get_or_init 으로 표현합니다.
static CONFIG: OnceLock<Config> = OnceLock::new();

fn config() -> &'static Config {
    CONFIG.get_or_init(|| {
        INIT_CALLS.fetch_add(1, Ordering::SeqCst);
        Config { service: "order-api", retries: 3 }
    })
}

// LazyLock: 선언과 동시에 초기화 식을 적습니다. 첫 접근에서 실행됩니다.
static ROUTES: LazyLock<HashMap<&'static str, &'static str>> = LazyLock::new(|| {
    HashMap::from([
        ("/orders", "order-service"),
        ("/payments", "payment-service"),
        ("/health", "ops"),
    ])
});

fn main() {
    // 1) 첫 호출에서만 초기화됩니다.
    println!("1) 첫 접근: {:?}, 초기화 횟수={}", config(), INIT_CALLS.load(Ordering::SeqCst));
    let first = config();
    let second = config();
    println!(
        "   두 번째 접근: 같은 주소={}, 초기화 횟수={}",
        std::ptr::eq(first, second),
        INIT_CALLS.load(Ordering::SeqCst)
    );

    // 2) get_or_init 에 넘긴 클로저는 값이 없을 때만 실행됩니다.
    let lazy_value = CONFIG.get_or_init(|| {
        INIT_CALLS.fetch_add(1, Ordering::SeqCst);
        Config { service: "다른 값", retries: 99 }
    });
    println!("2) 이미 초기화됨: service={}, 초기화 횟수={}", lazy_value.service, INIT_CALLS.load(Ordering::SeqCst));

    // 3) LazyLock 은 첫 사용 시 초기화되고, 이후에는 &'static 으로 공유됩니다.
    println!("3) /orders → {:?}", ROUTES.get("/orders"));
    println!("   라우트 수 = {}, /health → {:?}", ROUTES.len(), ROUTES.get("/health"));

    // 4) OnceLock::set 은 직접 한 번만 설정할 수 있습니다. 두 번째 set 은 Err 를 돌려줍니다.
    static LIMIT: OnceLock<u32> = OnceLock::new();
    println!("4) 첫 set = {:?}", LIMIT.set(100));
    println!("   두 번째 set = {:?}, 값 = {:?}", LIMIT.set(200), LIMIT.get());

    // 5) 전역 상태는 테스트에서 초기화 순서를 만들기 어렵습니다.
    //    가능하면 의존성 주입(함수 인자)을 쓰고, 정말 전역이 필요한 설정·싱글턴에만 사용합니다.
    println!("5) OnceLock/LazyLock 은 불변 전역 초기화에 적합");
}
