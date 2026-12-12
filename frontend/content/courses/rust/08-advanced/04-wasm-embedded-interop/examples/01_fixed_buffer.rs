// no_std 환경을 흉내 낸 고정 용량 로거
// 힙 없이 배열과 core::fmt::Write 만으로 동작합니다.
// 임베디드에서는 이런 고정 버퍼가 기본입니다.

use core::fmt::{self, Write};

const CAPACITY: usize = 64;

struct FixedLog {
    buffer: [u8; CAPACITY],
    len: usize,
    dropped: usize,
}

impl FixedLog {
    const fn new() -> Self {
        Self {
            buffer: [0; CAPACITY],
            len: 0,
            dropped: 0,
        }
    }

    fn as_str(&self) -> &str {
        // ASCII 만 기록한다고 가정합니다. 실제 임베디드에서는 UTF-8 경계를 검사합니다.
        core::str::from_utf8(&self.buffer[..self.len]).unwrap_or("<invalid>")
    }
}

impl Write for FixedLog {
    fn write_str(&mut self, s: &str) -> fmt::Result {
        let bytes = s.as_bytes();
        if self.len + bytes.len() > CAPACITY {
            // 넘치는 부분은 버립니다. 잘라 쓸 때는 UTF-8 경계를 지켜야 합니다.
            self.dropped += bytes.len();
            return Err(fmt::Error);
        }
        self.buffer[self.len..self.len + bytes.len()].copy_from_slice(bytes);
        self.len += bytes.len();
        Ok(())
    }
}

fn main() {
    let mut log = FixedLog::new();

    // 1) write! 는 힙 할당 없이 고정 버퍼에 씁니다.
    let _ = write!(log, "boot ok; uptime={}ms", 1_250);
    println!("1) {:?}", log.as_str());

    // 2) 버퍼가 넘치면 Err 가 되고, 남은 바이트는 버려집니다.
    let result = write!(log, "; payload=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789");
    println!(
        "2) 결과={:?}, len={}, dropped={}",
        result.is_ok(),
        log.len,
        log.dropped
    );

    // 3) 고정 버퍼는 크기가 컴파일 시점에 정해집니다.
    println!(
        "3) FixedLog 크기={}B (버퍼 {}B + 메타데이터)",
        core::mem::size_of::<FixedLog>(),
        CAPACITY
    );

    // 4) 힙이 없으므로 Vec/String 을 쓰지 않습니다. 용량 초과는 명시적으로 처리합니다.
    let mut tiny = FixedLog::new();
    for index in 0..40 {
        if write!(tiny, "{index},").is_err() {
            println!("4) {index}번째 항목에서 용량 초과, dropped={}", tiny.dropped);
            break;
        }
    }
    println!("   기록된 내용: {:?}", tiny.as_str());
}
