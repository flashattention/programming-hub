---
title: "이터레이터"
summary: "Iterator 트레이트의 next 계약을 이해하고, map·filter·flat_map 같은 어댑터와 collect·fold·find 같은 소비자를 조합해 지연 평가 파이프라인을 만듭니다. 직접 이터레이터를 구현하고, 이터레이터가 왜 제로 코스트 추상화인지 확인합니다."
duration: 65
level: 중급
tags: [rust, iterators, iterator-trait, adapters, consumers, lazy-evaluation]
requiresKey: false
objectives:
  - "Iterator 의 next 와 Item 을 이해하고 for 루프가 어떻게 동작하는지 설명할 수 있다"
  - "iter·iter_mut·into_iter 의 소유권 차이를 구분해 상황에 맞게 고를 수 있다"
  - "map·filter·flat_map·zip·enumerate 등 어댑터를 조합해 데이터 파이프라인을 작성할 수 있다"
  - "collect·fold·find·any·partition 등 소비자로 결과를 집계하고 조기 종료를 활용할 수 있다"
  - "직접 Iterator 를 구현하고 지연 평가·size_hint·제로 코스트의 의미를 설명할 수 있다"
---

## 왜 필요한가요?

인덱스 루프는 강력하지만 실수가 숨어 있습니다.

```rust
let mut total = 0;
for i in 0..values.len() {
    if values[i] % 2 == 0 {
        total += values[i] * values[i];
    }
}
```

`i` 의 범위, 조건, 누적 순서가 한 블록에 섞여 있습니다. "짝수만 골라 제곱해 더한다"는 의도를 읽으려면 코드를 해석해야 합니다. 중간에 `values` 를 바꾸면 인덱스가 어긋나고, `len()` 을 캐시했는지에 따라 동작이 달라질 수 있습니다.

이터레이터로 쓰면 의도가 순서대로 드러납니다.

```rust
let total: i32 = values
    .iter()
    .filter(|value| *value % 2 == 0)
    .map(|value| value * value)
    .sum();
```

"반복한다 → 짝수만 남긴다 → 제곱한다 → 더한다"가 그대로 읽힙니다. 인덱스는 사라지고, 각 단계는 독립적으로 테스트할 수 있습니다.

Rust 의 이터레이터는 **지연 평가(lazy evaluation)** 입니다. `map` 은 즉시 계산하지 않고, "다음 값을 요청받으면 이렇게 변환하겠다"는 어댑터를 쌓습니다. `collect`, `sum`, `for` 같은 소비자가 호출될 때 실제 순회가 시작됩니다. 그래서 중간 컬렉션을 만들지 않고도 긴 파이프라인을 구성할 수 있습니다.

그리고 이 모든 추상화는 **제로 코스트(zero-cost)** 에 가깝습니다. 컴파일러가 어댑터를 인라인하고 루프로 합쳐, 손으로 쓴 인덱스 루프와 비슷한 기계어를 만듭니다. 물론 항상 그런 것은 아니므로, 비용을 이해하려면 `next` 계약과 소비자의 동작을 알아야 합니다.

## 핵심 개념 1: Iterator 트레이트와 for 루프

`Iterator` 의 핵심은 메서드 하나입니다.

```rust
pub trait Iterator {
    type Item;
    fn next(&mut self) -> Option<Self::Item>;
    // 수많은 기본 메서드...
}
```

`next()` 는 다음 값을 `Some` 으로, 끝나면 `None` 을 돌려줍니다. 한 번 `None` 을 돌려준 이터레이터는 다시 값을 내지 않는 것이 관례입니다(필수는 아니지만 `FusedIterator` 로 표시할 수 있습니다).

`for` 루프는 이렇게 펼쳐집니다.

```rust
let mut iter = values.iter();
while let Some(value) = iter.next() {
    println!("{value}");
}
```

