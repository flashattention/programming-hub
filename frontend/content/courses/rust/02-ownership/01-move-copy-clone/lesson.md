---
title: "Move·Copy·Clone"
summary: "소유권 첫 만남에서 맛본 이동(move)을 구조체·Vec·for 루프·인덱스·함수 반환까지 넓혀, 이동이 정확히 무엇을 복사하고 어디서 숨어 일어나는지 확인합니다. Copy 가 될 수 있는 타입의 조건과 clone 의 실제 비용을 힙 할당 횟수로 측정하고, E0382·E0507·E0204 를 읽고 대가를 따져 고치는 법을 익힙니다."
duration: 55
level: 초급
tags: [rust, ownership, move, copy, clone, E0382, E0507, E0204]
requiresKey: false
objectives:
  - 이동이 스택의 몇 바이트만 복사하고 힙은 건드리지 않는다는 것을 힙 주소로 확인하고 설명할 수 있다
  - for 루프, 인덱스, 필드 접근, 루프 반복에서 숨은 이동을 찾아 E0382·E0507 을 고칠 수 있다
  - 어떤 타입이 Copy 가 될 수 있고 되어야 하는지 판단하고, E0204 의 원인을 설명할 수 있다
  - clone 의 비용을 할당 횟수로 추정하고, clone 이 정당한 경우와 땜질인 경우를 구분할 수 있다
  - 소유권을 받아 가는 함수와 돌려주는 함수를 설계해 clone 없이 데이터를 흘려보낼 수 있다
---

## 왜 필요한가요?

[소유권 첫 만남](/courses/rust/01-getting-started/04-ownership-first-look)에서 `String` 하나를 대입하거나 함수에 넘기면 이동이 일어나고, 이동한 값을 다시 쓰면 E0382 가 난다는 것을 배웠습니다. 소유권 규칙 세 가지와 스택·힙 그림도 거기서 다뤘으니 여기서는 반복하지 않습니다.

실무 코드에서 소유권 오류는 그렇게 단순한 모양으로 오지 않습니다. 하루치 주문 1만 건을 `Vec<Order>` 로 읽어 결제 여부로 나누고, 고객 이메일만 뽑아 알림 모듈에 넘기고, 같은 고객의 주문을 합치는 배치 작업을 떠올려 보세요. 처음 Rust 를 쓰는 사람의 코드는 대개 이렇게 흘러갑니다. 컴파일 오류가 나고, help 에 `.clone()` 이 보이고, 붙이니 컴파일이 됩니다. 몇 번 반복하면 오류는 모두 사라집니다. 그런데 그 배치는 주문 한 건마다 문자열과 벡터를 서너 번씩 새로 할당하고 있습니다. 1만 건이면 4만 번입니다. 결과 값은 맞으니 테스트도 통과합니다.

이번 강의의 목표는 이 상황을 피하는 것입니다. 이동이 **정확히 무엇을 복사하는지**, 이동이 **코드 어디에 숨어 있는지**, `Copy` 와 `clone` 이 **각각 얼마의 비용**인지 알면, 컴파일러의 help 를 무작정 따르지 않고 설계를 고를 수 있습니다.

## 핵심 개념 1: 이동은 무엇을 복사하나

이동(move)은 마법이 아니라 **스택 부분의 비트 복사 + 원래 변수의 무효화**입니다. `Vec<String>` 을 이동하면 `(포인터, 길이, 용량)` 24바이트가 복사되고, 원소 3개든 300만 개든 힙 버퍼는 그 자리에 그대로 있습니다. 구조체도 마찬가지입니다.

```rust
// 구조체: 여러 값을 이름 붙은 필드로 묶는 타입. 문법은 3모듈에서 자세히 배웁니다.
#[derive(Debug)]
struct Order {
    id: u32,
    customer: String,
    items: Vec<String>,
}
```

`Order` 의 크기는 `u32`(4) + `String`(24) + `Vec`(24) 에 정렬 여백을 더한 56바이트입니다. `Order` 를 함수에 넘기면 이 56바이트가 복사되고, 고객 이메일 글자나 상품 목록은 힙에서 한 글자도 움직이지 않습니다. 직접 확인하는 방법은 힙 주소를 찍어 보는 것입니다. `String` 과 `Vec` 의 `as_ptr()` 은 힙 버퍼의 시작 주소를 돌려줍니다.

