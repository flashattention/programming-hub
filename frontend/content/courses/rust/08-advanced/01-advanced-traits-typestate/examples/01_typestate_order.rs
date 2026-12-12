// 타입 상태(typestate)로 주문 흐름을 컴파일 타임에 강제합니다.
// Draft → Paid → Shipped 전이만 허용되며, 잘못된 순서의 호출은 컴파일되지 않습니다.

use std::marker::PhantomData;

#[derive(Debug)]
struct Draft;
#[derive(Debug)]
struct Paid;
#[derive(Debug)]
struct Shipped;

#[derive(Debug)]
struct Order<S> {
    id: u32,
    amount_cents: u64,
    tracking: String,
    // 상태 타입은 값이 아니라 타입 수준 표식이므로 크기를 차지하지 않습니다.
    state: PhantomData<S>,
}

impl<S> Order<S> {
    fn id(&self) -> u32 {
        self.id
    }

    fn amount(&self) -> u64 {
        self.amount_cents
    }
}

impl Order<Draft> {
    fn new(id: u32, amount_cents: u64) -> Self {
        Self {
            id,
            amount_cents,
            tracking: String::new(),
            state: PhantomData,
        }
    }

    fn pay(self) -> Order<Paid> {
        println!("  주문 #{} 결제 완료: {}원", self.id, self.amount_cents / 100);
        Order {
            id: self.id,
            amount_cents: self.amount_cents,
            tracking: self.tracking,
            state: PhantomData,
        }
    }
}

impl Order<Paid> {
    fn ship(self, tracking: &str) -> Order<Shipped> {
        println!("  주문 #{} 배송 시작: {tracking}", self.id);
        Order {
            id: self.id,
            amount_cents: self.amount_cents,
            tracking: tracking.to_string(),
            state: PhantomData,
        }
    }
}

impl Order<Shipped> {
    fn tracking(&self) -> &str {
        &self.tracking
    }
}

fn main() {
    println!("1) 정상 흐름:");
    let draft = Order::<Draft>::new(1001, 1_290_000);
    let paid = draft.pay();
    let shipped = paid.ship("CJ-1234-5678");
    println!(
        "  #{} / {}원 / 운송장 {}",
        shipped.id(),
        shipped.amount() / 100,
        shipped.tracking()
    );

    // 2) 잘못된 순서는 컴파일되지 않습니다. 아래 두 줄의 주석을 풀어 보세요.
    //    error[E0599]: no method named `ship` found for struct `Order<Draft>`
    // let draft = Order::<Draft>::new(1002, 5_000);
    // let _ = draft.ship("CJ-0000");

    // 3) 상태 타입은 크기를 차지하지 않습니다.
    println!(
        "3) Order<Draft>={}B, PhantomData<Draft>={}B",
        std::mem::size_of::<Order<Draft>>(),
        std::mem::size_of::<PhantomData<Draft>>()
    );

    // 4) 상태별 메서드 집합이 다릅니다. 지금 단계에서 쓸 수 있는 것은 id/amount 뿐입니다.
    let fresh = Order::<Draft>::new(1003, 3_500);
    println!("4) 새 주문 #{} / {}원", fresh.id(), fresh.amount() / 100);
}
