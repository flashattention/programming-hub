---
title: "컬렉션"
summary: "Vec·VecDeque·HashMap·BTreeMap·HashSet 의 내부 구조와 비용을 비교하고, entry API 와 용량(capacity) 관리로 재할당과 중복 조회를 줄이는 법을 배웁니다. 상황에 맞는 컬렉션을 고르는 판단 기준을 주문 로그 집계 실습으로 익힙니다."
duration: 55
level: 중급
tags: [rust, collections, vec, hashmap, btreemap, vecdeque, entry-api, capacity]
requiresKey: false
objectives:
  - "Vec 의 len 과 capacity 차이를 설명하고, 크기를 아는 경우 with_capacity 로 재할당을 줄일 수 있다"
  - "앞뒤 양끝 연산이 필요한 대기열을 VecDeque 로 구현하고 Vec 의 remove(0) 과 비용을 비교할 수 있다"
  - "HashMap 의 entry API 로 키당 조회를 한 번만 하는 집계 코드를 작성할 수 있다"
  - "정렬·범위 조회가 필요할 때 BTreeMap 을, 중복 제거가 필요할 때 HashSet 을 선택할 수 있다"
  - "데이터 크기·접근 패턴·순서 요구를 기준으로 다섯 컬렉션 중 하나를 근거를 들어 고를 수 있다"
---

## 왜 필요한가요?

주문 로그를 집계하는 작업을 생각해 봅시다. 상품별 판매 수량, 상품별 매출, 날짜별 합계, 중복 이벤트 제거, 대기 중인 세션 수. 모두 "여러 값을 담고 빠르게 찾는" 일입니다. 배열 하나로 시작할 수 있지만, 상품 이름으로 찾으려면 매번 전체를 훑어야 하고, 중간에 원소를 빼면 뒤의 원소를 전부 당겨야 합니다.

Rust 의 표준 라이브러리는 이 문제를 위한 컬렉션을 제공합니다. `Vec` 은 연속된 배열, `VecDeque` 는 양끝 큐, `HashMap` 은 해시 기반 키-값, `BTreeMap` 은 정렬된 키-값, `HashSet` 은 중복 없는 집합입니다. 이름만 외우면 쉽지만, 현업에서 성능 문제와 버그를 만드는 지점은 대부분 **자료구조 선택**과 **용량 관리**입니다.

예를 들어 주문 ID 중복을 `Vec::contains` 로 확인하면 주문이 늘수록 O(n²) 이 됩니다. `HashMap` 에는 넣었는데 출력 순서가 실행마다 달라 테스트가 흔들립니다. `Vec` 앞에서 원소를 빼는 코드가 데이터가 커지자 느려집니다. 이번 강의에서는 각 컬렉션이 메모리를 어떻게 쓰고 어떤 연산이 비싼지 확인한 뒤, 실제 주문 로그를 집계하는 과제로 마무리합니다.

## 핵심 개념 1: Vec — 연속 버퍼와 len/capacity

`Vec<T>` 는 힙에 연속된 메모리를 잡고 원소를 담습니다. 세 가지 값을 기억하면 됩니다.

- **ptr**: 힙 버퍼의 시작 주소
- **len**: 실제로 초기화된 원소 수
- **capacity**: 재할당 없이 담을 수 있는 원소 수

`len` 은 "지금 몇 개인가", `capacity` 는 "몇 개까지 들어갈 수 있는가"입니다. `push` 로 `len` 이 `capacity` 에 도달하면, 벡터는 보통 **용량을 두 배로 늘린 새 버퍼**를 잡고 기존 원소를 옮긴 뒤 옛 버퍼를 해제합니다. 이 때문에 `push` 는 평균적으로 O(1)(분할 상환)이지만, 재할당이 일어나는 순간은 O(n) 입니다.

```rust
let mut v = Vec::new();
v.push(1);                  // capacity 4 (구현에 따라 다름)
let p = v.as_ptr();
for i in 2..=5 { v.push(i); } // 5번째에서 재할당 → p 는 옛 주소
println!("capacity={}", v.capacity());
```