```rust
let customer_ptr = order.customer.as_ptr();
let order = add_item(order, item);              // 함수로 들어갔다가 돌아옴
assert_eq!(order.customer.as_ptr(), customer_ptr); // 같은 힙 버퍼
```

이 사실에서 중요한 결론이 하나 나옵니다. **큰 값을 함수에 넘기거나 반환하는 것은 비싸지 않습니다.** 다른 언어에서 "큰 객체는 포인터로 넘겨라"라는 조언을 들었다면, Rust 에서는 소유권을 넘기는 것이 이미 그 일을 합니다. 비싼 것은 이동이 아니라 힙을 통째로 새로 만드는 `clone` 입니다.

> [!NOTE]
> 이동 뒤 원래 변수가 무효가 되는 것은 **컴파일러의 장부**에만 있는 일입니다. 실행 중에 원래 자리를 지우거나 표시하는 코드는 없습니다. 그래서 이동은 비용이 0 에 가깝고, 모든 검사는 컴파일 시간에 끝납니다.

▶ 오른쪽 IDE의 `examples/01_what_move_copies.rs` 를 실행해 보세요. Vec·구조체·함수 인자·반환에서 힙 주소가 끝까지 같은지 확인하고, 필드 하나만 꺼내 가는 부분 이동도 볼 수 있습니다.

### 부분 이동

구조체의 필드 하나만 이동시킬 수도 있습니다.

```rust
let name = order.customer;      // customer 필드만 이동
println!("{}", order.id);       // OK: 아직 이동하지 않은 필드
println!("{:?}", order);        // 오류: 구조체 전체를 쓰려 함
```

```text
error[E0382]: borrow of partially moved value: `order`
  --> main.rs:11:22
   |
 9 |     let name = order.customer;
   |                -------------- value partially moved here
10 |     println!("{name}");
11 |     println!("{:?}", order);
   |                      ^^^^^ value borrowed here after partial move
   |
   = note: partial move occurs because `order.customer` has type `String`, which does not implement the `Copy` trait
```

"partially moved" 라는 단어가 핵심입니다. 컴파일러는 필드 단위로 장부를 씁니다. 남은 필드(`id`, `items`)는 쓸 수 있지만, 구멍이 뚫린 `order` 를 통째로 출력하거나 다른 함수에 넘길 수는 없습니다. 부분 이동은 "주문들에서 고객 이메일만 뽑아내고 나머지는 버린다" 같은 작업을 clone 없이 하는 정석적인 방법이기도 합니다. 이번 과제에서 직접 씁니다.

## 핵심 개념 2: 이동이 숨어 있는 곳

`let b = a;` 나 `f(a)` 는 눈에 보이는 이동입니다. 초보자를 괴롭히는 것은 보이지 않는 이동입니다.

### for 루프는 컬렉션을 소비합니다

```rust
let orders = vec![String::from("A-1001"), String::from("A-1002"), String::from("A-1003")];
for o in orders {
    println!("출고 처리: {o}");
}
println!("총 {}건 처리", orders.len());
```

```text
error[E0382]: borrow of moved value: `orders`
  --> 02_hidden_moves.rs:14:26
   |
10 |     let orders = vec![String::from("A-1001"), String::from("A-1002"), String::from("A-1003")];
   |         ------ move occurs because `orders` has type `Vec<String>`, which does not implement the `Copy` trait
11 |     for o in orders {
   |              ------ `orders` moved due to this implicit call to `.into_iter()`
...
14 |     println!("총 {}건 처리", orders.len());
   |                              ^^^^^^ value borrowed here after move
   |
note: the `for` loop is desugared into a call to `std::iter::IntoIterator::into_iter`, which takes ownership of the receiver `self`, which moves `orders`
  --> /rustc/20ddd01716a87c0fcf06ae4752d85a4abc15bcdf/library/core/src/iter/traits/collect.rs:312:17
help: consider iterating over a slice of the `Vec<String>`'s content to avoid moving into the `for` loop
   |
11 |     for o in &orders {
   |              +
```

한 줄씩 읽어 봅시다. 11번째 줄의 표시가 핵심입니다. **"moved due to this implicit call to `.into_iter()`"**. `for x in 컬렉션` 은 컴파일러가 `IntoIterator::into_iter(컬렉션)` 호출로 바꿔 쓰는데(desugar), 이 함수가 `self` 를 값으로 받으므로 Vec 의 소유권이 루프로 넘어갑니다. 루프는 원소를 하나씩 `o` 에게 소유권째 넘겨주고, 끝나면 Vec 은 사라집니다. note 의 `/rustc/...` 경로는 표준 라이브러리 소스 위치라 무시해도 됩니다.

