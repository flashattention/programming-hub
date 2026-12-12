---
title: "참조와 빌림"
summary: "소유권을 넘기지 않고 값을 잠깐 빌려 쓰는 공유 참조(&T)와 가변 참조(&mut T)를 배우고, '공유 여럿 또는 가변 하나'라는 빌림 규칙이 왜 필요한지 확인합니다. E0502·E0499·E0505·E0506·E0596 을 직접 만나 세 지점을 찾아 읽는 법과, 순서 바꾸기·값 복사·인덱스·두 단계 처리·mem::take 같은 고치는 전략의 대가를 익힙니다."
duration: 60
level: 초급
tags: [rust, ownership, borrowing, references, NLL, E0502, E0499, E0505, E0506]
requiresKey: false
objectives:
  - "&T 와 &mut T 로 값을 빌려 읽고 고치는 함수를 작성하고, 시그니처만 보고 함수가 무엇을 하는지 설명할 수 있다"
  - 빌림 규칙(공유 여럿 XOR 가변 하나)이 막는 버그를 Vec 재할당 예로 설명할 수 있다
  - E0502·E0499·E0505·E0506 오류에서 '빌림 시작·충돌·이후 사용' 세 지점을 찾을 수 있다
  - NLL 에 따라 빌림이 어디서 끝나는지 판단하고, 범위 줄이기·인덱스·두 단계 처리·mem::take 중 알맞은 전략을 고를 수 있다
---

## 왜 필요한가요?

지난 강의 [Move·Copy·Clone](/courses/rust/02-ownership/01-move-copy-clone)에서 두 가지 문제가 남았습니다. 영수증 발송 함수처럼 **읽기만 하는 함수**에 값을 넘기면 소유권까지 넘어가 버리고, 루프로 컬렉션을 훑고 난 뒤에도 그 컬렉션을 **계속 써야 하는** 경우가 많다는 것이었습니다. 소유권을 넘겼다 돌려받는 튜플 반환이나 clone 은 둘 다 답이 될 수 없었습니다.

현실의 해법은 "빌려주기"입니다. 도서관 책처럼 주인은 그대로이고, 빌린 사람은 정해진 기간 동안 읽거나(공유 참조), 허락을 받아 고칩니다(가변 참조). 다른 언어에서도 포인터나 참조로 같은 일을 합니다. 문제는 그 "정해진 기간"과 "누가 동시에 빌려 갔는가"를 아무도 확인하지 않는다는 데 있습니다.

C++ 로 주문 대기열을 처리하는 코드를 생각해 봅시다. 대기열의 첫 주문을 가리키는 참조를 잡아 두고, 새 주문을 대기열에 추가한 뒤, 잡아 둔 참조로 첫 주문을 출력합니다. 대부분은 잘 동작합니다. 그런데 대기열의 용량이 꽉 찬 순간에 추가가 일어나면, 벡터는 더 큰 메모리를 새로 잡아 원소들을 옮기고 옛 메모리를 해제합니다. 잡아 둔 참조는 해제된 메모리를 가리킵니다. 이 버그는 "용량이 꽉 찼을 때만" 나타나므로 테스트에서 잘 잡히지 않습니다. Java 의 `ConcurrentModificationException` 도 같은 종류의 문제를 런타임에 잡으려는 장치입니다.

Rust 는 이 확인을 **빌림 검사기(borrow checker)**가 컴파일 시간에 합니다. 이번 강의에서는 그 규칙과, 규칙을 어겼을 때 나오는 오류를 읽고 고치는 법을 배웁니다.

## 핵심 개념 1: 공유 참조 &T

`&x` 는 `x` 를 가리키는 참조(reference)를 만듭니다. 이것을 "x 를 빌린다(borrow)"고 합니다. 참조는 소유권이 없으므로, 참조가 사라져도 값은 해제되지 않습니다.

```rust
fn total(amounts: &Vec<u32>) -> u32 {
    let mut sum = 0;
    for a in amounts {     // amounts 가 &Vec 이므로 a 는 &u32
        sum += a;
    }
    sum
}

let cart = vec![12_000, 39_000, 5_500];
println!("{}", total(&cart));   // 빌려줌
println!("{cart:?}");           // 소유권은 그대로 — 계속 사용 가능
```

몇 가지 성질을 정리합니다.