재할당은 원소를 복사·이동하므로 큰 구조체를 담은 `Vec` 에서는 비쌉니다. 크기를 미리 알면 `Vec::with_capacity(n)` 또는 `reserve(n)` 으로 한 번에 잡습니다. 반대로 `clear()` 는 원소를 지우지만 **용량은 유지**하므로, 같은 크기의 작업을 반복할 때 버퍼를 재사용할 수 있습니다. `shrink_to_fit()` 은 남는 용량을 줄이지만, 이후 `push` 에서 다시 재할당될 수 있으니 메모리가 정말 아쉬울 때만 씁니다.

인덱스 접근 `v[i]` 는 O(1) 이고 범위를 검사합니다. 검사를 피하는 `get_unchecked` 는 unsafe 이며 다음 강의들에서 다룹니다. 중간 삽입·삭제(`insert`, `remove`)는 뒤 원소를 밀거나 당기므로 O(n) 입니다. 끝에서 넣고 빼는 `push`/`pop` 만 O(1) 입니다.

> [!TIP]
> `Vec::new()` 는 힙 할당을 하지 않습니다. 실제로 처음 `push` 할 때 할당합니다. "빈 Vec 는 공짜"라는 점은 작은 함수의 반환값으로 자주 씁니다.

▶ 오른쪽 IDE의 `examples/01_vec_capacity.rs` 를 실행해 보세요. 용량이 어떤 시점에 늘어나는지, `with_capacity` 와 `clear` 가 버퍼 주소를 어떻게 유지하는지 직접 볼 수 있습니다.

## 핵심 개념 2: VecDeque — 양끝이 O(1) 인 링 버퍼

대기열(큐)을 `Vec` 로 구현하면 `remove(0)` 이 매번 O(n) 입니다. 원소 10만 개를 앞에서 하나씩 빼면 O(n²) 이 되어 순식간에 느려집니다. `VecDeque<T>` 는 링 버퍼(ring buffer)로 앞과 뒤 양쪽에 O(1) 로 넣고 뺍니다.

```rust
use std::collections::VecDeque;

let mut q = VecDeque::new();
q.push_back("주문-1");
q.push_back("주문-2");
q.push_front("긴급-0");
assert_eq!(q.pop_front(), Some("긴급-0"));
assert_eq!(q.pop_back(), Some("주문-2"));
```

내부적으로는 시작 위치를 가리키는 헤드와 길이를 두고, 버퍼가 가득 차면 더 큰 버퍼로 옮깁니다. `Vec` 과 마찬가지로 `with_capacity` 를 쓸 수 있습니다. `make_contiguous()` 는 링을 한 줄로 재배치해 `&[T]` 슬라이스로 볼 수 있게 해 주지만, 그 시점에 O(n) 이 듭니다.

큐가 필요한 곳은 생각보다 많습니다. 작업 대기열, BFS(너비 우선 탐색), 최근 N개 유지(앞에서 빼고 뒤에 넣기), 라운드 로빈 스케줄링입니다. "넣는 쪽과 빼는 쪽이 반대"라면 `VecDeque` 를 먼저 떠올리세요.

반면 스택처럼 뒤에서만 넣고 빼면 `Vec` 이 더 단순하고 캐시 지역성도 좋습니다. `VecDeque` 는 양끝 연산을 위해 약간의 추가 메모리와 인덱스 계산을 감수합니다.

## 핵심 개념 3: HashMap 과 entry API

`HashMap<K, V>` 는 키를 해시해 버킷을 찾습니다. 평균 조회·삽입·삭제가 O(1) 이지만, 최악의 경우(해시 충돌이 몰릴 때) O(n) 입니다. Rust 의 기본 해셔는 SipHash 계열로, 해시 충돌 공격(DoS)을 막도록 설계되어 있습니다. 암호학적 보안이 필요 없는 내부 캐시에서 더 빠른 해셔를 쓰고 싶다면 외부 크레이트(`ahash`, `rustc-hash` 등)를 검토하지만, 이 코스의 샌드박스에는 포함되어 있지 않습니다.

가장 많이 쓰는 패턴은 **빈도 세기**입니다. 초보자는 보통 이렇게 씁니다.

```rust
if let Some(v) = map.get_mut(key) {
    *v += 1;
} else {
    map.insert(key, 1);
}
```

동작하지만 키를 두 번 조회합니다. `entry` API 는 한 번의 조회로 "없으면 삽입, 있으면 수정"을 처리합니다.

```rust
*counts.entry("결제 성공").or_insert(0) += 1;
totals.entry("kim").and_modify(|sum| *sum += amount).or_insert(amount);
```