고치는 방법은 "루프가 끝난 뒤에도 `orders` 가 필요한가?"에 달렸습니다.

| 상황 | 해결 | 대가 |
|---|---|---|
| 루프 안에서 읽기만 한다 | `for o in &orders` (help 의 제안) | 없음. `o` 는 `&String` 이 됨 — 다음 강의 |
| 루프 뒤에 필요한 건 개수뿐 | 루프 **전에** `let n = orders.len();` | 없음 |
| 원소를 다른 곳에 옮겨 담는다 | `for o in orders` 그대로 두고 뒤에서 `orders` 를 안 씀 | 없음. 이게 정답인 경우가 많음 |
| 정말 두 벌이 필요하다 | `for o in orders.clone()` | Vec 과 원소 전체 재할당 |

세 번째 줄이 중요합니다. 원소를 다른 Vec 으로 옮겨 담는 작업(분류, 필터)에서는 소비하는 루프가 정답입니다. `&orders` 로 돌면 원소가 `&Order` 라서 옮겨 담으려면 결국 clone 해야 합니다.

### 루프 안에서의 이동

```text
error[E0382]: use of moved value: `report`
 --> main.rs:9:14
  |
6 |     let report = String::from("일일 매출 리포트");
  |         ------ move occurs because `report` has type `String`, which does not implement the `Copy` trait
7 |     for team in ["영업", "재무", "물류"] {
  |     ------------------------------------ inside of this loop
8 |         println!("{team} 팀에 발송");
9 |         send(report);
  |              ^^^^^^ value moved here, in previous iteration of loop
```

`send(report)` 는 첫 반복에서는 문제없지만 두 번째 반복에서 이미 이동한 값을 다시 넘깁니다. **"in previous iteration of loop"** 가 이 상황을 정확히 말해 줍니다. 세 팀에 각각 독립된 사본이 필요하다면 `send(report.clone())` 이 정당한 해법이고, `send` 가 읽기만 한다면 매개변수를 빌림(`&str`)으로 바꾸는 것이 더 낫습니다. 마지막 팀에만 원본을 넘기고 나머지는 clone 하는 최적화도 가능하지만, 코드가 복잡해지는 만큼의 이득이 있는지 따져 봐야 합니다.

### 인덱스로는 꺼내 갈 수 없습니다

```text
error[E0507]: cannot move out of index of `Vec<String>`
  --> 02_hidden_moves.rs:17:15
   |
17 |     let vip = customers[0];
   |               ^^^^^^^^^^^^ move occurs because value has type `String`, which does not implement the `Copy` trait
   |
help: consider borrowing here
   |
17 |     let vip = &customers[0];
   |               +
help: consider cloning the value if the performance cost is acceptable
   |
17 |     let vip = customers[0].clone();
   |                           ++++++++
```

E0382 와 다른 오류 번호입니다. `customers[0]` 에서 `String` 을 이동시키면 Vec 의 0번 칸이 "구멍"이 됩니다. Vec 은 모든 칸이 유효하다고 믿고 나중에 각 칸을 해제하므로, 구멍이 생기면 이미 이동한 값을 다시 해제하게 됩니다. 그래서 인덱스(그리고 다음 강의의 참조) 뒤에서는 값을 꺼내 갈 수 없습니다.

| 해결 | 코드 | 대가 |
|---|---|---|
| 빌리기 | `let vip = &customers[0];` | 없음. 단 `customers` 가 살아 있는 동안만 유효 |
| 복제 | `customers[0].clone()` | 문자열 1개 재할당 |
| 칸을 아예 빼기 | `customers.remove(0)` | 뒤 원소들을 한 칸씩 당김(O(n)) |
| 마지막 원소와 바꿔 빼기 | `customers.swap_remove(0)` | O(1) 이지만 순서가 바뀜 |
| Vec 을 통째로 소비 | `customers.into_iter().next()` | 나머지 원소는 해제됨 |

어떤 것이 맞는지는 "빼낸 뒤 Vec 이 어떤 상태여야 하는가"로 결정합니다. 빈칸을 다른 값으로 채우며 꺼내는 `std::mem::take`/`replace` 는 다음 강의에서 가변 참조와 함께 봅니다.

