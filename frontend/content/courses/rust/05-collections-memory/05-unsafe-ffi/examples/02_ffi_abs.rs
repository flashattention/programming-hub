// extern "C" 로 C 표준 라이브러리 함수를 호출하고, C ABI 함수를 내보냅니다.
// 실행: rustc --edition 2024 examples/02_ffi_abs.rs && ./02_ffi_abs

use std::ffi::{CStr, CString};
use std::os::raw::c_char;

// 2024 에디션에서는 extern 블록도 unsafe 로 표시해야 합니다.
unsafe extern "C" {
    fn abs(input: i32) -> i32;
    fn strlen(text: *const c_char) -> usize;
}

// C 쪽에서 호출할 수 있는 함수를 내보냅니다. 2024 에디션은 unsafe(no_mangle) 형식입니다.
#[unsafe(no_mangle)]
pub extern "C" fn order_total(qty: u32, unit_price: u32) -> u64 {
    qty as u64 * unit_price as u64
}

fn main() {
    // 1) C 함수 호출. 인자와 반환 타입이 ABI 와 맞아야 합니다.
    for value in [-7, 0, 5] {
        let result = unsafe {
            // SAFETY: abs 는 i32 를 받고 i32 를 돌려주는 순수 함수입니다.
            abs(value)
        };
        println!("1) abs({value}) = {result}");
    }

    // 2) C 문자열은 null 로 끝납니다. Rust 의 String 처럼 길이를 따로 저장하지 않습니다.
    let text = CString::new("order-service").expect("중간에 NUL 이 없어야 합니다");
    let len = unsafe {
        // SAFETY: text 는 NUL 로 끝나는 유효한 C 문자열이며 호출 동안 살아 있습니다.
        strlen(text.as_ptr())
    };
    println!("2) strlen = {len}");

    // 3) C 에서 받은 포인터를 &CStr 로 보고 Rust 문자열로 변환합니다.
    let bytes = b"payment-service\0";
    let cstr = unsafe {
        // SAFETY: bytes 는 NUL 로 끝나고, 변환 동안 메모리가 살아 있습니다.
        CStr::from_bytes_with_nul_unchecked(bytes)
    };
    println!("3) CStr → str = {:?}", cstr.to_str().unwrap());

    // 4) 내보낸 함수는 Rust 에서도 직접 호출할 수 있습니다.
    println!("4) order_total(3, 12_000) = {}", order_total(3, 12_000));

    // 5) FFI 경계를 넘는 panic 은 UB 입니다. C 를 호출하는 쪽에서 panic 이 나가지 않게
    //    catch_unwind 로 감싸거나, 외부에 노출하는 함수는 panic 하지 않도록 작성합니다.
    println!("5) FFI 경계에서는 panic 을 밖으로 내보내지 않습니다");
}