`or_insert` 는 없을 때만 값을 만들고 `&mut V` 를 돌려줍니다. `or_insert_with(|| 비싼계산())` 은 정말 없을 때만 클로저를 실행하므로, 기본값 계산이 비쌀 때 씁니다. `and_modify` 는 기존 값이 있을 때만 실행됩니다. `or_default()` 는 `Default` 로 초기화합니다.

`HashMap` 의 **반복 순서는 보장되지 않습니다**. 같은 프로그램을 두 번 실행해도, 같은 실행 안에서도 삽입·삭제 이력에 따라 달라질 수 있습니다. 화면 출력, 테스트 기대값, 직렬화 결과가 순서에 의존하면 반드시 정렬하거나 `BTreeMap` 을 씁니다. "로컬에서는 통과했는데 CI 에서 실패하는" 전형적인 원인입니다.

키 타입에는 `Eq + Hash` 가 필요합니다. `String` 대신 `&str` 을 키로 쓰면 복사 없이 조회할 수 있고, `HashMap<String, V>` 에서도 `get("literal")` 이 됩니다(`Borrow` 덕분). 키를 소유해야 하는 경우(입력이 끝난 뒤에도 맵이 살아 있어야 함)에는 `String` 을 저장하고, 조회만 할 때는 `&str` 을 넘깁니다.

메모리도 함께 봅니다. `HashMap<String, u64>` 는 키마다 `String` 헤더(포인터·길이·용량)와 힙 문자열, 값 8바이트, 버킷 메타데이터를 함께 저장합니다. 키가 수백만 개라면 문자열 자체보다 헤더와 버킷 오버헤드가 더 클 수 있습니다. 이때 `Box<str>` 로 길이를 고정하거나, 키를 정수 ID 로 바꾸어 `HashMap<u32, u64>` 로 쓰는 설계가 효과적입니다. 반대로 키가 수십 개뿐이라면 이런 최적화는 가독성만 해칩니다.

## 핵심 개념 4: BTreeMap — 정렬과 범위 조회

`BTreeMap<K, V>` 는 키를 정렬된 균형 트리로 유지합니다. 조회·삽입·삭제가 O(log n) 으로 `HashMap` 보다 느리지만, 다음이 필요할 때 대체 불가입니다.

- 키 순서대로 순회(`for (k, v) in &map`)
- 범위 조회(`map.range("2026-12-02".."2026-12-05")`)
- 최소·최대 키(`first_key_value`, `last_key_value`)
- 순위 기반 작업, "앞뒤 날짜" 찾기

```rust
let mut daily: BTreeMap<&str, u32> = BTreeMap::new();
*daily.entry("2026-12-01").or_insert(0) += 90;
let total: u32 = daily.range("2026-12-01".."2026-12-03")
    .map(|(_, v)| *v)
    .sum();
```

범위는 시작은 포함, 끝은 **미포함**입니다. 날짜 문자열이 `YYYY-MM-DD` 처럼 사전순과 시간순이 일치하도록 포맷되어 있으면 문자열 범위만으로 기간 조회가 됩니다. 이 성질은 로그·청구·센서 데이터에서 자주 씁니다.

`BTreeMap` 은 `HashMap` 보다 메모리를 더 쓰고 상수가 큽니다. 원소가 수십 개 수준이고 정렬이 필요 없다면 `Vec<(K, V)>` 를 선형 탐색하는 편이 오히려 빠르고 단순할 수 있습니다. "큰 데이터에는 BTree, 작은 데이터에는 Vec" 정도의 감각이면 충분합니다.

## 핵심 개념 5: HashSet — 중복과 포함 여부

`HashSet<T>` 는 `HashMap<T, ()>` 의 얇은 래퍼입니다. 중복 제거, 포함 여부, 교집합·합집합·차집합에 씁니다.

```rust
let mut seen = HashSet::new();
let mut unique = Vec::new();
for id in ids {
    if seen.insert(id) {       // 처음 보는 값이면 true
        unique.push(id);
    }
}
```

`insert` 는 이미 있으면 `false` 를 돌려줍니다. 이 반환값을 이용하면 "중복 제거 + 첫 등장 순서 유지"를 한 번의 순회로 할 수 있습니다. `Vec::contains` 를 루프 안에서 쓰는 O(n²) 패턴을 O(n) 으로 바꾸는 가장 흔한 리팩터링입니다.

