---
title: "rayon"
summary: "rayon 의 par_iter 로 컬렉션을 선언적으로 병렬 처리합니다. map·filter·fold·reduce 의 조합, 워크 스틸링 스레드 풀, 결과 순서와 결합 법칙, 병렬화가 오히려 손해인 조건을 주문 분석 실습으로 익힙니다."
duration: 55
level: 중급
tags: [rust, rayon, data-parallelism, par-iter, work-stealing, fold-reduce]
requiresKey: false
objectives:
  - "par_iter/into_par_iter 로 컬렉션을 병렬 순회하고 collect 의 순서 보장을 설명할 수 있다"
  - "fold 와 reduce 로 스레드별 지역 집계 후 병합하는 패턴을 작성할 수 있다"
  - "워크 스틸링이 부하 불균형을 어떻게 완화하는지, 작업 크기가 성능에 어떤 영향을 주는지 설명할 수 있다"
  - "공유 Mutex·부작용·작은 입력·중첩 병렬이 만드는 성능 함정을 피할 수 있다"
  - "데이터 병렬성이 스레드·async 보다 적합한 상황과 그렇지 않은 상황을 근거로 판단할 수 있다"
---

## 왜 필요한가요?

지난 강의들에서 스레드를 직접 만들고, 채널로 일을 나누고, 공유 상태를 잠갔습니다. 데이터 100만 건의 합계를 구하는 정도라면 이 작업이 너무 번거롭습니다. 스레드 수를 정하고, 덩어리를 나누고, 각 스레드의 결과를 모으고, 패닉을 처리하는 코드를 매번 작성해야 합니다.

**rayon** 은 이 반복을 없앱니다. `values.iter().sum()` 을 `values.par_iter().sum()` 으로 바꾸는 것만으로 병렬 합계가 됩니다. 내부적으로는 작업을 재귀적으로 쪼개고, 논리 코어 수만큼 만든 스레드 풀에 분배하며, **워크 스틸링(work stealing)** 으로 노는 스레드가 바쁜 스레드의 작업을 가져갑니다.

rayon 의 장점은 선언성만이 아닙니다. "데이터를 어떻게 나눌까"가 아니라 "각 원소에 무엇을 할까"에 집중하게 해 줍니다. 순서 보장, 결과 수집, 스레드 풀 관리가 라이브러리 안으로 숨습니다.

하지만 `par_iter` 를 붙인다고 항상 빨라지는 것은 아닙니다. 작은 입력에서는 분할·동기화 오버헤드가 계산보다 큽니다. 매 원소마다 `Mutex` 를 잠그면 병렬성이 사라집니다. 부작용이 있는 클로저는 실행 순서가 달라 결과가 흔들립니다. 이번 강의에서는 rayon 을 **올바르게** 쓰는 법과, 병렬화의 이득을 판단하는 기준을 배웁니다.

## 핵심 개념 1: par_iter 기본

`rayon::prelude::*` 를 가져오면 `par_iter`, `into_par_iter`, `par_sort_unstable` 같은 확장 메서드를 쓸 수 있습니다.

```rust
use rayon::prelude::*;

let values: Vec<u64> = (1..=1_000_000).collect();
let sum: u64 = values.par_iter().sum();
let squares: Vec<u64> = values.par_iter().map(|v| v * v).collect();
```

`par_iter()` 는 `&T` 를 순회합니다. `into_par_iter()` 는 소유권을 이동해 `T` 를 소비합니다. `par_iter_mut()` 은 `&mut T` 를 병렬로 고칩니다(각 원소가 독립적일 때).

병렬 반복자는 크게 두 종류입니다.

- **인덱스 기반(IndexedParallelIterator)**: `Vec`, 배열, 범위처럼 위치로 나눌 수 있고, `map` 처럼 인덱스를 보존하는 변환을 거친 반복자입니다. `collect` 가 **원래 순서를 유지**합니다.
- **비인덱스(ParallelIterator)**: `filter`, `flat_map`, `par_bridge` 등. 순서가 보장되지 않으므로 수집 후 정렬하거나 순서를 가정하지 않아야 합니다.

