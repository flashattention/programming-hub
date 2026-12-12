// 실습: 힙 없는 이벤트 큐와 ABI 인코딩
//
// 임베디드와 WASM 경계를 가정합니다. Vec/String 없이 고정 배열만 사용하세요.
// 지금 코드는 컴파일은 되지만 자가 채점에서 실패합니다. TODO 를 채우세요.
// 구조체·함수 시그니처와 채점 구역은 바꾸지 마세요.
//
// 1. EventQueue::push
//    - 큐가 가득 찼으면 Err(event) 로 원소를 돌려줍니다.
//    - 아니면 (head + len) % CAPACITY 위치에 저장하고 len 을 1 늘립니다.
// 2. EventQueue::pop
//    - 비었으면 None, 아니면 가장 오래된 원소를 꺼내고 head 를 전진시킵니다.
// 3. encode(event, out)
//    - out[0] = kind, out[1..5] = value 의 little-endian u32
// 4. decode(bytes)
//    - 정확히 5바이트가 아니면 Err("5바이트가 필요합니다")
//    - kind 와 little-endian u32 를 복원합니다.

const CAPACITY: usize = 4;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
struct Event {
    kind: u8,
    value: u32,
}

struct EventQueue {
    slots: [Option<Event>; CAPACITY],
    head: usize,
    len: usize,
}

impl EventQueue {
    const fn new() -> Self {
        Self {
            slots: [None; CAPACITY],
            head: 0,
            len: 0,
        }
    }

    fn push(&mut self, event: Event) -> Result<(), Event> {
        // TODO: 가득 찼으면 Err(event), 아니면 저장
        let _ = event;
        Ok(())
    }

    fn pop(&mut self) -> Option<Event> {
        // TODO: FIFO 로 꺼내기
        None
    }

    fn len(&self) -> usize {
        self.len
    }
}

fn encode(event: Event, out: &mut [u8; 5]) {
    // TODO: kind + little-endian value
    let _ = (event, out);
}

fn decode(bytes: &[u8]) -> Result<Event, &'static str> {
    // TODO: 길이 검사 후 복원
    let _ = bytes;
    Err("아직 구현되지 않았습니다")
}

fn main() {
    // ---- 자가 채점
    let mut queue = EventQueue::new();
    assert_eq!(queue.len(), 0, "new: 빈 큐");
    assert_eq!(queue.pop(), None, "pop: 빈 큐는 None");

    let a = Event {
        kind: 1,
        value: 100,
    };
    let b = Event {
        kind: 2,
        value: 200,
    };
    let c = Event {
        kind: 3,
        value: 300,
    };

    assert_eq!(queue.push(a), Ok(()), "push: 첫 원소");
    assert_eq!(queue.push(b), Ok(()), "push: 두 번째");
    assert_eq!(queue.push(c), Ok(()), "push: 세 번째");
    assert_eq!(queue.len(), 3, "len: 세 개");
    assert_eq!(queue.pop(), Some(a), "pop: FIFO 순서 (a)");
    assert_eq!(queue.pop(), Some(b), "pop: FIFO 순서 (b)");
    assert_eq!(queue.len(), 1, "len: 하나 남음");

    // 링 버퍼가 끝을 넘어 처음으로 돌아가는지 확인합니다.
    let d = Event {
        kind: 4,
        value: 400,
    };
    let e = Event {
        kind: 5,
        value: 500,
    };
    let f = Event {
        kind: 6,
        value: 600,
    };
    assert_eq!(queue.push(d), Ok(()), "push: wrap 1");
    assert_eq!(queue.push(e), Ok(()), "push: wrap 2");
    assert_eq!(queue.push(f), Ok(()), "push: wrap 3");
    assert_eq!(queue.len(), 4, "len: 가득 참");
    assert_eq!(queue.push(a), Err(a), "push: 가득 차면 Err 로 원소 반환");
    assert_eq!(queue.len(), 4, "len: 실패해도 그대로");
    assert_eq!(queue.pop(), Some(c), "pop: wrap 후 순서 (c)");
    assert_eq!(queue.pop(), Some(d), "pop: wrap 후 순서 (d)");
    assert_eq!(queue.pop(), Some(e), "pop: wrap 후 순서 (e)");
    assert_eq!(queue.pop(), Some(f), "pop: wrap 후 순서 (f)");
    assert_eq!(queue.pop(), None, "pop: 모두 소진");

    // ABI 인코딩: 고정 5바이트, little-endian
    let event = Event {
        kind: 7,
        value: 0x0102_0304,
    };
    let mut bytes = [0u8; 5];
    encode(event, &mut bytes);
    assert_eq!(bytes, [7, 4, 3, 2, 1], "encode: kind + little-endian u32");
    assert_eq!(decode(&bytes), Ok(event), "decode: 왕복");
    assert!(
        decode(&[7, 4, 3, 2]).is_err(),
        "decode: 4바이트는 거부해야 합니다"
    );
    assert!(
        decode(&[7, 4, 3, 2, 1, 0]).is_err(),
        "decode: 6바이트는 거부해야 합니다"
    );

    // 힙 할당 없이 동작하는지 확인하는 대신, 크기가 컴파일 시점에 고정임을 확인합니다.
    assert_eq!(
        core::mem::size_of::<[Option<Event>; CAPACITY]>(),
        core::mem::size_of::<Option<Event>>() * CAPACITY,
        "고정 배열이어야 합니다"
    );

    println!("✅ 모든 테스트 통과!");
}