정렬된 집합이 필요하면 `BTreeSet` 을 씁니다. `HashSet` 의 반복 순서가 불안정하므로, 결과를 출력하거나 비교할 때는 정렬된 `Vec` 으로 바꾸는 습관이 좋습니다. `difference`, `intersection`, `union` 은 집합 연산을 반복자로 제공합니다.

> [!WARNING]
> `HashSet<&str>` 에 `String` 의 참조를 넣을 때는 원본 `String` 이 집합보다 오래 살아야 합니다. 빌림 검사기가 이 관계를 강제하므로, 원본이 사라진 뒤 집합을 쓰려 하면 컴파일 오류가 납니다. 소유가 필요하면 `HashSet<String>` 을 씁니다.

## 핵심 개념 6: 무엇을 고를까 — 비용과 용량

컬렉션 선택은 "키가 있는가", "순서가 중요한가", "양끝 연산인가" 세 질문으로 대부분 결정됩니다.

```mermaid
flowchart TD
    A["데이터를 어떻게 접근하나?"] --> B{"키로 찾나?"}
    B -- 아니오 --> C{"앞뒤 양끝?"}
    C -- 예 --> D["VecDeque"]
    C -- 아니오 --> E["Vec"]
    B -- 예 --> F{"정렬·범위 조회?"}
    F -- 예 --> G["BTreeMap / BTreeSet"]
    F -- 아니오 --> H{"값만 저장?"}
    H -- 예 --> I["HashSet"]
    H -- 아니오 --> J["HashMap"]
```

각 컬렉션의 대표 연산 비용을 정리하면 다음과 같습니다. 평균적인 경우이며, 해시 품질과 데이터 분포에 따라 달라집니다.

| 연산 | Vec | VecDeque | HashMap | BTreeMap | HashSet |
|---|---|---|---|---|---|
| 끝에 추가 | O(1)* | O(1)* | - | - | - |
| 앞에 추가 | O(n) | O(1)* | - | - | - |
| 인덱스 접근 | O(1) | O(1) | - | - | - |
| 키 조회 | O(n) | O(n) | O(1) | O(log n) | O(1) |
| 정렬 순회 | O(n log n) | O(n log n) | 불가 | O(n) | 불가 |
| 범위 조회 | - | - | - | O(log n + k) | - |
| 중복 확인 | O(n) | O(n) | O(1) | O(log n) | O(1) |

\* 분할 상환(amortized). 재할당·버퍼 확장이 일어나는 순간은 O(n) 입니다.

용량(capacity)은 `Vec`, `VecDeque`, `HashMap`, `HashSet` 모두 의미가 있습니다. `HashMap::with_capacity(n)` 은 버킷을 미리 잡아 재해시를 줄입니다. 다만 `capacity()` 가 돌려주는 값은 구현 세부에 따라 요청보다 클 수 있고, 로드 팩터 때문에 `n` 개를 담으려면 내부적으로 더 많은 버킷을 잡습니다. 정확한 수치를 단정하지 말고 "재할당을 줄이는 힌트"로 이해하세요.

```mermaid
flowchart LR
    A["Vec::new()"] --> B["push → len 1, capacity 4"]
    B --> C["push ×4 → len 4, capacity 4"]
    C --> D["push → 재할당: capacity 8"]
    D --> E["기존 원소 복사·이동"]
    E --> F["push 평균 O(1), 재할당 순간 O(n)"]
```

▶ 오른쪽 IDE의 `examples/02_hashmap_entry.rs` 를 실행해 보세요. `entry` 로 빈도를 세고, `BTreeMap` 으로 날짜 범위를 조회하고, `HashSet` 으로 중복을 거르는 흐름을 한 번에 볼 수 있습니다. 이어서 `examples/03_choose_collection.rs` 에서 대기열·구간 집계·중복 제거를 각각 알맞은 컬렉션으로 구현한 예를 확인하세요.

## 실무에서는

