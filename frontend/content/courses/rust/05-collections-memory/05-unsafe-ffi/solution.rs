// 정답: 안전한 API 뒤의 unsafe — 슬라이스 도구와 고정 버퍼
//
// unsafe 를 직접 쓰되, 바깥에는 안전한 함수만 노출하는 연습입니다.
// 모든 unsafe 블록에는 // SAFETY: 주석으로 불변식을 설명하세요.
// 지금은 빈 값이나 입력을 그대로 돌려주어 채점에서 실패합니다.
//
// 1. split_at_mut(slice, mid) -> (&mut [T], &mut [T])
//    mid 에서 가변 슬라이스를 둘로 나눕니다. mid > len 이면 패닉.
//    표준 라이브러리의 split_at_mut 과 같은 동작을 원시 포인터로 구현하세요.
//    두 조각을 동시에 &mut 로 돌려주려면 unsafe 가 필요합니다.
// 2. read_sum(values) -> i32 : 원시 포인터로 각 원소를 읽어 합산합니다.
// 3. c_abs(value) -> i32 : extern "C" 의 abs 를 호출합니다.
// 4. copy_into(dst, src) -> usize : src 를 dst 앞부분에 복사하고 복사한 개수를 돌려줍니다.
//    개수는 두 슬라이스 길이의 최솟값입니다. ptr::copy_nonoverlapping 을 사용하세요.
// 5. ByteBuffer: new(capacity) 는 제공됩니다. push/as_slice/len/is_full 을 완성하세요.
//    - push 는 가득 차면 false, 아니면 한 바이트를 쓰고 true.
//    - as_slice 는 len 까지만 보여 줍니다.
//    - 불변식: len <= data.len(), data[..len] 은 초기화됨.

use std::ptr;
use std::slice;

unsafe extern "C" {
    fn abs(input: i32) -> i32;
}

fn split_at_mut<T>(slice: &mut [T], mid: usize) -> (&mut [T], &mut [T]) {
    assert!(mid <= slice.len(), "mid 가 슬라이스 길이를 넘습니다");
    let len = slice.len();
    let ptr = slice.as_mut_ptr();
    // SAFETY: [0, mid) 와 [mid, len) 은 겹치지 않고 같은 할당 안에 있습니다.
    // 두 슬라이스의 수명은 입력 slice 의 빌림에 묶입니다.
    unsafe {
        (
            slice::from_raw_parts_mut(ptr, mid),
            slice::from_raw_parts_mut(ptr.add(mid), len - mid),
        )
    }
}

fn read_sum(values: &[i32]) -> i32 {
    let ptr = values.as_ptr();
    let mut total = 0;
    for i in 0..values.len() {
        // SAFETY: i 는 0..len 범위이므로 유효한 원소를 가리킵니다.
        total += unsafe { *ptr.add(i) };
    }
    total
}

fn c_abs(value: i32) -> i32 {
    // SAFETY: abs 는 i32 를 받는 C 표준 라이브러리 함수입니다.
    unsafe { abs(value) }
}

fn copy_into(dst: &mut [u8], src: &[u8]) -> usize {
    let count = dst.len().min(src.len());
    if count > 0 {
        // SAFETY: 두 슬라이스는 서로 다른 변수에서 왔고, count 만큼만 복사합니다.
        // dst 와 src 가 같은 메모리를 가리키지 않는다는 것은 호출자의 책임입니다.
        unsafe {
            ptr::copy_nonoverlapping(src.as_ptr(), dst.as_mut_ptr(), count);
        }
    }
    count
}

struct ByteBuffer {
    data: Box<[u8]>,
    len: usize,
}