```rust
let mut evens: Vec<u64> = values.par_iter().filter(|v| *v % 2 == 0).collect();
evens.sort_unstable(); // filter 는 비인덱스이므로 정렬로 순서를 고정
```

`par_bridge()` 는 일반 이터레이터를 병렬로 넘깁니다. 편리하지만 내부적으로 동기화가 필요하고, 순서도 보장되지 않습니다. 성능이 중요한 곳에서는 `Vec`/슬라이스처럼 인덱스 기반 소스를 쓰는 편이 좋습니다.

`par_sort_unstable` 은 슬라이스를 병렬 정렬합니다. `sort_unstable` 과 마찬가지로 안정 정렬이 아니므로, 같은 키의 상대 순서가 중요하면 `par_sort_by`/`par_sort_by_key`(안정)를 씁니다. 정렬은 비교 연산이 많아 병렬화 이득이 큰 편입니다.

`par_iter_mut` 은 각 원소를 제자리에서 고칩니다. 원소끼리 서로를 참조하지 않는 독립적인 변환에만 씁니다.

```rust
let mut prices = vec![1_000u64, 2_000, 3_000];
prices.par_iter_mut().for_each(|price| *price = *price * 9 / 10);
```

`par_chunks` 는 슬라이스를 고정 크기 덩어리로 나눠 병렬 처리합니다. 덩어리 단위로 지역 상태를 만들거나, 원소별 오버헤드가 클 때 유용합니다.

```rust
let total: u64 = values.par_chunks(1_000).map(|chunk| chunk.iter().sum::<u64>()).sum();
```

> [!NOTE]
> rayon 은 전역 스레드 풀을 사용합니다. 기본 크기는 논리 코어 수입니다. `ThreadPoolBuilder` 로 별도 풀을 만들 수 있고, `pool.install(|| ...)` 로 그 풀 안에서 작업을 실행합니다. 서버에서 다른 작업과 CPU 를 나눠야 하면 유용합니다.

▶ 오른쪽 IDE의 `examples/01_par_iter.rs` 를 실행해 보세요. 병렬 합계, 순서가 유지되는 `filter`/`map`/`collect`, `reduce`, `par_sort_unstable`, `par_bridge` 를 확인할 수 있습니다.

## 핵심 개념 2: fold와 reduce — 지역 집계 후 병합

병렬 환경에서 `HashMap` 에 직접 쓰면 안 됩니다. 여러 스레드가 동시에 수정하면 데이터 레이스이므로 컴파일러가 막고, `Mutex` 로 감싸면 경합이 생깁니다. rayon 의 정석은 **스레드별 지역 상태를 만들고, 마지막에 병합**하는 것입니다.

```rust
let totals: HashMap<&str, u64> = orders
    .par_iter()
    .fold(HashMap::new, |mut local, order| {
        *local.entry(order.category).or_insert(0) += order.amount;
        local
    })
    .reduce(HashMap::new, |mut left, right| {
        for (category, amount) in right {
            *left.entry(category).or_insert(0) += amount;
        }
        left
    });
```

- **`fold(identity, op)`**: 각 작업 단위가 `identity` 에서 시작해 `op` 로 누적합니다. 여기서는 지역 `HashMap` 을 만듭니다.
- **`reduce(identity, op)`**: fold 결과들을 `op` 로 합칩니다. 여기서는 맵을 병합합니다.

`fold` 의 `identity` 는 **여러 번 호출될 수 있습니다.** "빈 맵"처럼 값이 아니라 새 인스턴스를 반환하는 함수여야 합니다. `HashMap::new` 를 함수로 넘기는 이유입니다. `Vec::new` 도 마찬가지입니다.

