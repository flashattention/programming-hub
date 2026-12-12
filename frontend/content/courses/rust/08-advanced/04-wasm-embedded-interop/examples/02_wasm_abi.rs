// WASM/FFI 경계의 모양: 숫자와 포인터+길이, repr(C), 명시적 엔디언
// 브라우저의 WebAssembly 는 선형 메모리를 공유하며, Rust 의 String/Vec 을
// 그대로 넘길 수 없습니다. 바이트 배열과 길이를 넘기는 계약을 씁니다.

use std::mem::size_of;

#[repr(C)]
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct Header {
    version: u16,
    kind: u16,
    len: u32,
}

impl Header {
    fn encode_le(self) -> [u8; 8] {
        let mut out = [0u8; 8];
        out[0..2].copy_from_slice(&self.version.to_le_bytes());
        out[2..4].copy_from_slice(&self.kind.to_le_bytes());
        out[4..8].copy_from_slice(&self.len.to_le_bytes());
        out
    }

    fn decode_le(bytes: &[u8]) -> Result<Self, &'static str> {
        if bytes.len() < 8 {
            return Err("헤더는 8바이트 이상이어야 합니다");
        }
        Ok(Self {
            version: u16::from_le_bytes([bytes[0], bytes[1]]),
            kind: u16::from_le_bytes([bytes[2], bytes[3]]),
            len: u32::from_le_bytes([bytes[4], bytes[5], bytes[6], bytes[7]]),
        })
    }
}

// extern "C" 는 C ABI 로 내보냅니다. wasm 에서는 선형 메모리 주소가 됩니다.
#[unsafe(no_mangle)]
pub extern "C" fn add(a: i32, b: i32) -> i32 {
    a.wrapping_add(b)
}

// 호출자가 준 버퍼에 UTF-8 바이트를 쓰고 길이를 돌려줍니다.
// 반환값 0 은 실패(버퍼 부족)를 뜻하는 계약입니다.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn write_message(ptr: *mut u8, capacity: usize) -> usize {
    let message = "order-ok";
    if ptr.is_null() || capacity < message.len() {
        return 0;
    }
    unsafe {
        std::ptr::copy_nonoverlapping(message.as_ptr(), ptr, message.len());
    }
    message.len()
}

fn main() {
    println!("1) add(2, 3) = {}", add(2, 3));

    // 2) C 호환 구조체는 필드 순서와 크기가 예측 가능합니다.
    let header = Header {
        version: 1,
        kind: 7,
        len: 128,
    };
    let bytes = header.encode_le();
    assert_eq!(size_of::<Header>(), 8, "repr(C) 헤더는 8바이트");
    assert_eq!(Header::decode_le(&bytes), Ok(header));
    println!("2) 헤더 인코딩: {bytes:?}");

    // 3) 포인터 + 용량 계약으로 문자열을 받습니다.
    let mut buffer = [0u8; 16];
    let written = unsafe { write_message(buffer.as_mut_ptr(), buffer.len()) };
    let text = std::str::from_utf8(&buffer[..written]).expect("유효한 UTF-8");
    println!("3) 경계를 넘은 문자열: {text:?} ({written}B)");

    // 4) 용량이 부족하면 0 을 돌려주고 아무것도 쓰지 않습니다.
    let mut small = [0u8; 4];
    let failed = unsafe { write_message(small.as_mut_ptr(), small.len()) };
    println!("4) 작은 버퍼 결과: {failed}");

    // 5) 엔디언을 명시하지 않으면 호스트/게스트 아키텍처에 따라 해석이 달라집니다.
    let native = 0x0102_0304u32.to_ne_bytes();
    let little = 0x0102_0304u32.to_le_bytes();
    println!("5) native={native:?}, little={little:?}");
}