impl ByteBuffer {
    fn new(capacity: usize) -> Self {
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
        // SAFETY: data[..len] 은 초기화되어 있고 len <= data.len() 입니다.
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
    // ---- 자가 채점
    // 1. split_at_mut
    let mut values = [1, 2, 3, 4, 5];
    {
        let (left, right) = split_at_mut(&mut values, 2);
        assert_eq!(left, &mut [1, 2], "split_at_mut: 왼쪽 조각이 틀렸습니다");
        assert_eq!(right, &mut [3, 4, 5], "split_at_mut: 오른쪽 조각이 틀렸습니다");
        left[0] = 100;
        right[0] = 300;
    }
    assert_eq!(values, [100, 2, 300, 4, 5], "split_at_mut: 원본에 변경이 반영되어야 합니다");
    let (left, right) = split_at_mut(&mut values, 0);
    assert!(left.is_empty(), "split_at_mut: mid=0 이면 왼쪽은 비어야 합니다");
    assert_eq!(right.len(), 5, "split_at_mut: mid=0 이면 전체가 오른쪽입니다");
    let (left, right) = split_at_mut(&mut values, 5);
    assert_eq!(left.len(), 5, "split_at_mut: mid=len 이면 전체가 왼쪽입니다");
    assert!(right.is_empty(), "split_at_mut: mid=len 이면 오른쪽은 비어야 합니다");

    // 2. read_sum
    assert_eq!(read_sum(&[1, 2, 3]), 6, "read_sum: 합계가 틀렸습니다");
    assert_eq!(read_sum(&[]), 0, "read_sum: 빈 슬라이스는 0");
    assert_eq!(read_sum(&[-5, 5, -2]), -2, "read_sum: 음수도 더해야 합니다");

    // 3. c_abs
    assert_eq!(c_abs(-7), 7, "c_abs: 음수의 절댓값");
    assert_eq!(c_abs(5), 5, "c_abs: 양수는 그대로");
    assert_eq!(c_abs(0), 0, "c_abs: 0");

    // 4. copy_into
    let mut dst = [0u8; 4];
    let copied = copy_into(&mut dst, b"abc");
    assert_eq!(copied, 3, "copy_into: 복사한 개수는 최솟값입니다");
    assert_eq!(&dst, b"abc\0", "copy_into: dst 앞부분이 채워져야 합니다");
    let mut dst = [1u8; 2];
    let copied = copy_into(&mut dst, b"wxyz");
    assert_eq!(copied, 2, "copy_into: dst 가 짧으면 dst 길이만큼만");
    assert_eq!(&dst, b"wx", "copy_into: dst 가 짧을 때 앞부분만 덮어씁니다");
    assert_eq!(copy_into(&mut [], b"x"), 0, "copy_into: 빈 dst");

    // 5. ByteBuffer
    let mut buffer = ByteBuffer::new(4);
    assert_eq!(buffer.len(), 0, "ByteBuffer: 새 버퍼는 비어 있어야 합니다");
    assert!(!buffer.is_full(), "ByteBuffer: 새 버퍼는 가득 차지 않았습니다");
    for (i, byte) in [b'a', b'b', b'c', b'd'].into_iter().enumerate() {
        assert!(buffer.push(byte), "ByteBuffer: {i}번째 push 는 성공해야 합니다");
    }
    assert!(buffer.is_full(), "ByteBuffer: 4개를 넣으면 가득 찹니다");
    assert_eq!(buffer.len(), 4, "ByteBuffer: len 은 4");
    assert_eq!(buffer.as_slice(), b"abcd", "ByteBuffer: 내용이 틀렸습니다");
    assert!(!buffer.push(b'e'), "ByteBuffer: 가득 차면 false 를 돌려줘야 합니다");
    assert_eq!(buffer.as_slice(), b"abcd", "ByteBuffer: 가득 찬 뒤 내용이 변하면 안 됩니다");

    let empty = ByteBuffer::new(0);
    assert!(empty.is_full(), "ByteBuffer: 용량 0 은 즉시 가득 찬 상태입니다");
    assert!(empty.as_slice().is_empty(), "ByteBuffer: 빈 버퍼의 슬라이스");

    println!("✅ 모든 테스트 통과!");
}
