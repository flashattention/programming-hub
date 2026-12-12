---
title: "다른 세계와 만나기: WASM·임베디드·바인딩"
summary: "Rust 코드가 네이티브 바이너리 밖에서 동작하는 방식을 살펴봅니다. WebAssembly의 선형 메모리와 경계 비용, no_std 임베디드의 고정 메모리 제약, PyO3·napi 바인딩의 값 변환 계층을 실습으로 익힙니다."
duration: 65
level: 고급
tags: [rust, wasm, webassembly, embedded, no-std, ffi, pyo3, napi]
requiresKey: false
objectives:
  - "WebAssembly의 선형 메모리와 호스트 경계에서 값이 복사되는 방식을 설명할 수 있다"
  - "no_std 환경에서 힙 없이 고정 버퍼와 명시적 오류로 프로그램을 작성할 수 있다"
  - "repr(C)·포인터+길이·명시적 엔디언으로 안정적인 FFI 경계를 설계할 수 있다"
  - "PyO3·napi 바인딩의 변환 계층에서 타입 검증과 소유권 이전을 구현할 수 있다"
  - "WASM·임베디드·바인딩 중 요구사항에 맞는 배포 대상을 판단할 수 있다"
---

## 왜 필요한가요?

Rust 로 만든 코드가 항상 `cargo run` 으로 끝나는 것은 아닙니다. 같은 코드를 브라우저에서 실행하고, 마이크로컨트롤러에 올리고, Python·Node 애플리케이션의 확장 모듈로 붙이고 싶을 때가 있습니다. 이 세 세계는 Rust 의 표준 가정을 공유하지 않습니다.

- **WebAssembly** 에는 운영체제가 없습니다. 파일 시스템도, 스레드도 기본으로 없고, 호스트와 선형 메모리(linear memory)라는 바이트 배열을 공유합니다. Rust 의 `String` 은 그대로 건너갈 수 없습니다.
- **임베디드** 에는 힙이 없거나 매우 작습니다. `std` 를 쓸 수 없고, 패닉 처리와 메모리 배치를 직접 정해야 합니다. 인터럽트가 언제든 실행 흐름을 가로챕니다.
- **Python·Node 바인딩** 에서는 상대 언어의 객체와 Rust 값 사이에 변환 계층이 있습니다. Python 의 GIL, JavaScript 의 단일 스레드 이벤트 루프, 서로 다른 수명 규칙을 이해해야 합니다.

이번 강의의 핵심은 **경계(boundary)** 입니다. 경계 안에서는 Rust 의 소유권과 타입을 마음껏 쓸 수 있지만, 경계를 넘을 때는 값의 표현·소유권·오류 처리·버전을 명시적으로 약속해야 합니다. 경계를 잘못 설계하면 크래시, 메모리 누수, 성능 저하가 생깁니다.

## 핵심 개념 1: WebAssembly의 실행 모델

WebAssembly(WASM)는 스택 기반 가상 머신의 바이트코드입니다. 브라우저, 서버(wasmtime·wasmer), 엣지 런타임에서 실행됩니다. Rust 는 `wasm32-unknown-unknown` 타깃으로 컴파일됩니다.

```bash
rustup target add wasm32-unknown-unknown
cargo build --release --target wasm32-unknown-unknown
```

이 명령은 `.wasm` 파일을 만듭니다. 하지만 브라우저에서 바로 `fetch` 해서 실행하려면 JavaScript 글루 코드가 필요합니다. 보통 `wasm-bindgen` 이 Rust 함수와 JS 함수를 연결하고, `wasm-pack` 이 패키징을 담당합니다.

```rust
use wasm_bindgen::prelude::*;

#[wasm_bindgen]
pub fn fib(n: u32) -> u64 {
    let (mut a, mut b) = (0u64, 1u64);
    for _ in 0..n {
        let next = a + b;
        a = b;
        b = next;
    }
    a
}
```

`#[wasm_bindgen]` 은 숫자·문자열·구조체를 JS 값으로 변환하는 코드를 생성합니다. 문자열은 UTF-8 바이트로 선형 메모리에 복사되고, JS 쪽에서 `TextDecoder` 로 읽습니다. **복사가 일어난다**는 점이 중요합니다. 큰 문자열을 자주 주고받으면 경계 비용이 지배적이 됩니다.