- **입력 크기를 아는 순간 용량을 잡습니다.** 파일 줄 수, API 페이지 크기, 배치 크기를 알고 있다면 `with_capacity` 한 줄로 재할당과 복사를 없앨 수 있습니다. 반대로 크기를 모르는 상태에서 거대한 용량을 잡으면 메모리만 낭비합니다.
- **반복 순서에 의존하지 않습니다.** `HashMap`/`HashSet` 을 그대로 출력하거나 테스트 기대값으로 쓰지 않습니다. 정렬된 `Vec` 이나 `BTreeMap` 으로 변환해 결정적으로 만듭니다. API 응답의 키 순서도 마찬가지입니다.
- **`entry` 를 기본으로 씁니다.** "get 후 insert" 코드는 조회가 두 번이고, 그 사이에 다른 스레드가 끼어들 수 있는 구조로 이어지기 쉽습니다. `entry` 는 한 번의 조회로 의도를 드러냅니다.
- **중복 확인은 집합으로.** `Vec::contains` 가 루프 안에 있으면 데이터가 커질수록 급격히 느려집니다. `HashSet` 의 `insert` 반환값을 활용하세요.
- **정렬된 결과가 필요하면 처음부터 BTreeMap.** 마지막에 매번 정렬하는 것보다, 삽입 시 정렬 상태를 유지하는 편이 전체 비용이 낮은 경우가 많습니다. 다만 쓰기보다 읽기가 압도적이고 정렬이 한 번만 필요하면 `Vec` 정렬이 낫습니다.
- **컬렉션을 함수 경계에서 남용하지 않습니다.** `&HashMap<String, T>` 대신 `&[T]` 나 이터레이터를 받으면 호출자가 다른 컬렉션을 쓸 수 있습니다. "조회가 필요하다"는 이유로 무조건 맵을 넘기지 말고, 함수가 실제로 하는 일에 맞는 타입을 고릅니다.
- **측정 없이 최적화하지 않습니다.** 컬렉션 교체는 코드 가독성과 메모리에 영향을 줍니다. 먼저 프로파일링하고, 병목이 확인된 곳만 바꿉니다.

## 정리

- `Vec` 은 연속 버퍼입니다. `len` 은 원소 수, `capacity` 는 재할당 없이 담을 수 있는 수이며, 가득 차면 보통 두 배로 늘어납니다. `with_capacity`/`reserve` 로 재할당을 줄이고, `clear` 는 용량을 유지합니다.
- `VecDeque` 는 양끝 연산이 O(1) 인 링 버퍼입니다. 큐·BFS·최근 N개 유지에 쓰고, `Vec::remove(0)` 반복을 피합니다.
- `HashMap` 은 평균 O(1) 키 조회를 제공하지만 순서를 보장하지 않습니다. `entry` API 로 조회를 한 번만 하고, 출력·테스트에는 정렬을 적용합니다.
- `BTreeMap` 은 정렬과 범위 조회가 필요할 때 씁니다. 범위는 시작 포함, 끝 미포함입니다.
- `HashSet` 은 중복 제거·포함 여부를 O(1) 로 처리합니다. `insert` 의 반환값으로 첫 등장 순서를 유지할 수 있습니다.
- 선택 기준은 "키 접근인가, 양끝 연산인가, 정렬·범위가 필요한가"입니다. 작은 데이터에서는 단순한 `Vec` 이 더 나을 수 있습니다.

## 다음 강의 예고

다음 강의 [스마트 포인터](/courses/rust/05-collections-memory/02-smart-pointers)에서는 값이 힙에 있고 여러 곳에서 공유되어야 하는 상황을 다룹니다. `Box` 로 재귀 자료구조를 만들고, `Rc`/`Weak` 로 부모-자식 트리를 순환 참조 없이 표현하며, `Arc` 로 스레드 사이에 데이터를 공유하는 방법을 배웁니다. 컬렉션 안에 컬렉션을 넣는 것만으로는 표현하기 어려운 소유 구조를 다루게 됩니다.

## 더 읽을거리

- [The Rust Programming Language — 8. Common Collections](https://doc.rust-lang.org/book/ch08-00-common-collections.html)
- [std::collections 문서](https://doc.rust-lang.org/std/collections/index.html)
- [HashMap::entry 문서](https://doc.rust-lang.org/std/collections/struct.HashMap.html#method.entry)
- [BTreeMap::range 문서](https://doc.rust-lang.org/std/collections/struct.BTreeMap.html#method.range)
- [Rust Performance Book — Data Layout](https://nnethercote.github.io/perf-book/type-sizes.html)