- **시그니처가 약속입니다.** `fn total(amounts: &Vec<u32>)` 은 "읽기만 하고 돌려주겠다"는 뜻입니다. 함수가 몰래 고치거나 가져갈 수 없다는 것을 컴파일러가 보장합니다.
- **`for x in &v` 는 원소의 참조를 줍니다.** 지난 강의의 소비하는 루프와 달리 `v` 는 루프 뒤에도 살아 있습니다.
- **메서드 호출과 비교·출력은 자동으로 역참조합니다.** `name.len()`, `println!("{name}")` 은 `name` 이 `&String` 이어도 그대로 동작합니다.
- **공유 참조 자체는 Copy 입니다.** `let b = a;` (a 가 `&T`)는 참조를 복사할 뿐 이동이 아닙니다.
- **빌린 것에서 값을 가져갈 수는 없습니다.** 지난 강의의 E0507 이 참조 뒤에서도 똑같이 납니다. 빌린 책을 남에게 팔 수 없는 것과 같습니다.

## 핵심 개념 2: 가변 참조 &mut T

빌려서 고치려면 `&mut` 를 씁니다. 원래 변수가 `mut` 로 선언돼 있어야 합니다.

```rust
fn apply_discount(amounts: &mut Vec<u32>, percent: u32) {
    for a in amounts.iter_mut() {          // a 는 &mut u32
        *a = *a * (100 - percent) / 100;   // *a: 가리키는 값 자체
    }
}

let mut cart = vec![12_000, 39_000];
apply_discount(&mut cart, 10);
```

`*a` 는 역참조(dereference)로, "a 가 가리키는 곳의 값"입니다. 메서드 호출은 자동으로 역참조되지만, 정수에 값을 대입하거나 연산할 때는 `*` 를 직접 씁니다. `mut` 를 빠뜨리면 다음 오류가 납니다.

```text
error[E0596]: cannot borrow `tags` as mutable, as it is not declared as mutable
 --> main.rs:7:13
  |
7 |     add_tag(&mut tags);
  |             ^^^^^^^^^ cannot borrow as mutable
  |
help: consider changing this to be mutable
  |
6 |     let mut tags = vec![String::from("new")];
  |         +++
```

이 오류는 help 를 그대로 따르면 됩니다. 다만 "이 값이 정말 바뀌어야 하나?"를 한 번 생각해 보세요. 의도하지 않은 변경이 발견되는 경우도 있습니다.

### &mut 뒤에서 값을 꺼내 오기: mem::take

가변 참조로는 값을 고칠 수 있지만, 통째로 가져갈 수는 없습니다. 주인 자리에 구멍이 생기기 때문입니다.

```text
error[E0507]: cannot move out of `*backlog` which is behind a mutable reference
 --> main.rs:2:15
  |
2 |     let all = *backlog;
  |               ^^^^^^^^ move occurs because `*backlog` has type `Vec<String>`, which does not implement the `Copy` trait
```

help 는 clone 을 제안하지만 더 좋은 방법이 있습니다. **구멍 대신 다른 값을 채워 넣으면서 꺼내면** 됩니다. `std::mem::take(backlog)` 는 그 자리에 빈 값(`Vec::new()`, `String::new()` 같은 기본값)을 넣고 원래 값을 돌려줍니다. `std::mem::replace(dest, 새값)` 은 기본값 대신 지정한 값을 넣습니다. 둘 다 할당이 없고, 원래 Vec 의 힙 버퍼를 그대로 넘겨줍니다. "대기 목록을 비우면서 처리할 목록으로 넘긴다" 같은 작업의 정석입니다.

▶ 오른쪽 IDE의 `examples/01_borrow_basics.rs` 를 실행해 보세요. 공유·가변 참조, 참조를 돌려주는 함수, NLL, `mem::take` 를 한 번에 볼 수 있습니다.

## 핵심 개념 3: 빌림 규칙 — 공유 여럿, 또는 가변 하나

빌림 검사기가 지키는 규칙은 하나입니다.

> **어떤 값에 대해, 한 시점에 공유 참조(&T)가 여러 개 있거나, 가변 참조(&mut T)가 하나만 있을 수 있다. 둘이 동시에 있을 수는 없다.**