```mermaid
flowchart LR
    JS["JavaScript 코드"] --> G["wasm-bindgen 글루"]
    G --> W["Rust/WASM 모듈"]
    W --> M["선형 메모리<br/>(바이트 배열)"]
    G --> M
    M --> D["DOM / Canvas / 네트워크"]
    G -. "문자열은 UTF-8 로 복사" .-> W
```

WASM 모듈은 호스트의 DOM 에 직접 접근할 수 없습니다. JS 글루를 통해야 합니다. 또 기본적으로 단일 스레드이며, 스레드를 쓰려면 `SharedArrayBuffer`, COOP/COEP 헤더, 타깃 기능 활성화가 필요합니다. 브라우저 지원과 배포 환경을 확인해야 합니다.

크기를 줄이는 최적화도 중요합니다. WASM 은 다운로드되는 자산이므로 바이너리 크기가 시작 시간에 영향을 줍니다.

```toml
[profile.release]
opt-level = "s"      # 크기 우선 ("z" 는 더 공격적)
lto = true
codegen-units = 1
panic = "abort"
strip = true
```

`wasm-opt -Oz` 같은 도구로 추가 압축을 합니다. `panic = "abort"` 는 WASM 에서 unwind 지원이 제한적이라 자연스러운 선택이지만, 패닉을 복구하는 설계에는 영향을 줍니다.

> [!NOTE]
> WASI(WebAssembly System Interface)는 파일·시계·환경 변수 같은 OS 기능을 WASM 에 제공하는 표준입니다. 서버·엣지 런타임에서 사용되지만, 지원 범위와 버전은 런타임마다 다릅니다. 2026년 12월 기준으로도 세부 표준화가 진행 중이므로, 배포 대상 런타임의 문서를 확인하세요.

## 핵심 개념 2: no_std 임베디드의 제약

임베디드 타깃에서는 `std` 를 쓸 수 없고 `core` 만 사용합니다. `std` 가 제공하는 힙, 파일, 스레드, 네트워크가 없기 때문입니다.

```rust
#![no_std]
#![no_main]

use core::panic::PanicInfo;

#[panic_handler]
fn panic(_info: &PanicInfo) -> ! {
    loop {}
}
```

`#![no_std]` 는 표준 라이브러리 의존을 끊습니다. `Vec`, `String`, `Box` 를 쓰려면 할당자(allocator)를 제공하고 `extern crate alloc` 을 선언해야 합니다. 작은 MCU 에서는 힙 단편화를 피하려고 아예 고정 배열만 쓰는 경우가 많습니다.

```rust
const CAPACITY: usize = 64;

struct FixedLog {
    buffer: [u8; CAPACITY],
    len: usize,
}
```

고정 버퍼는 크기가 컴파일 시점에 정해지고, 할당 실패가 없습니다. 대신 **용량 초과를 어떻게 처리할지** 설계해야 합니다. 로그를 버릴지, 가장 오래된 항목을 덮어쓸지, 오류로 올릴지 정책을 정합니다.

```rust
impl core::fmt::Write for FixedLog {
    fn write_str(&mut self, s: &str) -> core::fmt::Result {
        let bytes = s.as_bytes();
        if self.len + bytes.len() > CAPACITY {
            return Err(core::fmt::Error);
        }
        self.buffer[self.len..self.len + bytes.len()].copy_from_slice(bytes);
        self.len += bytes.len();
        Ok(())
    }
}
```

`core::fmt::Write` 를 구현하면 `write!` 매크로를 힙 없이 쓸 수 있습니다. 잘라 쓰기를 허용하려면 UTF-8 문자 경계를 지켜야 합니다. 바이트 중간을 자르면 유효하지 않은 UTF-8 이 됩니다.

인터럽트와 하드웨어 레지스터는 `unsafe` 로 다룹니다. 메모리 맵 레지스터를 읽고 쓰는 코드는 컴파일러가 최적화로 제거하지 않도록 `read_volatile`·`write_volatile` 을 사용합니다.

```rust
// 실제 주소는 칩 데이터시트에 따라 다릅니다. 예시일 뿐입니다.
const GPIO_OUT: *mut u32 = 0x4002_0000 as *mut u32;

unsafe {
    core::ptr::write_volatile(GPIO_OUT, 1);
}
```