▶ 오른쪽 IDE의 `examples/02_hidden_moves.rs` 를 실행해 위 두 오류를 직접 보고, 표에서 상황에 맞는 해결을 골라 고쳐 보세요.

## 핵심 개념 3: Copy — 이동 대신 복사되는 타입

정수처럼 `Copy` 인 타입은 대입하면 원본이 남습니다. 직접 만든 구조체도 `Copy` 로 만들 수 있습니다.

```rust
#[derive(Debug, Clone, Copy, PartialEq)]
struct Money {
    won: u64,
}

let price = Money { won: 39_000 };
let backup = price;           // 이동이 아니라 비트 복사
println!("{price:?} {backup:?}");  // 둘 다 사용 가능
```

`#[derive(...)]` 는 컴파일러에게 해당 트레이트 구현을 자동으로 만들어 달라는 표시입니다(트레이트는 4모듈). `Copy` 는 `Clone` 을 전제로 하므로 항상 둘을 함께 씁니다. 그런데 `String` 필드가 있는 `Order` 에 같은 일을 하면 이렇게 됩니다.

```text
error[E0204]: the trait `Copy` cannot be implemented for this type
 --> main.rs:2:8
  |
1 | #[derive(Clone, Copy)]
  |                 ---- in this derive macro expansion
2 | struct Order {
  |        ^^^^^
3 |     id: u32,
4 |     customer: String,
  |     ---------------- this field does not implement `Copy`
```

오류가 정확히 어느 필드 때문인지 짚어 줍니다. 규칙은 간단합니다. **모든 필드가 Copy 여야 구조체도 Copy 가 될 수 있다.** 힙을 소유하는 `String` 을 비트 복사하면 두 값이 같은 힙을 가리키게 되고, 이중 해제가 생기기 때문입니다. 같은 이유로 해제할 때 할 일이 있는 타입(`Drop` 을 구현한 타입)도 Copy 가 될 수 없습니다.

### Copy 로 만들어야 할까?

가능하다고 해서 다 Copy 로 만들지는 않습니다. 판단 기준은 세 가지입니다.

1. **작은가**: Copy 는 대입·전달마다 전체를 `memcpy` 합니다. `[u8; 4096]` 도 Copy 지만 대입할 때마다 4KB 를 복사합니다. 수십 바이트 이하가 적당합니다.
2. **값 그 자체인가**: 금액, 좌표, 색상, ID 처럼 "같은 값이면 같은 것"인 타입이 Copy 에 어울립니다. 계좌, 연결, 세션처럼 정체성이 있는 것은 복사되면 안 됩니다.
3. **앞으로도 Copy 일까**: 라이브러리의 공개 타입에 Copy 를 붙였다가 나중에 `String` 필드를 추가하면 Copy 를 떼야 하고, 사용자 코드가 대거 깨집니다. 공개 API 에서 Copy 는 되돌리기 어려운 약속입니다.

## 핵심 개념 4: Clone 의 진짜 비용

`clone` 은 **깊은 복사**입니다. 값이 소유한 힙을 재귀적으로 전부 새로 만듭니다. `Vec<Order>` 를 clone 하면 Vec 버퍼 1번, 그리고 주문마다 `customer` 1번, `items` Vec 1번, 상품 문자열 수만큼 할당합니다. 상품이 2개인 주문 1,000건이면 1 + 1,000 × 4 = **4,001번**입니다.

```mermaid
flowchart LR
    subgraph M["이동: let b = a;"]
        A1["a (무효)"] -.-> H1["힙 버퍼 그대로"]
        B1["b: 24바이트 복사"] --> H1
    end
    subgraph C["복제: let b = a.clone();"]
        A2["a"] --> H2["원래 힙"]
        B2["b"] --> H3["새 힙<br/>(원소마다 재할당)"]
    end
```

할당 횟수는 감으로 추정하지 말고 세어 볼 수 있습니다. 예제 03 은 프로그램의 모든 힙 할당을 가로채 횟수를 세는 작은 계측기를 씁니다. 실행 결과는 이렇습니다.

```text
1) Vec<Order> 1,000건 이동   → 힙 할당 0회
2) Vec<Order> 1,000건 clone  → 힙 할당 4001회
3) 읽기만 하는 루프에 clone  → 힙 할당 4001회 (상품 2000개)
   같은 루프를 &moved 로     → 힙 할당 0회 (상품 2000개)
```