그리고 참조는 그것이 가리키는 값보다 오래 살 수 없습니다(이것은 라이프타임 강의에서 자세히 봅니다). 앞에서 말한 C++ 버그를 Rust 로 써 보면 정확히 이 규칙에 걸립니다.

```rust
let mut queue = vec![String::from("order-1"), String::from("order-2")];
let first = &queue[0];
queue.push(String::from("order-3"));
println!("가장 오래된 주문: {first}");
```

```text
error[E0502]: cannot borrow `queue` as mutable because it is also borrowed as immutable
  --> 02_borrow_conflicts.rs:17:5
   |
16 |     let first = &queue[0];
   |                  ----- immutable borrow occurs here
17 |     queue.push(String::from("order-3"));
   |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^ mutable borrow occurs here
18 |     println!("가장 오래된 주문: {first}");
   |                                  ----- immutable borrow later used here
```

`push` 는 `&mut self` 를 받는 메서드라서 `queue.push(...)` 는 `queue` 를 가변으로 빌립니다. 이 오류는 빌림 오류의 전형적인 모양이고, **세 지점**을 찾으면 읽힙니다.

1. **16번째 줄, 빌림 시작**: 여기서 공유 참조 `first` 가 생겼다.
2. **17번째 줄, 충돌**: 공유 참조가 살아 있는 동안 가변으로 빌리려 했다. `^^^` 가 오류의 본체다.
3. **18번째 줄, 이후 사용**: 공유 참조가 여기서 아직 쓰인다. **그래서** 16~18 구간 내내 빌림이 살아 있다.

```mermaid
sequenceDiagram
    participant Q as queue (Vec)
    participant F as first (&String)
    Q->>F: 16행: &queue[0] 빌려줌
    Note over Q: 17행: push 로 용량 초과 시<br/>새 버퍼로 옮기고 옛 버퍼 해제
    F-->>Q: 18행: 옛 버퍼를 읽음 → 해제 후 사용
    Note over Q,F: Rust 는 17행을 컴파일 오류로 막는다
```

세 번째 지점이 해결의 열쇠입니다. 오류는 "빌림 중에 변경했다"가 아니라 "**빌림이 아직 쓰이는 동안** 변경했다"입니다. 따라서 18번째 줄을 17번째 줄보다 앞으로 옮기기만 해도 오류가 사라집니다.

### 같은 규칙의 다른 얼굴들

같은 규칙이 상황에 따라 다른 번호로 나타납니다. 모두 세 지점 구조는 같습니다.

**E0499 — 가변 참조 두 개.** 재고를 한 칸에서 다른 칸으로 옮기려고 두 칸을 동시에 빌린 경우입니다.

```text
error[E0499]: cannot borrow `stock` as mutable more than once at a time
  --> 02_borrow_conflicts.rs:23:19
   |
22 |     let from = &mut stock[0];
   |                     ----- first mutable borrow occurs here
23 |     let to = &mut stock[1];
   |                   ^^^^^ second mutable borrow occurs here
24 |     *from -= 3;
   |     ---------- first borrow later used here
   |
   = help: use `.split_at_mut(position)` to obtain two mutable non-overlapping sub-slices
```

사람은 0번 칸과 1번 칸이 다르다는 것을 알지만, 빌림 검사기는 `stock[i]` 를 `stock` 전체를 빌리는 것으로 봅니다. 인덱스 값은 실행해 봐야 알기 때문입니다. help 가 제안하는 `split_at_mut` 는 슬라이스를 겹치지 않는 두 조각으로 나눠 각각 가변으로 빌리는 함수입니다(다음 강의). 더 간단한 방법은 두 칸을 동시에 잡지 않고 `stock[0] -= 3; stock[1] += 3;` 처럼 한 번에 한 칸씩 고치는 것입니다. 각 문장의 빌림은 그 문장에서 끝납니다.

**E0505 — 빌려 준 값을 이동.**

```text
error[E0505]: cannot move out of `log` because it is borrowed
  --> 02_borrow_conflicts.rs:30:13
   |
28 |     let log = String::from("2026-12-01 결제 실패");
   |         --- binding `log` declared here
29 |     let preview = &log;
   |                   ---- borrow of `log` occurs here
30 |     archive(log);
   |             ^^^ move out of `log` occurs here
31 |     println!("미리보기: {preview}");
   |                          ------- borrow later used here
   |
help: consider cloning the value if the performance cost is acceptable
   |
29 |     let preview = &log.clone();
   |                       ++++++++
```