`for value in values.iter()` 는 `IntoIterator` 를 호출해 이터레이터를 얻고, `next()` 가 `None` 이 될 때까지 반복합니다. `for` 는 소비자입니다.

`iter` 계열 메서드의 소유권 차이는 중요합니다.

| 호출 | 원소 타입 | 소유권 | 원본 사용 |
|---|---|---|---|
| `values.iter()` | `&T` | 공유 빌림 | 가능 |
| `values.iter_mut()` | `&mut T` | 가변 빌림 | 가능(값 변경) |
| `values.into_iter()` | `T` | 소비 | 불가 |

```rust
let mut items = vec![String::from("a"), String::from("b")];
for item in &items {
    println!("{item}"); // &String
}
for item in &mut items {
    item.push('!'); // &mut String
}
for item in items {
    println!("{item}"); // String 소유
}
// items 는 여기서 사용 불가
```

`for x in &items` 와 `for x in items.iter()` 는 같습니다. `for x in items` 는 `into_iter()` 를 호출해 소유권을 가져갑니다. 컬렉션을 계속 써야 하면 `&` 를 붙이세요.

## 핵심 개념 2: 어댑터 — 값을 변환하고 거르기

어댑터는 이터레이터를 받아 새 이터레이터를 돌려줍니다. 지연 평가이므로 호출만으로는 아무 일도 일어나지 않습니다.

```rust
let numbers = [1, 2, 3, 4, 5, 6];

let result: Vec<i32> = numbers
    .iter()
    .copied()
    .filter(|value| value % 2 == 0)
    .map(|value| value * 10)
    .collect();

assert_eq!(result, vec![20, 40, 60]);
```

`copied()` 는 `Iterator<Item = &i32>` 를 `Iterator<Item = i32>` 로 바꿉니다. `&i32` 에서 바로 산술 연산을 할 수도 있지만, `copied()`/`cloned()` 를 쓰면 이후 단계가 단순해집니다.

자주 쓰는 어댑터를 정리합니다.

| 어댑터 | 하는 일 | 예 |
|---|---|---|
| `map(f)` | 각 값을 변환 | `map(|x| x * 2)` |
| `filter(p)` | 조건을 만족하는 값만 | `filter(|x| **x > 0)` |
| `filter_map(f)` | 변환과 필터를 동시에 | `filter_map(|x| x.parse().ok())` |
| `flat_map(f)` | 변환 결과를 평탄화 | `flat_map(|s| s.split(','))` |
| `enumerate()` | `(index, value)` | `enumerate()` |
| `zip(other)` | 두 이터레이터를 쌍으로 | `zip(names)` |
| `chain(other)` | 앞뒤로 연결 | `chain(extra)` |
| `take(n)` / `skip(n)` | 앞 n개 / 앞 n개 건너뛰기 | `take(3)` |
| `take_while(p)` / `skip_while(p)` | 조건까지 / 조건 동안 건너뛰기 | `take_while(|x| **x < 10)` |
| `peekable()` | 다음 값을 엿보기 | `peek()` |
| `rev()` | 역순(양방향 이터레이터) | `rev()` |
| `windows(n)` / `chunks(n)` | 슬라이스 창 / 덩어리 | `windows(2)` |

`flat_map` 은 `map` 과 헷갈리기 쉽습니다.

```rust
let lines = ["a,b", "c,d"];
let mapped: Vec<&str> = lines.iter().map(|line| line.split(',')).collect();
// Vec<Split<...>> — 이터레이터의 Vec
let flat: Vec<&str> = lines.iter().flat_map(|line| line.split(',')).collect();
// ["a", "b", "c", "d"]
```

`map` 은 각 결과를 그대로 원소로 두고, `flat_map` 은 결과가 이터레이터이면 펼쳐서 원소로 넣습니다. 문자열 토큰화, 옵션 평탄화, 중첩 컬렉션 펼치기에 씁니다.

`enumerate` 와 `zip` 은 인덱스와 다른 시퀀스를 다룰 때 유용합니다.