3번이 가장 흔한 낭비입니다. 루프 뒤에서 Vec 을 또 써야 해서 E0382 가 났고, `for o in moved.clone()` 으로 "고친" 코드입니다. 결과는 같지만 할당 4,001번이 추가됐습니다. `&moved` 로 빌려 돌면 0번입니다.

▶ 오른쪽 IDE의 `examples/03_clone_cost.rs` 를 실행해 보세요. 이동·clone·루프 안 clone·Copy 타입의 할당 횟수를 비교할 수 있습니다.

### clone 이 정당한 경우

clone 을 무조건 나쁘게 볼 필요는 없습니다. 다음은 clone 이 올바른 설계입니다.

- **정말 독립된 사본이 필요할 때**: 설정을 복사해 요청별로 일부만 바꾸는 경우, 원본을 보존한 채 실험하는 경우.
- **값이 작고 드물게 일어날 때**: 시작할 때 한 번 하는 설정 문자열 clone 은 비용이 무시할 만합니다.
- **소유권 구조를 단순하게 유지하는 대가로**: 스레드에 데이터를 넘길 때 짧은 문자열을 clone 하는 편이 복잡한 라이프타임보다 나은 경우가 많습니다.

반대로 다음은 땜질 신호입니다. **읽기만 하는 곳의 clone**, **루프 안에서 반복되는 큰 값의 clone**, **곧바로 버려지는 원본을 clone**(원본을 그냥 이동시키면 됨). 리뷰에서 `.clone()` 을 볼 때마다 "원본은 이 뒤에 또 쓰이는가?"를 물어보세요. 아니라면 이동으로 바꿀 수 있습니다.

> [!TIP]
> 여러 곳에서 같은 큰 데이터를 **읽기 전용으로 공유**해야 하는데 clone 이 아까운 상황이라면, 데이터를 복사하지 않고 참조 횟수만 늘리는 `Rc`/`Arc` 가 답입니다. `Arc::clone` 은 힙 할당 없이 카운터만 올립니다. [스마트 포인터](/courses/rust/05-collections-memory/02-smart-pointers)에서 다룹니다.

## 핵심 개념 5: 함수 인자와 반환으로 소유권 흘려보내기

함수 시그니처는 소유권 정책입니다. 값을 받는 함수는 세 부류로 나눌 수 있습니다.

| 시그니처 모양 | 의미 | 예 |
|---|---|---|
| `fn f(x: T)` (반환 없음) | 소비: 가져가서 끝낸다 | `archive(order)`, 큐에 넣기, 파일로 쓰고 닫기 |
| `fn f(x: T) -> T` | 변환: 가져가서 고쳐 돌려준다 | `add_item(order, item) -> Order` |
| `fn f(x: T) -> U` | 분해·재조립: 가져가서 다른 모양으로 | `split_paid(orders) -> (Vec, Vec)`, `customers_of(orders) -> Vec<String>` |

변환 함수는 매개변수에 `mut` 를 붙여 받아 그대로 고치는 것이 핵심입니다.

```rust
fn add_item(mut order: Order, item: String) -> Order {
    order.items.push(item);   // item 의 소유권이 items 안으로 이동
    order                     // order 의 소유권을 돌려줌
}

let order = add_item(order, String::from("마우스"));
```

이 함수는 힙 할당을 하지 않습니다(`items` 의 용량이 모자라 늘어나는 경우만 빼고). 같은 일을 clone 으로 쓰면 `let mut updated = order.clone();` 에서 주문 전체를, `item.clone()` 에서 문자열을 한 번 더 할당합니다. 결과는 같고 비용만 다릅니다.

분해 함수는 소비하는 `for` 루프와 부분 이동을 함께 씁니다.

```rust
fn customers_of(orders: Vec<Order>) -> Vec<String> {
    let mut names = Vec::new();
    for o in orders {
        names.push(o.customer);   // customer 만 이동, 나머지 필드는 여기서 해제
    }
    names
}
```

호출하는 쪽이 원래 `orders` 가 더 필요 없다면 이것이 가장 싼 방법입니다. 만약 호출하는 쪽이 `orders` 를 계속 써야 한다면? 그때는 함수가 소유권을 가져가면 안 됩니다. "읽기만 하고 돌려준다"를 매번 `(Vec<Order>, Vec<String>)` 튜플로 표현하는 것은 번거롭고, 이것이 다음 강의의 빌림이 존재하는 이유입니다.