인터럽트 핸들러와 메인 루프가 공유하는 상태는 데이터 레이스를 피해야 합니다. `cortex-m` 진영에서는 `critical_section` 으로 인터럽트를 잠시 막거나, `AtomicBool` 같은 원자 타입을 씁니다. Embassy 같은 비동기 임베디드 프레임워크는 인터럽트를 Future 의 wake 로 연결합니다.

> [!WARNING]
> 임베디드에서 `loop {}` 로 패닉을 처리하면 워치독이 리셋할 때까지 장치가 멈춥니다. 패닉 시 로그를 남기고 안전한 상태로 전환한 뒤 리셋하는 정책을 정하세요. `defmt` 같은 경량 로깅 도구가 실무에서 널리 쓰입니다.

## 핵심 개념 3: 안정적인 FFI 경계 설계

C ABI 로 노출하는 함수는 Rust 의 풍부한 타입을 그대로 쓸 수 없습니다. 다음 규칙을 지킵니다.

- **`#[repr(C)]`** 를 붙여 구조체 필드 순서와 정렬을 고정합니다.
- **정수·부동소수·포인터** 처럼 ABI 가 명확한 타입을 씁니다. `String`, `Vec`, `Result`, 트레이트 객체는 그대로 넘기지 않습니다.
- **문자열은 포인터 + 길이** 로 전달하고, UTF-8 임을 문서화합니다.
- **엔디언을 명시** 합니다. 네트워크·파일·WASM 경계에서는 little-endian 을 쓰는 경우가 많지만, `to_le_bytes`/`from_le_bytes` 로 고정하세요.
- **경계를 넘는 패닉은 금지** 합니다. C ABI 를 넘어 unwind 하면 정의되지 않은 동작입니다. `catch_unwind` 로 막거나 `panic = "abort"` 를 사용합니다.
- **소유권 이전을 명시** 합니다. 호출자가 메모리를 해제할지, callee 가 복사할지 계약을 문서화합니다.

```rust
#[repr(C)]
pub struct Header {
    version: u16,
    kind: u16,
    len: u32,
}

#[unsafe(no_mangle)]
pub unsafe extern "C" fn write_message(ptr: *mut u8, capacity: usize) -> usize {
    let message = b"order-ok";
    if ptr.is_null() || capacity < message.len() {
        return 0;
    }
    unsafe {
        std::ptr::copy_nonoverlapping(message.as_ptr(), ptr, message.len());
    }
    message.len()
}
```

Rust 2024 에디션에서는 `#[no_mangle]` 대신 `#[unsafe(no_mangle)]` 을 씁니다. "이 이름을 링커에 그대로 노출한다"는 동작이 안전성 검토 대상임을 명시한 변화입니다.

반환값 `0` 을 실패로 쓰는 것은 C 스타일의 관례입니다. 더 풍부한 오류가 필요하면 `enum ErrorCode` 를 `#[repr(C)]` 로 정의하거나, out-parameter 로 구조체를 채웁니다. Rust 의 `Result<T, E>` 는 레이아웃이 보장되지 않으므로 그대로 노출하지 않습니다.

경계에서 또 하나 중요한 것은 **버전** 입니다. 구조체에 `version` 필드를 두고, 필드를 추가할 때는 크기·정렬이 바뀌지 않도록 예약 필드를 사용합니다. ABI 는 한 번 배포되면 바꾸기 어렵습니다.

## 핵심 개념 4: Python·Node 바인딩의 변환 계층

PyO3 는 Python C API 를 Rust 에서 안전하게 감싼 크레이트이고, maturin 이 빌드·패키징을 담당합니다. napi-rs 는 Node 의 N-API 바인딩을 제공합니다. 두 경우 모두 **Rust 값과 호스트 값 사이의 변환** 이 핵심입니다.

```rust
use pyo3::prelude::*;

#[pyclass]
struct Order {
    #[pyo3(get)]
    id: u64,
    #[pyo3(get)]
    total_cents: i64,
}

#[pymethods]
impl Order {
    #[new]
    fn new(id: u64, total_cents: i64) -> Self {
        Self { id, total_cents }
    }

    fn total_won(&self) -> i64 {
        self.total_cents / 100
    }
}
```

`#[pyclass]` 는 Rust 구조체를 Python 클래스로 노출합니다. 필드를 `get` 으로 공개하면 Python 에서 읽을 수 있습니다. 메서드는 `#[pymethods]` 에 모읍니다.

변환은 크게 두 방향입니다.