```rust
for (index, name) in names.iter().enumerate() {
    println!("{index}: {name}");
}

let scores = [90, 80, 70];
let pairs: Vec<(&str, i32)> = names.iter().copied().zip(scores).collect();
```

`zip` 은 짧은 쪽이 끝나면 멈춥니다. 길이가 다를 때 오류가 아니라 조용히 잘리므로, 길이 검증이 필요하면 먼저 확인하세요.

## 핵심 개념 3: 소비자 — 결과로 모으기

소비자는 이터레이터를 실제로 순회하며 값을 하나로 만듭니다.

| 소비자 | 결과 | 비고 |
|---|---|---|
| `collect()` | 컬렉션 | 타입 추론 필요 |
| `sum()` / `product()` | 합 / 곱 | `Sum`/`Product` 구현 타입 |
| `count()` | 개수 | |
| `fold(init, f)` | 누적 | 가장 일반적 |
| `reduce(f)` | `Option<T>` | 초깃값 없이 누적 |
| `find(p)` | `Option<T>` | 첫 일치에서 중단 |
| `position(p)` | `Option<usize>` | 첫 일치 인덱스 |
| `any(p)` / `all(p)` | `bool` | 단축 평가 |
| `max_by_key` / `min_by_key` | `Option<T>` | 키 기준 |
| `partition(p)` | `(Vec<T>, Vec<T>)` | 조건 참/거짓 분리 |
| `for_each(f)` | `()` | 부수 효과 |
| `try_fold` | `Result` | 실패 시 중단 |

`fold` 는 거의 모든 집계를 표현할 수 있습니다.

```rust
let total = values.iter().fold(0, |acc, value| acc + value);

let text = words.iter().fold(String::new(), |mut acc, word| {
    if !acc.is_empty() {
        acc.push(' ');
    }
    acc.push_str(word);
    acc
});
```

`fold` 안에서 `String` 을 계속 만들면 비효율적일 수 있습니다. 그럴 때는 `collect::<Vec<_>>().join(" ")` 이 더 명확하고 빠릅니다. "가장 단순한 소비자"를 고르세요.

`any`/`all`/`find` 는 **조기 종료**합니다. 무한 이터레이터나 큰 컬렉션에서 중요합니다.

```rust
let has_negative = values.iter().any(|value| *value < 0);
let first_big = values.iter().find(|value| **value > 100);
```

`collect` 는 `Result` 도 모읍니다.

```rust
let parsed: Result<Vec<u32>, _> = rows.iter().map(|row| row.parse::<u32>()).collect();
```

하나라도 `Err` 이면 전체가 `Err` 이고, 첫 실패에서 멈춥니다. 실패를 모아 보고하려면 `partition` 이나 직접 루프를 씁니다.

## 핵심 개념 4: 지연 평가와 무한 이터레이터

어댑터는 소비자가 호출될 때까지 실행되지 않습니다.

```rust
let mut calls = 0;
let pipeline = [1, 2, 3].iter().map(|value| {
    calls += 1;
    value * 2
});

println!("{calls}"); // 0 — 아직 아무것도 계산하지 않음
let first = pipeline.take(1).collect::<Vec<_>>();
println!("{calls}"); // 1 — 첫 값만 계산
```

이 지연성 덕분에 무한 이터레이터도 만들 수 있습니다.

```rust
let naturals = std::iter::from_fn({
    let mut value = 0u64;
    move || {
        value += 1;
        Some(value)
    }
});

let first_five: Vec<u64> = naturals.take(5).collect();
```

`from_fn` 은 클로저를 이터레이터로 바꿉니다. `take` 없이 `collect` 하면 영원히 끝나지 않으므로 주의하세요. `std::iter::repeat`, `successors`, `once` 도 유용합니다.

`peekable` 은 소비하지 않고 다음 값을 엿봅니다.