`archive` 가 `log` 를 가져가 해제하면 `preview` 는 해제된 메모리를 가리키게 됩니다. help 의 clone 제안은 "미리보기용 사본을 따로 만들라"는 뜻인데, 이 경우엔 31번째 줄을 30번째 줄 앞으로 옮기는 것이 비용 없는 해결입니다.

**E0506 — 빌려 준 변수에 새 값을 대입.**

```text
error[E0506]: cannot assign to `status` because it is borrowed
 --> main.rs:4:5
  |
3 |     let view = &status;
  |                ------- `status` is borrowed here
4 |     status = String::from("결제 완료");
  |     ^^^^^^ `status` is assigned to here but it was already borrowed
5 |     println!("{view} → {status}");
  |                ---- borrow later used here
```

새 값을 대입하면 옛 값은 해제됩니다. `view` 가 옛 값을 가리키고 있으니 막힙니다. 옛 상태를 보존하고 싶다면 빌리지 말고 소유한 사본을 만들거나(`let old = std::mem::replace(&mut status, 새값);` 이면 할당 없이 옛 값을 소유권째 받습니다), 출력을 대입 앞으로 옮깁니다.

▶ 오른쪽 IDE의 `examples/02_borrow_conflicts.rs` 를 실행해 E0502·E0499·E0505 를 한 번에 보세요. 각 오류에서 세 지점을 손가락으로 짚어 보는 연습을 하면, 다음부터는 긴 오류도 몇 초 만에 읽힙니다.

## 핵심 개념 4: NLL — 빌림은 마지막 사용에서 끝난다

초기 Rust(2018 이전)에서는 참조가 선언된 블록이 끝날 때까지 빌림이 이어진다고 봤습니다. 지금의 빌림 검사기는 NLL(Non-Lexical Lifetimes, 어휘 범위에 묶이지 않는 라이프타임)을 써서, **빌림은 그 참조가 마지막으로 쓰이는 지점에서 끝난다**고 봅니다.

```rust
let first = &cart[0];
println!("첫 상품 {first}원");   // first 의 마지막 사용
cart.push(1_000);               // OK: 이 시점엔 빌림이 없음
```

이것이 오류 메시지가 항상 "later used here" 를 표시하는 이유입니다. 컴파일러는 빌림이 "어디까지 살아 있어야 하는지"를 마지막 사용 지점으로 계산하고, 그 구간 안에서 충돌이 있을 때만 오류를 냅니다. 고칠 때도 이 구간을 줄이는 것이 첫 번째 전략입니다.

비슷한 편의로 **2단계 빌림(two-phase borrow)**이 있습니다. `ids.push(ids.len())` 는 `ids` 를 가변으로 빌리면서 인자에서 공유로 빌리는 모양이지만 허용됩니다. 컴파일러가 인자를 먼저 평가한 뒤 가변 빌림을 활성화하기 때문입니다.

> [!NOTE]
> 구조체의 **서로 다른 필드**는 동시에 빌릴 수 있습니다. `let a = &mut order.items; let b = &order.customer;` 는 문제없습니다. 컴파일러가 필드 단위로 추적하기 때문입니다. 단, `order.items_mut()` 처럼 메서드를 거치면 구조체 전체를 빌리는 것으로 보이므로 충돌할 수 있습니다.

## 핵심 개념 5: 댕글링 참조는 만들 수 없다

댕글링(dangling) 참조는 이미 해제된 값을 가리키는 참조입니다. 함수 안에서 만든 값의 참조를 돌려주려 하면 이렇게 됩니다.

```rust
fn make_label() -> &String {
    let label = String::from("배송 준비");
    &label
}   // label 은 여기서 해제됨
```

```text
error[E0106]: missing lifetime specifier
 --> main.rs:1:20
  |
1 | fn make_label() -> &String {
  |                    ^ expected named lifetime parameter
  |
  = help: this function's return type contains a borrowed value, but there is no value for it to be borrowed from
help: consider using the `'static` lifetime, but this is uncommon unless you're returning a borrowed value from a `const` or a `static`
  |
1 | fn make_label() -> &'static String {
  |                     +++++++