`reduce` 의 연산은 **결합 법칙**이 성립해야 합니다. 덧셈·곱셈·최댓값·합집합은 결합 법칙이 성립하지만, 뺄셈·나눗셈은 그렇지 않습니다. 부동소수점 덧셈도 순서에 따라 결과가 달라질 수 있습니다. 금액을 `u64` 로 다루면 정확하지만, `f64` 합계를 비트 단위로 비교하면 병렬 순서 때문에 흔들릴 수 있습니다.

```rust
let total: u64 = orders.par_iter().map(|o| o.amount).sum();
let max = orders.par_iter().max_by_key(|o| o.amount);
let count = orders.par_iter().filter(|o| o.amount > 50_000).count();
```

`sum`, `max_by_key`, `count` 는 내부적으로 reduce 를 씁니다. 직접 reduce 를 작성하기 전에 표준 조합자가 있는지 확인하세요.

`find_any`, `any`, `all` 은 조건이 만족되는 즉시 다른 작업을 중단할 수 있습니다. "하나라도 있으면 빠르게 끝내고 싶다"는 경우에 유용합니다. 반면 `find_first` 는 인덱스 순서대로 첫 번째를 찾으므로, 병렬성은 있지만 조기 종료의 이점은 줄어듭니다. `find_any` 의 결과는 실행마다 달라질 수 있으므로, 여러 개가 조건을 만족하는 상황에서는 결과를 단정하지 않습니다.

`flat_map` 은 각 원소에서 여러 값을 만들고 평탄화합니다. `flat_map_iter` 는 내부 이터레이터를 순차로 만들되 바깥은 병렬로 처리합니다. `filter_map` 은 조건에 맞는 값만 남깁니다.

## 핵심 개념 3: 워크 스틸링과 작업 크기

rayon 의 스레드 풀은 각 스레드가 자기 작업 큐를 가지고, 일이 없으면 다른 스레드의 큐에서 작업을 **훔쳐** 옵니다. 이 방식은 작업 시간이 원소마다 다를 때 특히 유리합니다. 균등 분할(`chunks`)은 한 덩어리가 오래 걸리면 다른 스레드가 놀지만, 워크 스틸링은 남는 작업을 가져가 균형을 맞춥니다.

```mermaid
flowchart TD
    M["전체 작업"] --> A["스레드 1 큐"]
    M --> B["스레드 2 큐"]
    M --> C["스레드 3 큐"]
    A --> A1["작업 A1"]
    A --> A2["작업 A2"]
    B --> B1["작업 B1"]
    C --> C1["작업 C1"]
    C -.->|"큐가 비면 훔쳐감"| A2
    B -.->|"큐가 비면 훔쳐감"| A1
```

작업을 너무 잘게 쪼개면 큐 연산과 스케줄링 오버헤드가 커집니다. 너무 크게 쪼개면 균형이 나빠집니다. rayon 은 내부적으로 적응형 분할을 하지만, 사용자가 `with_min_len` 같은 힌트를 줄 수 있습니다.

```rust
let sum: u64 = values.par_iter().with_min_len(1_000).sum();
```

`with_min_len(n)` 은 "한 작업 단위가 최소 n 개는 되게" 하라는 힌트입니다. 원소당 작업이 아주 가벼울 때 분할 오버헤드를 줄입니다.

중첩 병렬도 가능합니다. `matrix.par_iter().map(|row| row.par_iter().sum())` 처럼 안쪽도 병렬로 돌리면, 같은 풀을 공유하며 작업이 더 잘게 나뉩니다. 다만 과도한 중첩은 오버헤드를 키우므로, 바깥만 병렬로 충분한 경우가 많습니다.

## 핵심 개념 4: 언제 빨라지고 언제 느려지나

