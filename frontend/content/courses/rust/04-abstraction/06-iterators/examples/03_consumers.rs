// 소비자: fold, reduce, sum, count, find, position, any, all,
// partition, max_by_key, collect Result, from_fn, by_ref

fn main() {
    let numbers = [3, -1, 4, -1, 5, 9, 2];

    // 1) fold / reduce / sum / count
    let total = numbers.iter().fold(0, |acc, value| acc + value);
    let product = numbers.iter().take(3).product::<i32>();
    let max = numbers.iter().copied().reduce(|a, b| a.max(b));
    println!("1) fold={total}, product={product}, reduce max={max:?}");
    println!("   sum={}, count={}", numbers.iter().sum::<i32>(), numbers.iter().count());

    // 2) find / position / any / all: 조기 종료
    let first_negative = numbers.iter().find(|value| **value < 0);
    let position = numbers.iter().position(|value| *value > 4);
    let has_big = numbers.iter().any(|value| *value > 8);
    let all_positive = numbers.iter().all(|value| *value > 0);
    println!("2) first_negative={first_negative:?}, position={position:?}");
    println!("   any>8={has_big}, all>0={all_positive}");

    // 3) partition / max_by_key
    let (negatives, positives): (Vec<i32>, Vec<i32>) =
        numbers.iter().partition(|value| **value < 0);
    let longest = ["rust", "go", "typescript"]
        .iter()
        .max_by_key(|name| name.len());
    println!("3) negatives={negatives:?}, positives={positives:?}");
    println!("   longest={longest:?}");

    // 4) collect Result: 하나라도 실패하면 Err
    let rows = ["1", "2", "3"];
    let parsed: Result<Vec<u32>, _> = rows.iter().map(|row| row.parse::<u32>()).collect();
    println!("4) parsed={parsed:?}");
    let bad: Result<Vec<u32>, _> = ["1", "x", "3"].iter().map(|row| row.parse::<u32>()).collect();
    println!("   bad={bad:?}");

    // 5) 지연 평가: 소비자가 호출되어야 계산됩니다.
    let calls = std::cell::Cell::new(0);
    let pipeline = numbers.iter().map(|value| {
        calls.set(calls.get() + 1);
        value * 10
    });
    println!("5) 소비 전 calls={}", calls.get());
    let first: Vec<i32> = pipeline.take(2).collect();
    println!("   first={first:?}, calls={}", calls.get());

    // 6) from_fn 으로 무한 이터레이터 + take
    let mut value = 0u64;
    let naturals = std::iter::from_fn(move || {
        value += 1;
        Some(value)
    });
    let first_five: Vec<u64> = naturals.take(5).collect();
    println!("6) naturals = {first_five:?}");

    // 7) by_ref: 일부만 소비하고 나머지는 나중에
    let mut iter = numbers.iter();
    let head: Vec<i32> = iter.by_ref().take(3).copied().collect();
    let tail: Vec<i32> = iter.copied().collect();
    println!("7) head={head:?}, tail={tail:?}");

    // 8) for_each: 부수 효과
    print!("8) for_each:");
    numbers.iter().take(3).for_each(|value| print!(" {value}"));
    println!();
}
