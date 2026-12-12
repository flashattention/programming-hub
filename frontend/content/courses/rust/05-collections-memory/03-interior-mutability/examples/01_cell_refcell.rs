// Cell 과 RefCell: &self 로도 값을 고치는 내부 가변성(interior mutability).
// 실행: rustc --edition 2024 examples/01_cell_refcell.rs && ./01_cell_refcell

use std::cell::{Cell, RefCell};
use std::rc::Rc;

// Cell<T>: 값을 통째로 읽고 쓰는 단순한 칸. Copy 타입 카운터에 적합합니다.
struct Metrics {
    requests: Cell<u64>,
    errors: Cell<u64>,
}

impl Metrics {
    fn new() -> Self {
        Metrics { requests: Cell::new(0), errors: Cell::new(0) }
    }

    // &self 인데도 내부 값을 바꿉니다. 호출자에게 &mut 를 요구하지 않습니다.
    fn record(&self, ok: bool) {
        self.requests.set(self.requests.get() + 1);
        if !ok {
            self.errors.set(self.errors.get() + 1);
        }
    }

    fn error_rate(&self) -> f64 {
        let total = self.requests.get();
        if total == 0 { 0.0 } else { self.errors.get() as f64 / total as f64 }
    }
}

fn main() {
    // 1) Cell: Copy 값이면 get/set 으로 간단히 읽고 씁니다.
    let metrics = Metrics::new();
    for ok in [true, true, false, true, false] {
        metrics.record(ok);
    }
    println!(
        "1) 요청={}, 오류={}, 오류율={:.2}",
        metrics.requests.get(),
        metrics.errors.get(),
        metrics.error_rate()
    );

    // 2) RefCell: borrow()/borrow_mut() 로 참조를 빌리되, 검사를 런타임에 합니다.
    //    Rc<RefCell<Vec<_>>> 는 "여러 곳이 소유하고, 각자 잠깐씩 고치는" 대표 패턴입니다.
    let log = Rc::new(RefCell::new(Vec::new()));
    let writer_a = Rc::clone(&log);
    let writer_b = Rc::clone(&log);

    writer_a.borrow_mut().push("A: 주문 생성".to_string());
    writer_b.borrow_mut().push("B: 결제 승인".to_string());
    log.borrow_mut().push("A: 배송 시작".to_string());

    println!("2) 로그 {}건: {:?}", log.borrow().len(), log.borrow());

    // 3) 빌림이 겹치면 RefCell 은 패닉 대신 try_borrow_mut 로 Err 를 돌려줍니다.
    let read = log.borrow(); // 공유 빌림 하나
    match log.try_borrow_mut() {
        Ok(_) => println!("3) 예상과 달리 가변 빌림 성공"),
        Err(e) => println!("3) 가변 빌림 거부됨: {e}"),
    }
    drop(read); // 공유 빌림을 놓아 줍니다.
    println!("   공유 빌림 해제 후 try_borrow_mut 성공={}", log.try_borrow_mut().is_ok());

    // 4) Cell::take 는 값을 꺼내고 Default 를 남깁니다. RefCell 없이도 한 번에 꺼낼 수 있습니다.
    let slot: Cell<Option<String>> = Cell::new(Some("배송 준비".to_string()));
    let taken = slot.take();
    println!("4) 꺼낸 값={taken:?}, 남은 값={:?}", slot.take());

    // 5) RefCell 의 borrow 횟수는 런타임 비용입니다. 뜨거운 루프에서는
    //    borrow_mut 을 한 번만 잡고 여러 번 고치는 편이 좋습니다.
    {
        let mut entries = log.borrow_mut();
        for i in 0..3 {
            entries.push(format!("배치 {i}"));
        }
    }
    println!("5) 배치 추가 후 {}건", log.borrow().len());
}
