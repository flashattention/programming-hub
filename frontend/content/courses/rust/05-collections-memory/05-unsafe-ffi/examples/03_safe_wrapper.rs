// unsafe 를 안전한 API 뒤에 숨기는 방법: 고정 크기 바이트 버퍼.
// 실행: rustc --edition 2024 examples/03_safe_wrapper.rs && ./03_safe_wrapper

use std::slice;

/// 용량이 고정된 바이트 버퍼입니다.
///
/// 불변식: `len <= data.len()` 이고, `data[..len]` 은 항상 초기화되어 있습니다.
/// 바깥에서는 이 불변식을 깰 수 있는 API 가 없습니다.
struct ByteBuffer {
    data: Box<[u8]>,
    len: usize,
}

impl ByteBuffer {
    fn new(capacity: usize) -> Self {
        // u8 은 0으로 초기화해 두면 data[..len] 이 항상 유효합니다.
        ByteBuffer { data: vec![0; capacity].into_boxed_slice(), len: 0 }
    }

    fn push(&mut self, byte: u8) -> bool {
        if self.len == self.data.len() {
            return false;
        }
        // SAFETY: len < data.len() 이므로 한 바이트를 쓸 자리가 있습니다.
        unsafe {
            self.data.as_mut_ptr().add(self.len).write(byte);
        }
        self.len += 1;
        true
    }

    fn as_slice(&self) -> &[u8] {
        // SAFETY: data[..len] 은 초기화되어 있고, len <= data.len() 입니다.
        unsafe { slice::from_raw_parts(self.data.as_ptr(), self.len) }
    }

    fn len(&self) -> usize {
        self.len
    }

    fn is_full(&self) -> bool {
        self.len == self.data.len()
    }
}

fn main() {
    let mut buffer = ByteBuffer::new(4);
    for byte in [b'a', b'b', b'c', b'd'] {
        assert!(buffer.push(byte));
    }
    println!("1) 가득 참={}, len={}, 내용={:?}", buffer.is_full(), buffer.len(), buffer.as_slice());

    // 2) 용량이 차면 false 를 돌려주고, 메모리를 덮어쓰지 않습니다.
    println!("2) 다섯 번째 push = {}", buffer.push(b'e'));
    println!("   여전히 {:?}", buffer.as_slice());

    // 3) 안전한 API 만으로는 불변식을 깰 수 없습니다.
    //    buffer.data 에 직접 접근할 수 없고, as_slice 는 len 까지만 보여 줍니다.
    println!("3) 안전한 API: push/as_slice/len/is_full 뿐");

    // 4) 빈 버퍼도 안전합니다.
    let empty = ByteBuffer::new(0);
    println!("4) 빈 버퍼: len={}, slice={:?}", empty.len(), empty.as_slice());
}
