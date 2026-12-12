// 원시 포인터와 unsafe 블록: 무엇이 허용되고, 어떤 불변식을 지켜야 하는지 확인합니다.
// 실행: rustc --edition 2024 examples/01_raw_pointers.rs && ./01_raw_pointers

use std::ptr::{self, NonNull};

fn main() {
    // 1) 참조에서 원시 포인터를 만들고, unsafe 블록 안에서 역참조합니다.
    let mut value = 41i32;
    let ptr: *mut i32 = &mut value;
    unsafe {
        // SAFETY: ptr 은 살아 있는 value 를 가리키며, 다른 참조가 동시에 쓰이지 않습니다.
        *ptr += 1;
        println!("1) raw pointer 로 수정한 값 = {}", *ptr);
    }

    // 2) 포인터 연산: 배열 안에서만 add/offset 을 사용해야 합니다.
    let numbers = [10i32, 20, 30, 40];
    let base = numbers.as_ptr();
    unsafe {
        // SAFETY: index 0..3 은 배열 범위 안입니다.
        for i in 0..numbers.len() {
            println!("2) numbers[{i}] = {}", *base.add(i));
        }
    }

    // 3) 널 포인터 확인. null 역참조는 UB 이므로 반드시 검사합니다.
    let null: *const i32 = ptr::null();
    println!("3) null 인가? {}", null.is_null());

    // 4) NonNull: null 이 아님을 타입으로 보장하는 포인터 래퍼입니다.
    let nn = NonNull::from(&mut value);
    unsafe {
        // SAFETY: nn 은 방금 만든 유효한 참조에서 왔습니다.
        println!("4) NonNull 값 = {}", *nn.as_ptr());
    }

    // 5) split_at_mut: 표준 라이브러리가 내부적으로 하는 일을 직접 구현합니다.
    let mut data = [1i32, 2, 3, 4, 5];
    let (left, right) = split_at_mut(&mut data, 2);
    left[0] = 100;
    right[0] = 300;
    println!("5) split 후 전체 = {data:?}");

    // 6) get_unchecked: 경계 검사를 생략합니다. 인덱스가 범위 안임을 증명할 수 있을 때만.
    let v = vec![7, 8, 9];
    let third = unsafe {
        // SAFETY: 2 < v.len() 이므로 유효합니다.
        *v.get_unchecked(2)
    };
    println!("6) get_unchecked(2) = {third}");

    // 7) unsafe 는 빌림 검사를 끄지 않습니다.
    //    아래 코드는 unsafe 블록 안에서도 E0502 로 거부됩니다.
    //    unsafe { let a = &mut v; let b = &v; println!("{a:?} {b:?}"); }
    println!("7) unsafe 는 빌림 규칙·타입 검사를 끄지 않습니다");
}

fn split_at_mut<T>(slice: &mut [T], mid: usize) -> (&mut [T], &mut [T]) {
    assert!(mid <= slice.len(), "mid 가 슬라이스 길이를 넘습니다");
    let len = slice.len();
    let ptr = slice.as_mut_ptr();
    unsafe {
        // SAFETY: [0, mid) 와 [mid, len) 은 겹치지 않고, 둘 다 같은 할당 안에 있습니다.
        (
            std::slice::from_raw_parts_mut(ptr, mid),
            std::slice::from_raw_parts_mut(ptr.add(mid), len - mid),
        )
    }
}
