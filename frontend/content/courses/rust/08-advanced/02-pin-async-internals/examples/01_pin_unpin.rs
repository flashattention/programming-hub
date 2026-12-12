// Pin 과 Unpin: 주소가 고정되어야 하는 값과 그렇지 않은 값
// !Unpin 타입은 Box::pin 이나 pin! 으로만 고정할 수 있습니다.

use std::marker::PhantomPinned;
use std::pin::{Pin, pin};

// Unpin: 자동으로 구현됩니다. 이동해도 안전한 평범한 값입니다.
struct Plain {
    value: u32,
}

// PhantomPinned 는 Unpin 구현을 막아 "이 값은 이동하면 안 된다"고 표시합니다.
// 실제 자기 참조 구조체도 이 표식을 사용합니다.
struct SelfRefLike {
    id: u32,
    buffer: Vec<u8>,
    _pin: PhantomPinned,
}

fn main() {
    // 1) Unpin 타입은 스택에서 Pin::new 로 감쌀 수 있습니다.
    let mut plain = Plain { value: 7 };
    let pinned_plain: Pin<&mut Plain> = Pin::new(&mut plain);
    println!("1) Plain 은 Unpin: value={}", pinned_plain.value);

    // 2) !Unpin 타입은 Pin::new 를 쓸 수 없습니다. 아래 줄은 컴파일 오류입니다.
    //    error[E0277]: `PhantomPinned` cannot be unpinned
    // let mut risky = SelfRefLike { id: 1, buffer: Vec::new(), _pin: PhantomPinned };
    // let _ = Pin::new(&mut risky);

    // 3) Box::pin 은 값을 힙으로 옮긴 뒤 주소를 고정합니다.
    let boxed = Box::pin(SelfRefLike {
        id: 42,
        buffer: vec![1, 2, 3],
        _pin: PhantomPinned,
    });

    let address_before = &*boxed as *const SelfRefLike as usize;
    // Pin<Box<T>> 자체를 이동해도 T 는 힙에 그대로 있습니다.
    let moved = boxed;
    let address_after = &*moved as *const SelfRefLike as usize;
    println!(
        "3) 내부 주소 유지: {} ({} == {})",
        address_before == address_after,
        address_before,
        address_after
    );

    // 4) pin! 매크로는 스택 값을 안전하게 고정합니다.
    let future = async { moved.id + 1 };
    let mut pinned_future = pin!(future);
    println!(
        "4) pin! 으로 고정한 future 의 크기: {}B",
        std::mem::size_of_val(&pinned_future)
    );

    // 5) 고정된 값은 & 로 읽을 수만 있고 &mut 로 꺼낼 수 없습니다.
    println!("5) buffer 길이: {}", moved.buffer.len());
}
