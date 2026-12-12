// 정답: 가격 캐시와 감사 로그 — 내부 가변성
//
// &self 메서드만으로 캐시 통계를 갱신하고, 여러 핸들이 같은 로그를 공유하며,
// 스레드들이 하나의 티켓 카운터를 안전하게 증가시키는 코드를 완성하세요.
// 지금은 빈 값을 돌려주어 채점에서 실패합니다.
//
// 1. PriceCache::get_or_insert_with(&self, key, compute)
//    - 캐시에 key 가 있으면 값을 돌려주고 hits 를 1 올립니다.
//    - 없으면 compute() 를 호출해 값을 저장하고 misses 를 1 올린 뒤 돌려줍니다.
//    - compute 는 캐시에 없을 때만 호출되어야 합니다.
// 2. PriceCache::stats(&self) -> (u64, u64)  // (hits, misses)
// 3. AuditLog::record(&self, message) / snapshot(&self) -> Vec<String> / len(&self) -> usize
//    AuditLog 는 Clone 이며, clone 한 핸들들이 같은 Vec 을 공유해야 합니다.
// 4. sell_tickets(workers, per_worker) -> u64
//    workers 개의 스레드가 각자 per_worker 번씩 카운터를 증가시키고, 최종 값을 돌려줍니다.
//    Arc<Mutex<u64>> 를 사용하고 잠금 범위를 짧게 유지하세요.
// 5. build_id() -> &'static str
//    OnceLock 에 "build-2026-12" 를 한 번만 초기화하고, 이후 같은 참조를 돌려줍니다.
//    INIT_COUNT 로 실제 초기화 횟수를 셀 수 있습니다.

use std::cell::{Cell, RefCell};
use std::collections::HashMap;
use std::rc::Rc;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex, OnceLock};
use std::thread;

struct PriceCache {
    prices: RefCell<HashMap<String, u64>>,
    hits: Cell<u64>,
    misses: Cell<u64>,
}

impl PriceCache {
    fn new() -> Self {
        PriceCache {
            prices: RefCell::new(HashMap::new()),
            hits: Cell::new(0),
            misses: Cell::new(0),
        }
    }

    fn get_or_insert_with<F>(&self, key: &str, compute: F) -> u64
    where
        F: FnOnce() -> u64,
    {
        if let Some(value) = self.prices.borrow().get(key) {
            let value = *value;
            self.hits.set(self.hits.get() + 1);
            return value;
        }
        // compute 는 RefCell 을 빌린 상태에서 호출하지 않습니다.
        // compute 가 캐시를 다시 건드리면 런타임 빌림 오류가 나기 때문입니다.
        let value = compute();
        self.prices.borrow_mut().insert(key.to_string(), value);
        self.misses.set(self.misses.get() + 1);
        value
    }

    fn stats(&self) -> (u64, u64) {
        (self.hits.get(), self.misses.get())
    }

    #[allow(dead_code)]
    fn cached(&self) -> usize {
        self.prices.borrow().len()
    }
}

#[derive(Clone)]
struct AuditLog {
    entries: Rc<RefCell<Vec<String>>>,
}

impl AuditLog {
    fn new() -> Self {
        AuditLog { entries: Rc::new(RefCell::new(Vec::new())) }
    }

    fn record(&self, message: &str) {
        self.entries.borrow_mut().push(message.to_string());
    }

    fn snapshot(&self) -> Vec<String> {
        self.entries.borrow().clone()
    }

    fn len(&self) -> usize {
        self.entries.borrow().len()
    }
}

static INIT_COUNT: AtomicUsize = AtomicUsize::new(0);
static BUILD_ID: OnceLock<String> = OnceLock::new();

fn build_id() -> &'static str {
    BUILD_ID.get_or_init(|| {
        INIT_COUNT.fetch_add(1, Ordering::SeqCst);
        String::from("build-2026-12")
    })
}

fn sell_tickets(workers: usize, per_worker: usize) -> u64 {
    let counter = Arc::new(Mutex::new(0u64));
    let mut handles = Vec::new();
    for _ in 0..workers {
        let shared = Arc::clone(&counter);
        handles.push(thread::spawn(move || {
            for _ in 0..per_worker {
                *shared.lock().expect("뮤텍스 독") += 1;
            }
        }));
    }
    for handle in handles {
        handle.join().expect("스레드 패닉");
    }
    *counter.lock().expect("뮤텍스 독")
}

fn main() {
    // ---- 자가 채점
    // 1~2. PriceCache
    let cache = PriceCache::new();
    let mut computed = 0;
    let test = cache.get_or_insert_with("keyboard", || {
        computed += 1;
        50_000
    });
    assert_eq!(test, 50_000, "get_or_insert_with: compute 결과를 돌려줘야 합니다");
    assert_eq!(cache.stats(), (0, 1), "stats: 첫 조회는 miss 여야 합니다");
    let again = cache.get_or_insert_with("keyboard", || {
        computed += 1;
        999
    });
    assert_eq!(again, 50_000, "get_or_insert_with: 캐시된 값을 돌려줘야 합니다");
    assert_eq!(computed, 1, "get_or_insert_with: compute 는 miss 일 때만 호출되어야 합니다");
    assert_eq!(cache.stats(), (1, 1), "stats: 두 번째 조회는 hit 여야 합니다");
    assert_eq!(cache.get_or_insert_with("mouse", || 30_000), 30_000, "get_or_insert_with: 새 키");
    assert_eq!(cache.stats(), (1, 2), "stats: 새 키는 miss 로 집계됩니다");
    assert_eq!(cache.cached(), 2, "cached: 서로 다른 키 2개가 저장되어야 합니다");

    // 3. AuditLog
    let log = AuditLog::new();
    let handle_a = log.clone();
    let handle_b = log.clone();
    handle_a.record("주문 생성");
    handle_b.record("결제 승인");
    log.record("배송 시작");
    assert_eq!(log.len(), 3, "AuditLog: clone 한 핸들의 기록이 모두 보여야 합니다");
    assert_eq!(
        log.snapshot(),
        vec!["주문 생성".to_string(), "결제 승인".to_string(), "배송 시작".to_string()],
        "AuditLog: 기록 순서가 유지되어야 합니다"
    );
    assert_eq!(handle_a.len(), 3, "AuditLog: 다른 핸들에서도 같은 길이여야 합니다");

    // 4. sell_tickets
    assert_eq!(sell_tickets(4, 250), 1_000, "sell_tickets: 4 × 250 = 1000 이어야 합니다");
    assert_eq!(sell_tickets(1, 1), 1, "sell_tickets: 최소 입력도 동작해야 합니다");

    // 5. build_id
    let first = build_id();
    let second = build_id();
    assert_eq!(first, "build-2026-12", "build_id: 초기화 값이 틀렸습니다");
    assert!(std::ptr::eq(first, second), "build_id: 매번 같은 &'static str 을 돌려줘야 합니다");
    assert_eq!(INIT_COUNT.load(Ordering::SeqCst), 1, "build_id: 초기화는 한 번만 일어나야 합니다");

    println!("✅ 모든 테스트 통과!");
}
