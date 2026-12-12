// Iterator 트레이트 직접 구현: Countdown, Fibonacci, IntoIterator
// next 만 구현하면 map, filter, sum, collect 등 모든 기능을 얻습니다.

#[derive(Debug)]
struct Countdown {
    current: u32,
}

impl Countdown {
    fn new(start: u32) -> Self {
        Self { current: start }
    }
}

impl Iterator for Countdown {
    type Item = u32;

    fn next(&mut self) -> Option<Self::Item> {
        if self.current == 0 {
            None
        } else {
            let value = self.current;
            self.current -= 1;
            Some(value)
        }
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        let remaining = self.current as usize;
        (remaining, Some(remaining))
    }
}

impl std::iter::FusedIterator for Countdown {}

struct Fibonacci {
    a: u64,
    b: u64,
}

impl Fibonacci {
    fn new() -> Self {
        Self { a: 0, b: 1 }
    }
}

impl Iterator for Fibonacci {
    type Item = u64;

    fn next(&mut self) -> Option<Self::Item> {
        let value = self.a;
        self.a = self.b;
        self.b = value + self.b;
        Some(value) // 무한 이터레이터: 항상 Some
    }
}

struct Batch {
    values: Vec<u32>,
}

impl IntoIterator for Batch {
    type Item = u32;
    type IntoIter = std::vec::IntoIter<u32>;

    fn into_iter(self) -> Self::IntoIter {
        self.values.into_iter()
    }
}

fn main() {
    // 1) for 루프는 IntoIterator + next 의 반복입니다.
    println!("1) Countdown:");
    for value in Countdown::new(3) {
        println!("  {value}");
    }

    // 2) 모든 어댑터와 소비자를 사용할 수 있습니다.
    let values: Vec<u32> = Countdown::new(5).collect();
    println!("2) collect = {values:?}");
    let total: u32 = Countdown::new(5).sum();
    println!("   sum = {total}");
    let doubled: Vec<u32> = Countdown::new(5).map(|value| value * 2).collect();
    println!("   map = {doubled:?}");
    println!("   size_hint = {:?}", Countdown::new(5).size_hint());

    // 3) 무한 이터레이터는 take 로 경계를 정합니다.
    let fibs: Vec<u64> = Fibonacci::new().take(10).collect();
    println!("3) Fibonacci = {fibs:?}");
    let first_even = Fibonacci::new().find(|value| value % 2 == 0 && *value > 0);
    println!("   첫 짝수 = {first_even:?}");

    // 4) IntoIterator 를 구현하면 for 에서 직접 사용합니다.
    let batch = Batch { values: vec![10, 20, 30] };
    println!("4) Batch:");
    for value in batch {
        println!("  {value}");
    }

    // 5) 이터레이터는 소비될 때까지 계산하지 않습니다.
    let calls = std::cell::Cell::new(0);
    let pipeline = Countdown::new(3).map(|value| {
        calls.set(calls.get() + 1);
        value * 10
    });
    println!("5) 소비 전 calls = {}", calls.get());
    let first: Vec<u32> = pipeline.take(1).collect();
    println!("   first = {first:?}, calls = {}", calls.get());
}