병렬화의 이득은 **병렬화 가능한 비율**과 **작업량**에 달려 있습니다. 암달의 법칙(Amdahl's law)에 따르면 순차 구간이 10%라면 코어를 아무리 늘려도 최대 10배 수준입니다. 또한 코어 간 통신·메모리 대역폭·동기화가 병렬 이득을 갉아먹습니다.

**빨라지는 경우**

- 원소 수가 많고(수만 이상), 원소당 작업이 충분히 무거울 때
- 원소 간 의존성이 없고, 공유 상태가 없을 때
- 정렬·집계·변환처럼 CPU 를 오래 쓰는 작업
- 부하가 불균형하지만 워크 스틸링이 균형을 맞출 수 있을 때

**느려지거나 이득이 없는 경우**

- 입력이 작아 분할·동기화 오버헤드가 더 클 때
- 원소마다 `Mutex` 를 잠그거나 공유 카운터를 갱신해 경합이 클 때
- I/O 대기가 대부분일 때(스레드를 늘려도 대기만 늘어남, async 가 적합)
- 결과를 매번 정렬·복사해 병렬 이득을 상쇄할 때
- 메모리 대역폭이 병목일 때(코어를 늘려도 대역폭이 한계)

| 작업 | rayon 적합성 | 이유 |
|---|---|---|
| 100만 건 합계·변환 | 높음 | 독립 원소, CPU 중심 |
| 100건 정렬 | 낮음 | 오버헤드가 큼 |
| 파일 100개 읽기 | 낮음 | I/O 대기, async/스레드 풀 |
| 공유 카운터 증가 | 낮음 | 경합, 원자/지역 집계 필요 |
| 이미지 픽셀 처리 | 높음 | 독립 원소, 연산 많음 |
| 작은 맵 조회 | 낮음 | 메모리 지연, 분할 이득 적음 |

```mermaid
flowchart TD
    A["병렬화 검토"] --> B{"입력이 큰가?"}
    B -- 아니오 --> C["순차 유지"]
    B -- 예 --> D{"원소가 독립적인가?"}
    D -- 아니오 --> E["단계 분리·지역 집계 설계"]
    D -- 예 --> F{"원소당 작업이 무거운가?"}
    F -- 아니오 --> G["with_min_len·배치 처리 검토"]
    F -- 예 --> H{"I/O 대기인가?"}
    H -- 예 --> I["async / 스레드 풀"]
    H -- 아니오 --> J["par_iter 적용 후 측정"]
```

측정은 릴리스 빌드에서, 같은 입력으로, 여러 번 반복해 중앙값을 봅니다. 이 코스의 예제는 타이밍 단정을 하지 않습니다. 작은 입력 예제의 시간 출력은 참고용일 뿐, "병렬이 더 빠르다"는 증거가 아닙니다.

## 핵심 개념 5: 부작용과 결정성

rayon 의 클로저는 여러 스레드에서 동시에 실행됩니다. 따라서 다음을 피해야 합니다.

- **공유 가변 상태에 직접 쓰기**: `Mutex` 없이는 컴파일되지 않고, `Mutex` 를 쓰면 경합합니다.
- **실행 순서에 의존하는 부작용**: `println!` 순서, 파일 append 순서, 전역 카운터 증가 순서는 보장되지 않습니다.
- **`break`/`continue` 같은 제어 흐름**: 병렬 반복자에는 순차 `for` 의 제어 흐름이 없습니다. `find_any`, `any`, `all` 같은 조합자를 씁니다.
- **패닉**: 한 작업의 패닉은 rayon 이 수집해 호출자에게 전파합니다. 패닉이 나지 않는 순수 함수가 이상적입니다.

결과를 결정적으로 만들려면 **정렬**하거나 **인덱스 기반 수집**을 사용합니다. `HashMap` 을 그대로 출력하면 순서가 달라질 수 있으므로 `BTreeMap` 이나 정렬된 `Vec` 으로 변환합니다. 같은 입력에 같은 결과를 내는지 두 번 계산해 비교하는 테스트도 유용합니다.

```rust
let mut rows: Vec<(String, u64)> = totals.into_iter().map(|(k, v)| (k.to_string(), v)).collect();
rows.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
```

정렬 비용도 병렬화 대상입니다. 수십만 행을 정렬해야 한다면 `par_sort_by` 를 쓰고, 상위 n개만 필요하면 `select_nth_unstable` 로 전체 정렬을 피합니다. 다만 `select_nth_unstable` 는 순서를 보장하지 않으므로, 상위 n개를 다시 정렬해야 합니다.

## 실무에서는

- **먼저 순차 구현을 측정합니다.** 병렬화 전후를 같은 조건에서 비교하고, 이득이 없으면 되돌립니다. `par_iter` 는 공짜가 아닙니다.
- **입력 크기 기준을 정합니다.** 대략 원소 수 × 원소당 연산이 충분히 클 때만 병렬화합니다. 작은 요청은 순차가 빠를 수 있습니다.
- **fold/reduce 로 지역 집계를 합니다.** 공유 `Mutex`/`HashMap` 에 직접 쓰지 않습니다. 원자 카운터도 경합이 심하면 스레드별로 모아 합칩니다.
- **순서가 필요하면 인덱스 기반 소스와 정렬을 사용합니다.** `filter`/`par_bridge` 뒤의 순서를 가정하지 않습니다.
- **커스텀 풀로 자원을 격리합니다.** 서버의 요청 처리와 배치 작업이 같은 풀을 쓰면 배치가 요청 지연을 망칠 수 있습니다. `ThreadPoolBuilder` 로 분리합니다.
- **패닉과 취소를 고려합니다.** rayon 작업은 중간 취소가 어렵습니다. 긴 작업은 청크로 나눠 취소 플래그를 확인하거나, 타임아웃이 필요하면 다른 구조를 씁니다.
- **부동소수점 합계를 주의합니다.** 병렬 순서에 따라 `f64` 합계가 달라질 수 있습니다. 정확한 금액은 정수 최소 단위로, 근사치면 허용 오차로 비교합니다.
- **프로파일링으로 병목을 확인합니다.** 메모리 대역폭, 캐시 미스, 락 경합이 병목이면 코어를 늘려도 소용없습니다.

## 정리

- `par_iter`/`into_par_iter` 는 컬렉션을 선언적으로 병렬 순회합니다. 인덱스 기반 소스는 `collect` 순서를 유지하고, `filter`/`par_bridge` 는 그렇지 않을 수 있습니다.
- `fold` 는 작업 단위별 지역 상태를, `reduce` 는 그 결과의 병합을 담당합니다. 결합 법칙이 성립하는 연산이어야 합니다.
- rayon 은 워크 스틸링으로 부하 불균형을 완화합니다. 작업이 너무 작으면 오버헤드가, 너무 크면 불균형이 문제입니다.
- 병렬화는 큰 입력·무거운 원소·독립 작업에서 이득이 큽니다. 작은 입력, 공유 상태 경합, I/O 대기, 메모리 대역폭 병목에서는 이득이 없습니다.
- 부작용과 실행 순서에 의존하지 말고, 결과는 정렬하거나 인덱스 기반으로 수집해 결정적으로 만듭니다.
- 성능은 측정으로 판단합니다. 순차 구현과 비교하고, 회귀 벤치마크를 남깁니다.

## 다음 강의 예고

다음 강의 [async/await 원리](/courses/rust/06-concurrency/04-async-fundamentals)에서는 I/O 대기 중심의 동시성으로 시선을 옮깁니다. `Future` 트레이트와 `poll`, `Pending`/`Ready`, async 함수가 상태 기계로 변환되는 과정, 런타임(executor)이 왜 필요한지를 직접 미니 실행기를 만들며 배웁니다. 스레드와 async 가 각각 어떤 비용을 지불하는지 비교할 수 있게 됩니다.

## 더 읽을거리

- [rayon 공식 문서](https://docs.rs/rayon/latest/rayon/)
- [rayon — Parallel Iterators](https://docs.rs/rayon/latest/rayon/iter/index.html)
- [rayon — ThreadPoolBuilder](https://docs.rs/rayon/latest/rayon/struct.ThreadPoolBuilder.html)
- [The Rust Performance Book — Parallelism](https://nnethercote.github.io/perf-book/parallelism.html)
- [Amdahl's law (Wikipedia)](https://en.wikipedia.org/wiki/Amdahl%27s_law)