```rust
let mut chars = "a,b;c".chars().peekable();
while let Some(ch) = chars.next() {
    if ch == ';' && chars.peek() == Some(&',') {
        chars.next();
    }
}
```

`by_ref()` 는 이터레이터를 빌려 일부만 소비합니다.

```rust
let mut iter = values.iter();
let head: Vec<_> = iter.by_ref().take(2).collect();
let tail: Vec<_> = iter.collect();
```

지연 평가의 함정은 **부수 효과의 시점**입니다. `map` 안에서 로그를 남기면 소비자가 호출될 때 실행됩니다. 또한 `map` 안에서 외부 상태를 바꾸면 순회 순서와 횟수에 의존하게 되므로, 가능하면 순수한 변환만 쓰세요.

## 핵심 개념 5: 직접 Iterator 구현하기

`next` 만 구현하면 모든 어댑터와 소비자를 공짜로 얻습니다.

```rust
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
```

`size_hint` 은 `collect` 가 `Vec::with_capacity` 로 미리 할당하게 돕습니다. 정확한 값을 알면 `(n, Some(n))` 을 돌려주세요. 틀린 값을 돌려주면 성능만 나빠지고 안전성은 해치지 않지만, 계약을 지키는 것이 좋습니다.

`IntoIterator` 를 구현하면 `for` 루프에서 직접 쓸 수 있습니다.

```rust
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
```

`Iterator` 를 구현할 때 `next` 가 `None` 을 돌려준 뒤 다시 호출해도 `None` 을 유지하도록 상태를 관리하세요. `FusedIterator` 를 구현하면 그 보장을 컴파일러와 사용자에게 알릴 수 있습니다.

```mermaid
flowchart LR
    A["소스<br/>vec![1,2,3,4]"] --> B["iter()"]
    B --> C["filter(짝수)"]
    C --> D["map(제곱)"]
    D --> E["collect::<Vec<_>>()"]
    E --> F["[4, 16]"]
    G["소비자가 호출되기 전에는<br/>C, D 가 실행되지 않음"] -.-> C
```

## 핵심 개념 6: 성능과 스타일

이터레이터는 보통 손으로 쓴 루프와 비슷한 성능을 냅니다. 어댑터가 인라인되고 루프로 합쳐지기 때문입니다. 하지만 몇 가지 비용을 알아 두세요.

- **중간 `collect` 는 할당합니다.** `map(...).collect::<Vec<_>>().iter().filter(...)` 처럼 중간 컬렉션을 만들면 할당과 복사가 추가됩니다. 파이프라인을 한 번에 이어 붙이세요.
- **`cloned()`/`to_string()` 은 복사합니다.** 참조로 충분한 단계에서 소유 값을 만들지 마세요.
- **`sort_by_key` 는 키를 여러 번 계산할 수 있습니다.** 비싼 키는 `sort_by_cached_key` 를 고려합니다.
- **`fold` 안에서 컬렉션을 계속 만들면 비효율적입니다.** `collect`/`join`/`sum` 같은 전용 소비자가 더 낫습니다.
- **`Vec::with_capacity` 를 활용합니다.** `size_hint` 가 정확한 이터레이터는 `collect` 가 자동으로 처리합니다.
- **무한 이터레이터에는 반드시 경계를.** `take`, `take_while`, `find` 로 끝을 정하세요.

스타일 측면에서는 **한 번에 한 변환**을 유지하세요. 체인이 10단계를 넘으면 중간 변수로 나누거나 함수로 추출하는 편이 읽기 쉽습니다. 또한 `for` 루프가 더 자연스러운 경우(중간 `break`, 복잡한 상태, 조기 반환)에는 억지로 이터레이터로 바꾸지 마세요.

▶ 오른쪽 IDE의 `examples/01_iterator_trait.rs` 를 실행해 보세요. `Countdown` 과 `Fibonacci` 를 직접 구현하고 `for` 루프에서 사용합니다.