- **Rust → 호스트**: 값을 소유한 호스트 객체로 복사합니다. Python `str`, JS `string` 은 Rust 의 `String` 과 표현이 다릅니다.
- **호스트 → Rust**: 타입을 검증하고 Rust 소유 값으로 복사합니다. 호스트 객체를 빌린 채 Rust 수명에 묶을 수 없습니다.

```rust
#[derive(Debug)]
struct ConvertError(String);

trait FromValue: Sized {
    fn from_value(value: &Value) -> Result<Self, ConvertError>;
}
```

경계에서는 항상 검증합니다. Python 에서 `int` 로 기대한 값이 `str` 로 올 수 있고, 필드가 빠질 수 있으며, `None` 이 올 수 있습니다. 검증 실패는 패닉이 아니라 호스트 언어의 예외(exception)로 변환해야 합니다.

GIL(Global Interpreter Lock)도 고려합니다. CPython 은 기본적으로 한 번에 하나의 스레드만 Python 바이트코드를 실행합니다. Rust 코드가 GIL 을 놓고 오래 걸리는 작업을 하면 다른 Python 스레드가 실행될 수 있지만, Rust 쪽에서 Python 객체를 만지려면 다시 GIL 을 잡아야 합니다. 최근 Python 은 free-threaded 빌드를 제공하지만, 2026년 12월 기준 일반적인 배포판은 여전히 GIL 기반으로 동작하는 경우가 많습니다. 대상 Python 버전과 배포판을 확인하세요.

Node 바인딩에서는 이벤트 루프를 막지 않는 것이 중요합니다. CPU 를 오래 쓰는 Rust 함수를 동기로 호출하면 Node 의 이벤트 루프가 멈춥니다. napi-rs 의 비동기 작업(`AsyncTask`, `ThreadsafeFunction`)으로 워커 스레드에 넘기고 Promise 로 결과를 돌려주는 패턴을 씁니다.

> [!TIP]
> 바인딩의 성능은 "Rust 가 빠른가"보다 "경계를 몇 번 넘는가"에 좌우됩니다. 작은 호출을 수천 번 하지 말고, 배치 API 로 한 번에 많은 데이터를 넘기세요. 변환 비용과 할당을 줄이는 것이 첫 번째 최적화입니다.

## 핵심 개념 5: 대상 선택과 검증

세 가지 배포 대상은 요구사항이 다릅니다.

| 기준 | WebAssembly | 임베디드(no_std) | Python/Node 바인딩 |
|---|---|---|---|
| 실행 위치 | 브라우저·엣지·서버 런타임 | MCU·보드 | 호스트 프로세스 내부 |
| 메모리 | 선형 메모리, 호스트와 분리 | 수 KB~수 MB, 힙 선택 | 호스트 힙 공유 |
| std | 부분 지원(플랫폼 의존) | 불가(core) | 가능 |
| 주요 비용 | 다운로드 크기, 경계 복사 | 메모리·전력·실시간성 | 변환·GIL·이벤트 루프 |
| 디버깅 | 브라우저 devtools, 소스맵 | 프로브·UART·defmt | 호스트 디버거·로그 |
| 배포 | `.wasm` + JS 글루 | 펌웨어 이미지 | wheel·`.node` |

선택 기준은 단순합니다. **브라우저에서 실행해야 하는가**, **OS 없는 하드웨어에서 돌아야 하는가**, **기존 Python/Node 서비스에 붙여야 하는가** 입니다. 셋 다 아니라면 네이티브 바이너리가 가장 단순하고 빠릅니다.

검증 전략도 다릅니다.

- WASM: 브라우저 통합 테스트, `wasmtime` 으로 서버 사이드 테스트, 번들 크기 예산.
- 임베디드: QEMU 나 실제 보드에서 스모크 테스트, 링커 스크립트와 메모리 맵 확인, 워치독 시나리오.
- 바인딩: 호스트 언어의 테스트 프레임워크(pytest, node:test)에서 왕복 변환과 오류 경로를 검증.

▶ 오른쪽 IDE의 `examples/01_fixed_buffer.rs` 를 실행해 보세요. 힙 없이 `core::fmt::Write` 로 로그를 쓰고, 용량 초과를 명시적으로 처리합니다.

▶ `examples/02_wasm_abi.rs` 에서는 `repr(C)` 헤더, 포인터+길이 문자열, little-endian 인코딩을 확인합니다.