```mermaid
flowchart TD
    Q["함수가 이 값을 어떻게 쓰나?"] --> R{"읽기만 하나?"}
    R -- 예 --> B["빌린다: &T<br/>(다음 강의)"]
    R -- 아니오 --> K{"고쳐서 돌려주나?"}
    K -- 예 --> T["fn f(mut x: T) -> T<br/>또는 &mut T (다음 강의)"]
    K -- 아니오 --> O["소유권을 받는다: fn f(x: T)<br/>저장·소비·분해"]
```

## 실무에서는

- **"이 뒤에 원본을 또 쓰나?"가 첫 질문입니다.** E0382 를 만나면 help 의 clone 을 붙이기 전에 이 질문부터 하세요. 대부분의 경우 답은 "아니오"이고, 그러면 순서를 바꾸거나 소비하는 루프로 고치면 됩니다.
- **소유권은 데이터 흐름의 하류로 흘려보냅니다.** 파이프라인의 각 단계가 값을 받아 가공해 다음 단계로 넘기는 구조(읽기 → 분류 → 변환 → 저장)는 clone 이 전혀 없이 짤 수 있습니다. 반대로 여러 단계가 같은 데이터를 동시에 붙잡고 있는 구조는 빌림이나 `Arc` 가 필요합니다.
- **성능 리뷰는 할당 횟수로 합니다.** "clone 이 느리다"보다 "이 함수는 주문 1건당 4번 할당한다"가 훨씬 구체적인 대화입니다. 이번 강의의 계측기 같은 도구(현업에서는 `dhat`, heaptrack 등)로 숫자를 보세요. 할당 줄이기는 [메모리 레이아웃과 성능](/courses/rust/05-collections-memory/04-memory-layout-performance)에서 더 다룹니다.
- **Copy 는 작은 값 타입에만.** ID, 금액, 좌표, 상태 코드 같은 타입은 `#[derive(Clone, Copy)]` 를 붙이면 사용하기 훨씬 편합니다. 공개 API 에서는 나중에 뗄 수 없다는 점을 기억하세요.
- **clippy 가 도와줍니다.** `cargo clippy` 는 불필요한 clone(`redundant_clone` 등) 일부를 찾아 줍니다. 다만 모든 낭비를 잡지는 못하므로 습관이 우선입니다.

## 정리

- 이동은 스택 부분(`String`·`Vec` 은 24바이트, 구조체는 필드 합)만 비트 복사하고 원래 변수를 무효로 만듭니다. 힙은 움직이지 않으므로 큰 값을 넘기고 반환하는 것은 싸습니다.
- 이동은 `for x in 컬렉션`(into_iter), 루프 반복, 필드 접근(부분 이동)에도 숨어 있습니다. 인덱스 뒤에서는 이동할 수 없어 E0507 이 나고, `&`, `clone`, `remove`, `swap_remove`, 소비 루프 중에서 고릅니다.
- 모든 필드가 Copy 여야 Copy 를 derive 할 수 있습니다(E0204). 작고, 값 그 자체이며, 앞으로도 그럴 타입에만 붙입니다.
- `clone` 은 소유한 힙을 재귀적으로 전부 새로 만드는 깊은 복사입니다. 읽기만 하는 곳, 루프 안, 곧 버려질 원본의 clone 은 땜질 신호입니다.
- 함수 시그니처는 소비·변환·분해 중 무엇인지 드러냅니다. 소유권을 하류로 흘려보내면 clone 없이 파이프라인을 짤 수 있습니다.

## 다음 강의

이번 강의에서 "읽기만 하는 함수"와 "루프 뒤에도 써야 하는 컬렉션"은 계속 문제로 남았습니다. 다음 강의 [참조와 빌림](/courses/rust/02-ownership/02-references-borrowing)에서는 소유권을 넘기지 않고 값을 잠깐 빌려 쓰는 `&T` 와 `&mut T`, 그리고 이를 지키는 빌림 규칙과 E0499·E0502·E0505·E0506 을 다룹니다.

## 더 읽을거리

- [The Rust Programming Language — 4.1 What is Ownership?](https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html)
- [std::marker::Copy 문서 — "When can my type be Copy?"](https://doc.rust-lang.org/std/marker/trait.Copy.html)
- [std::clone::Clone 문서](https://doc.rust-lang.org/std/clone/trait.Clone.html)
- [rustc --explain E0507](https://doc.rust-lang.org/error_codes/E0507.html)