▶ `examples/02_adapters.rs` 에서는 map·filter·flat_map·zip·windows 를 조합합니다.

▶ `examples/03_consumers.rs` 에서는 fold·find·partition·collect Result 와 지연 평가를 확인합니다.

## 실무에서는

- **로그·CSV 파싱은 이터레이터 체인으로.** `lines().filter_map(parse).filter(...).collect()` 는 중간 파일을 만들지 않고 한 번에 처리합니다.
- **`collect::<Result<Vec<_>, _>>()` 로 일괄 검증합니다.** 첫 실패에서 멈추는지, 모두 모아야 하는지에 따라 `collect` 와 `partition` 을 고릅니다.
- **`any`/`all`/`find` 로 조기 종료합니다.** 전체를 순회할 필요가 없는 검사에 `map`+`count` 를 쓰지 마세요.
- **인덱스가 필요하면 `enumerate`.** `for i in 0..v.len()` 대신 `for (i, value) in v.iter().enumerate()` 가 안전합니다.
- **소유권이 필요하면 `into_iter`.** `Vec<T>` 를 재사용하지 않는다면 `into_iter()` 로 이동해 복사를 피합니다.
- **커스텀 이터레이터는 `next` 계약을 지킵니다.** `None` 이후 다시 `None`, `size_hint` 정확성, `FusedIterator` 표시를 확인하세요.
- **성능은 측정합니다.** 이터레이터가 항상 빠른 것은 아닙니다. 핫패스에서는 벤치마크와 어셈블리·프로파일링으로 확인하세요.

## 정리

- `Iterator` 는 `next() -> Option<Item>` 하나로 정의됩니다. `for` 루프는 `IntoIterator` 와 `next` 의 반복입니다.
- `iter` 는 `&T`, `iter_mut` 는 `&mut T`, `into_iter` 는 `T` 를 소유합니다. 원본을 계속 쓰려면 `&` 를 붙입니다.
- 어댑터(`map`, `filter`, `flat_map`, `zip`, `enumerate`)는 지연 평가로 새 이터레이터를 만들고, 소비자(`collect`, `sum`, `fold`, `find`, `any`)가 실제 순회를 시작합니다.
- `flat_map` 은 중첩 이터레이터를 펼치고, `filter_map` 은 변환과 필터를 동시에 합니다.
- `fold` 는 가장 일반적인 집계이고, `any`/`all`/`find` 는 조기 종료합니다. `collect` 는 `Result` 도 모읍니다.
- 직접 `Iterator` 를 구현하면 어댑터·소비자를 모두 얻습니다. `size_hint` 와 `None` 이후 동작을 지키세요.
- 중간 `collect` 를 피하고, 무한 이터레이터에는 경계를 두고, 핫패스는 측정합니다.

## 다음 강의 예고

다음 모듈 [컬렉션과 메모리](/courses/rust/05-collections-memory/01-collections)에서는 `Vec`, `VecDeque`, `HashMap`, `BTreeMap`, `HashSet` 을 실무 관점에서 비교합니다. `entry` API, 용량과 재할당, 해시 품질, 정렬 순회가 필요한 순간을 다루며, 이번 강의의 이터레이터가 컬렉션 API 와 어떻게 맞물리는지 확인합니다.

## 더 읽을거리

- [The Rust Programming Language — 13.2 Processing a Series of Items with Iterators](https://doc.rust-lang.org/book/ch13-02-iterators.html)
- [The Rust Programming Language — 13.3 Improving Our I/O Project with Iterators](https://doc.rust-lang.org/book/ch13-03-improving-our-io-project.html)
- [std::iter::Iterator 문서](https://doc.rust-lang.org/std/iter/trait.Iterator.html)
- [Rust Performance Book — Iterators](https://nnethercote.github.io/perf-book/iterators.html)
- [Rust by Example — Iterators](https://doc.rust-lang.org/rust-by-example/trait/iter.html)