help: instead, you are more likely to want to return an owned value
  |
1 - fn make_label() -> &String {
1 + fn make_label() -> String {
  |
```

help 의 "borrowed value, but there is no value for it to be borrowed from" 이 핵심입니다. 반환하는 참조는 무언가를 빌린 것이어야 하는데, 매개변수가 없으니 빌려 올 곳이 없습니다. 두 번째 help 대로 **소유한 값(`String`)을 반환**하는 것이 정답입니다. 함수 안에서 새로 만든 값은 소유권째 돌려줘야 합니다. 이동은 싸다는 것을 지난 강의에서 확인했습니다.

첫 번째 help 의 `'static` 을 따르면 다른 오류(E0515)가 납니다. 라이프타임 표기와 이 오류들은 [라이프타임 기초](/courses/rust/02-ownership/04-lifetimes-basics)에서 정면으로 다룹니다.

## 핵심 개념 6: 고치는 전략과 그 대가

빌림 오류를 만나면 다음 순서로 생각합니다. 위쪽일수록 대가가 작습니다.

| 전략 | 언제 | 대가 |
|---|---|---|
| ① 순서 바꾸기 | 빌린 값을 변경 전에 다 쓸 수 있을 때 | 없음 |
| ② 범위 줄이기 | 빌림을 블록·문장 안에서 끝낼 수 있을 때 | 없음 |
| ③ 필요한 것만 복사 | 참조 대신 길이·ID·금액 같은 Copy 값이면 충분할 때 | 스냅숏이라 이후 변경이 반영 안 됨 |
| ④ 인덱스로 접근 | 같은 컬렉션의 여러 칸을 고칠 때 | 런타임 범위 검사, 잘못된 인덱스는 패닉 |
| ⑤ 두 단계로 나누기 | 순회하면서 같은 컬렉션을 바꿔야 할 때 | 임시 컬렉션 하나 |
| ⑥ `mem::take`/`replace` | `&mut` 뒤에서 값을 꺼내야 할 때 | 그 자리에 기본값이 남음 |
| ⑦ 작은 값 clone | 독립 사본이 정말 필요할 때 | 할당 |
| ⑧ 소유권 재설계 | 위가 모두 어색할 때: 누가 주인인지 다시 정함 | 설계 변경, 때로는 `Rc`/`RefCell` |

⑤번의 대표 사례는 "순회하면서 추가하기"입니다.

```text
error[E0502]: cannot borrow `orders` as mutable because it is also borrowed as immutable
 --> main.rs:5:13
  |
3 |       for amount in &orders {
  |       -             -------
  |       |             |
  |       |             immutable borrow occurs here
  |  _____|             immutable borrow later used here
  | |
4 | |         if *amount > 100 {
5 | |             orders.push(amount / 10);
  | |             ^^^^^^^^^^^^^^^^^^^^^^^^ mutable borrow occurs here
6 | |         }
7 | |     }
  | |_____- this for loop borrows `orders` immutably, preventing mutation within its body
  |
  = help: consider using an index-based loop instead, or collecting modifications into a separate collection
```

모양은 복잡하지만 세 지점은 그대로입니다. 3번째 줄 `&orders` 에서 빌림이 시작되고, 루프 전체(`for` 가 다음 원소를 꺼낼 때마다)가 그 빌림을 사용하며, 5번째 줄에서 충돌합니다. help 가 두 가지 해법을 그대로 알려 줍니다. 인덱스 루프(`for i in 0..n`, 길이를 미리 고정)와, 추가할 것을 따로 모았다가 루프 뒤에 `extend` 하는 두 단계 처리입니다. 순회 중 추가는 "새로 추가된 원소도 순회해야 하나?"라는 질문을 숨기고 있는데, 두 해법 모두 그 답(아니오)을 코드에 명시적으로 드러냅니다.

⑦번 clone 은 마지막 수단에 가깝다는 점을 기억하세요. 빌림 오류를 clone 으로 끄면 동작은 하지만, 데이터 두 벌 중 무엇이 진짜인지 모호해지고 할당 비용이 생깁니다. 이번 과제가 바로 그런 코드를 고치는 연습입니다.

▶ 오른쪽 IDE의 `examples/03_fix_strategies.rs` 를 실행해 보세요. 02 예제의 오류를 전략 ①~⑥으로 각각 고친 버전과, 전략마다 치른 대가를 주석으로 볼 수 있습니다.

## 실무에서는

- **함수는 필요한 만큼만 빌립니다.** 읽기만 하면 `&T`, 고치면 `&mut T`, 저장하거나 소비하면 `T`. 리뷰어는 시그니처만 보고 부작용을 압니다. 특히 `&mut` 는 "이 함수가 내 데이터를 바꾼다"는 강한 신호이니 꼭 필요할 때만 씁니다.
- **`&Vec<T>`, `&String` 보다 `&[T]`, `&str`.** 이번 강의에서는 익숙한 타입으로 썼지만, 현업에서는 더 일반적인 슬라이스 타입을 매개변수로 받습니다. clippy 도 `ptr_arg` 경고로 이것을 권합니다. 이유는 다음 강의에서 봅니다.
- **가변 빌림은 짧게.** `let item = &mut items[i];` 로 잡아 두고 긴 로직을 쓰면, 그 사이에 `items` 를 읽는 모든 코드가 막힙니다. 필요한 값을 먼저 읽어 두고, 고치는 것은 마지막에 짧게 합니다.
- **같은 구조와 계속 싸운다면 설계를 의심합니다.** 같은 데이터를 여러 객체가 서로 가리키며 고치는 구조(그래프, 양방향 링크)는 빌림 규칙과 정면으로 부딪힙니다. 이런 경우 ID/인덱스로 연결하고 데이터를 한곳(Vec, HashMap)에 모아 두는 설계가 Rust 에서 자연스럽고, 대부분 더 단순합니다.
- **오류가 여러 개면 위에서부터 하나씩.** 빌림 오류 하나가 연쇄적으로 다른 오류를 부르는 경우가 있습니다. 첫 오류를 고치고 다시 컴파일하세요.

## 정리

- `&T` 는 소유권 없이 읽기 위해, `&mut T` 는 소유권 없이 고치기 위해 빌립니다. 빌린 것에서 값을 가져갈 수는 없고(E0507), 꺼내야 하면 `mem::take`/`replace` 를 씁니다.
- 빌림 규칙: 한 시점에 공유 참조 여럿, 또는 가변 참조 하나. 이것이 반복자 무효화·해제 후 사용·데이터 경합을 컴파일 시간에 막습니다.
- 빌림 오류(E0502·E0499·E0505·E0506)는 항상 "빌림 시작 / 충돌 / 이후 사용" 세 지점을 보여 줍니다. 세 번째 지점이 해결의 열쇠입니다.
- NLL: 빌림은 블록 끝이 아니라 마지막 사용에서 끝납니다. 순서를 바꾸거나 범위를 줄이면 대가 없이 풀리는 경우가 많습니다.
- 함수 안에서 만든 값의 참조는 반환할 수 없습니다. 소유한 값을 반환하세요.
- 고치는 전략은 대가가 작은 순서로: 순서 바꾸기 → 범위 줄이기 → 필요한 값 복사 → 인덱스 → 두 단계 처리 → mem::take → clone → 소유권 재설계.

## 다음 강의

다음 강의 [슬라이스와 문자열](/courses/rust/02-ownership/03-slices-strings)에서는 컬렉션의 일부를 빌리는 슬라이스 `&[T]` 와 `&str` 을 배웁니다. 왜 매개변수로 `&String` 대신 `&str` 을 받는지, UTF-8 문자열을 바이트 인덱스로 자르면 무슨 일이 생기는지, 그리고 문자열 일부를 빌려 둔 채 원본을 바꾸면 어떤 오류가 나는지 봅니다.

## 더 읽을거리

- [The Rust Programming Language — 4.2 References and Borrowing](https://doc.rust-lang.org/book/ch04-02-references-and-borrowing.html)
- [rustc --explain E0502](https://doc.rust-lang.org/error_codes/E0502.html), [E0499](https://doc.rust-lang.org/error_codes/E0499.html), [E0505](https://doc.rust-lang.org/error_codes/E0505.html), [E0506](https://doc.rust-lang.org/error_codes/E0506.html)
- [std::mem::take 문서](https://doc.rust-lang.org/std/mem/fn.take.html)
- [RFC 2094: Non-lexical lifetimes](https://rust-lang.github.io/rfcs/2094-nll.html)