▶ `examples/03_binding_shape.rs` 에서는 PyO3/napi 스타일의 값 변환과 타입 오류 처리를 표준 라이브러리로 모델링합니다.

## 실무에서는

- **경계에는 소유권이 있는 값만 보냅니다.** 빌린 참조는 호스트 객체의 수명과 Rust 의 수명이 맞지 않아 위험합니다. 복사 비용을 감수하고 명시적인 값으로 변환하세요.
- **패닉을 경계 밖으로 내보내지 않습니다.** FFI 함수는 모든 입력을 검증하고, 오류 코드나 호스트 예외로 변환합니다. `catch_unwind` 는 `UnwindSafe` 제약과 오버헤드를 확인하세요.
- **ABI 를 문서화하고 버전을 붙입니다.** 구조체 크기, 필드 순서, 엔디언, 문자열 인코딩, 메모리 해제 주체를 README 와 코드 주석에 남깁니다.
- **WASM 크기를 예산으로 관리합니다.** 기능을 추가할 때마다 `.wasm` 크기를 측정하고, `wasm-opt` 와 프로파일 설정을 CI 에 넣습니다. 큰 의존성 하나가 수백 KB 를 추가할 수 있습니다.
- **임베디드에서는 할당을 기본값으로 두지 않습니다.** 힙을 쓰더라도 시작 시 예약하고, 런타임 할당을 피합니다. 단편화와 최악 실행 시간(WCET)을 고려하세요.
- **인터럽트 공유 상태를 최소화합니다.** 원자 타입이나 critical section 을 쓰고, 긴 연산은 인터럽트 밖으로 옮깁니다.
- **바인딩은 배치 API 로 설계합니다.** 호출당 변환 비용이 크므로 `process_many(items)` 처럼 묶어서 넘기고, 대용량은 스트리밍이나 공유 메모리를 검토하세요.
- **호스트 언어의 예외·에러 규약을 지킵니다.** Python 에서는 `PyErr`, Node 에서는 `napi::Error` 로 변환합니다. Rust 의 `unwrap` 은 호스트 프로세스를 죽입니다.

> [!CAUTION]
> WASM 샌드박스는 안전하지만, 호스트가 제공하는 API(파일·네트워크·DOM)를 통해 공격 표면이 생깁니다. 신뢰할 수 없는 입력은 크기 제한과 검증을 거치고, 호스트 함수에 넘기는 권한을 최소화하세요.

## 정리

- WASM 은 선형 메모리와 호스트 글루를 통해 동작하며, 문자열·구조체는 경계에서 복사·변환됩니다. 크기와 경계 횟수가 성능을 좌우합니다.
- `no_std` 임베디드는 `core` 만 사용하고, 고정 버퍼·명시적 오류·`unsafe` 레지스터 접근·인터럽트 안전성이 핵심입니다.
- FFI 경계는 `repr(C)`, 포인터+길이, 명시적 엔디언, 패닉 금지, 소유권 계약으로 설계합니다.
- PyO3·napi 바인딩은 호스트 값과 Rust 값 사이의 검증된 변환 계층입니다. GIL 과 이벤트 루프를 고려해야 합니다.
- 네이티브가 가능하면 네이티브가 가장 단순합니다. 경계는 필요할 때만 만들고, 경계 비용을 측정하세요.

## 다음 강의 예고

다음 모듈 [캡스톤과 최신 트렌드](/courses/rust/09-capstone-trends/01-capstone-cli)에서는 지금까지 배운 파싱·이터레이터·에러 처리·serde·rayon 을 하나로 묶어 로그 분석 CLI 를 만들고, 이어서 tokio·axum 기반 비동기 키-값 서비스를 완성합니다. 마지막으로 2026년 12월 기준 Rust 생태계의 변화와 채용 시장을 정리합니다.

## 더 읽을거리

- [Rust and WebAssembly — The wasm-bindgen Guide](https://rustwasm.github.io/docs/wasm-bindgen/)
- [The Embedded Rust Book](https://docs.rust-embedded.org/book/)
- [The Rust Nomicon — FFI](https://doc.rust-lang.org/nomicon/ffi.html)
- [PyO3 User Guide](https://pyo3.rs/latest/)
- [napi-rs Documentation](https://napi.rs/)
- [WebAssembly Specification](https://webassembly.github.io/spec/)
- [Rust Reference — External blocks and unsafe attributes](https://doc.rust-lang.org/reference/items/external-blocks.html)
