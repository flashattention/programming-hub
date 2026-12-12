---
title: "unsafe와 FFI"
summary: "안전한 Rust 로 표현할 수 없는 경계에서 쓰는 unsafe 의 다섯 가지 능력과, 원시 포인터·extern \"C\"·안전한 추상화·Miri 를 배웁니다. unsafe 가 빌림 검사를 끄지 않는다는 점과, 불변식을 문서화하고 감싸는 방법을 실습합니다."
duration: 60
level: 고급
tags: [rust, unsafe, ffi, raw-pointer, extern-c, miri, safety]
requiresKey: false
objectives:
  - "unsafe 블록이 허용하는 다섯 가지 연산을 나열하고, unsafe 가 비활성화하지 않는 규칙을 설명할 수 있다"
  - "원시 포인터의 널·정렬·범위·수명 불변식을 확인하고 from_raw_parts 로 슬라이스를 만들 수 있다"
  - "extern \"C\" 함수를 호출하고 #[unsafe(no_mangle)] 로 C ABI 함수를 내보낼 수 있다"
  - "unsafe 블록을 안전한 API 뒤에 감추고, 불변식과 SAFETY 주석으로 계약을 문서화할 수 있다"
  - "Miri 가 잡는 UB 유형과 잡지 못하는 영역을 구분하고, unsafe 코드 검증 절차를 설명할 수 있다"
---

## 왜 필요한가요?

지금까지의 Rust 코드는 모두 **안전한 Rust(safe Rust)** 였습니다. 컴파일러가 소유권·빌림·초기화를 검사하고, 데이터 레이스와 댕글링 참조를 막아 줍니다. 웹 서비스, CLI, 데이터 처리의 대부분은 안전한 Rust 만으로 충분합니다.

그런데 경계에서는 안전한 Rust 로 표현할 수 없는 일이 있습니다.

- 운영체제가 제공하는 C 라이브러리 함수(`abs`, `strlen`, `getenv`)를 호출해야 합니다.
- C·C++ 라이브러리에 Rust 함수를 콜백으로 넘겨야 합니다.
- `Vec` 의 내부 버퍼를 직접 다뤄 `split_at_mut` 같은 자료구조를 구현해야 합니다.
- 임베디드·커널처럼 하드웨어 레지스터 주소를 직접 읽고 써야 합니다.
- 성능이 극도로 중요한 곳에서 경계 검사를 생략해야 합니다.

이때 쓰는 키워드가 `unsafe` 입니다. 하지만 이름 때문에 오해하기 쉽습니다. `unsafe` 는 "이 블록에서는 무엇이든 한다"가 아니라, **"컴파일러가 증명하지 못한 불변식을 프로그래머가 보증한다"**는 선언입니다. 보증이 틀리면 정의되지 않은 동작(UB)이 되고, 프로그램은 어떤 일이든 일어날 수 있습니다.

이번 강의는 unsafe 를 "필요악"이 아니라 **계약과 경계**로 다룹니다. 다섯 가지 능력, 원시 포인터의 불변식, C ABI, 안전한 래퍼, Miri 검증까지 순서대로 익힙니다. 목표는 unsafe 를 많이 쓰는 것이 아니라, **unsafe 블록을 작고 검증 가능하게 유지하는 것**입니다.

## 핵심 개념 1: unsafe 의 다섯 가지 능력

`unsafe` 블록(또는 `unsafe fn`) 안에서만 허용되는 연산은 다음 다섯 가지입니다.

1. **원시 포인터 역참조**: `*const T` / `*mut T` 가 가리키는 값을 읽거나 씁니다.
2. **unsafe 함수·메서드 호출**: `unsafe fn`, `get_unchecked`, `from_raw_parts` 등.
3. **가변 정적 변수 접근**: `static mut` 을 읽거나 씁니다.
4. **unsafe 트레이트 구현**: `unsafe impl Send for T` 처럼 안전성 계약이 있는 트레이트.
5. **union 필드 접근**: `union` 의 필드를 읽습니다(쓰기는 안전).

2024 에디션에서는 여기에 **unsafe 속성**과 **unsafe extern 블록**이 추가로 명시됩니다. `#[unsafe(no_mangle)]`, `unsafe extern "C" { ... }` 처럼 "이 선언이 안전성 계약을 가진다"는 것을 표시합니다. 컴파일러가 경고 대신 오류로 알려 주므로, 마이그레이션 시 누락을 잡기 쉽습니다.

중요한 것은 unsafe 가 **끄지 않는 것**입니다.

- 소유권과 빌림 규칙은 그대로 적용됩니다. `unsafe` 안에서도 `&mut` 두 개를 동시에 만들 수 없습니다.
- 타입 검사, 초기화 검사, `Drop` 호출은 그대로입니다.
- `unsafe` 블록은 "이 안의 모든 것이 안전하다"는 뜻이 아니라, "이 안의 특정 연산에 대한 불변식을 내가 보증한다"는 뜻입니다.

```rust
let mut v = vec![1, 2, 3];
// unsafe { let a = &mut v; let b = &v; } // unsafe 안에서도 E0502
let x = unsafe { *v.as_ptr().add(1) };    // 이 한 연산만 계약 대상
```

> [!WARNING]
> `unsafe` 를 "컴파일러를 조용히 시키는 도구"로 쓰면 안 됩니다. 빌림 오류를 피하려고 원시 포인터로 우회하면, 컴파일러 대신 런타임에 UB 라는 훨씬 비싼 대가를 치릅니다.

## 핵심 개념 2: 원시 포인터와 불변식

`*const T` 와 `*mut T` 는 C 의 포인터와 비슷합니다. 만들고 복사하는 것은 안전하고, **역참조가 unsafe** 입니다. 역참조하려면 다음을 보증해야 합니다.

- **널이 아니다**: `ptr::null()` 역참조는 UB.
- **정렬되어 있다**: `T` 의 `align_of` 배수 주소.
- **초기화되어 있다**: `MaybeUninit` 이 아닌 이상 유효한 값.
- **할당 범위 안이다**: `add`/`offset` 결과가 같은 할당을 벗어나면 UB.
- **수명이 유효하다**: 가리키는 값이 아직 해제되지 않았다.
- **별칭 규칙을 지킨다**: `&mut T` 가 살아 있는 동안 다른 읽기/쓰기가 겹치지 않는다.

```rust
let mut value = 10;
let p = &mut value as *mut i32;
unsafe {
    // SAFETY: p 는 살아 있는 value 를 가리키고, 이 블록 동안 다른 참조가 없습니다.
    *p += 1;
}
```

`NonNull<T>` 는 "널이 아님"을 타입으로 보장하는 래퍼입니다. `Option<NonNull<T>>` 는 niche 최적화로 포인터 크기를 유지하면서 null 을 표현합니다. `Box::into_raw` / `Box::from_raw` 는 소유권을 원시 포인터로 넘기고 되찾는 짝입니다. `into_raw` 후 `from_raw` 를 잊으면 메모리 누수, 두 번 호출하면 double free 입니다.

`slice::from_raw_parts(ptr, len)` 는 포인터와 길이로 슬라이스를 만듭니다. 이 함수의 안전성 계약은 엄격합니다.

- `ptr` 은 널이 아니고 `T` 에 정렬되어야 합니다.
- `len` 개 원소가 초기화되어 있어야 합니다.
- 전체 범위가 하나의 할당 안에 있어야 합니다.
- 반환된 슬라이스의 수명 동안 메모리가 유효해야 합니다.

이 계약을 하나라도 어기면 UB 입니다. 컴파일러는 검사하지 않습니다. 그래서 `from_raw_parts` 를 호출하는 코드는 **한 곳에 모으고**, 왜 계약이 성립하는지 주석으로 남깁니다.

```rust
// SAFETY: ptr 은 vec 의 버퍼이고, len 은 vec.len() 이며, vec 은 이 블록 동안 살아 있습니다.
let slice = unsafe { std::slice::from_raw_parts(vec.as_ptr(), vec.len()) };
```

`get_unchecked(i)` 도 같은 종류입니다. 인덱스가 범위 안임을 증명할 수 있을 때만 씁니다. "빠를 것 같아서" 쓰면, 범위를 벗어난 순간 UB 이고 디버그 빌드에서도 잡히지 않을 수 있습니다. 안전한 `v[i]` 의 경계 검사는 대부분 분기 예측으로 거의 공짜입니다.

▶ 오른쪽 IDE의 `examples/01_raw_pointers.rs` 를 실행해 보세요. 원시 포인터 읽기·쓰기, 포인터 연산, `NonNull`, `split_at_mut`, `get_unchecked` 를 SAFETY 주석과 함께 확인할 수 있습니다.

## 핵심 개념 3: extern "C" — C 세계와 대화하기

FFI(Foreign Function Interface)의 기본은 C ABI 입니다. C 는 사실상의 공용어이고, 대부분의 언어가 C 호출 규약을 지원합니다.

```rust
unsafe extern "C" {
    fn abs(input: i32) -> i32;
    fn strlen(text: *const c_char) -> usize;
}

let n = unsafe { abs(-7) };
```

2024 에디션에서는 `extern` 블록 앞에 `unsafe` 를 붙입니다. 블록 안의 함수가 안전성 계약을 가진다는 것을 명시하는 변화입니다. 함수 하나하나가 아니라 블록 전체에 적용됩니다.

Rust 함수를 C 에 노출하려면 `extern "C"` 와 `#[unsafe(no_mangle)]` 을 씁니다.

```rust
#[unsafe(no_mangle)]
pub extern "C" fn order_total(qty: u32, unit_price: u32) -> u64 {
    qty as u64 * unit_price as u64
}
```

`no_mangle` 은 심볼 이름을 그대로 유지해 C 가 링크할 수 있게 합니다. `extern "C"` 는 호출 규약을 C 로 맞춥니다. 구조체를 주고받는다면 `#[repr(C)]` 로 필드 배치를 C 와 일치시켜야 합니다. Rust 기본 레이아웃은 보장되지 않습니다.

문자열은 특히 주의합니다. C 문자열은 null 로 끝나고 길이를 따로 저장하지 않습니다.

- Rust → C: `CString::new(s)` 로 null 종료 문자열을 만들고 `as_ptr()` 을 넘깁니다. `CString` 이 살아 있는 동안만 포인터가 유효합니다.
- C → Rust: `CStr::from_ptr(ptr)` 로 빌린 뷰를 만들고, `to_str()` 로 UTF-8 검사를 합니다. 포인터가 null 이거나 null 종료가 아니면 UB 입니다.

소유권 규칙도 합의해야 합니다. "C 가 반환한 포인터를 Rust 가 해제하는가", "Rust 가 넘긴 문자열을 C 가 보관하는가"를 문서화하지 않으면 누수나 double free 가 됩니다. `Box::into_raw` 로 넘긴 소유권은 반드시 짝이 되는 `from_raw` 로 회수합니다.

> [!CAUTION]
> panic 이 FFI 경계를 넘으면 UB 입니다. C 에 노출하는 `extern "C"` 함수는 panic 하지 않도록 작성하고, 내부에서 panic 가능한 코드를 호출한다면 `std::panic::catch_unwind` 로 감싸 에러 코드로 변환합니다. `catch_unwind` 도 모든 panic 을 잡지는 못하므로(예: abort panic), 경계 함수는 단순하게 유지합니다.

## 핵심 개념 4: 안전한 추상화로 감싸기

unsafe 코드의 좋은 형태는 **작고, 검증되고, 안전한 API 뒤에 숨겨진** 것입니다. 표준 라이브러리의 `Vec`, `String`, `split_at_mut` 도 내부에 unsafe 가 있지만, 바깥에서는 안전하게 씁니다.

```rust
struct ByteBuffer {
    data: Box<[u8]>,
    len: usize,
}

impl ByteBuffer {
    fn push(&mut self, byte: u8) -> bool {
        if self.len == self.data.len() { return false; }
        // SAFETY: len < data.len() 이므로 쓸 자리가 있다.
        unsafe { self.data.as_mut_ptr().add(self.len).write(byte); }
        self.len += 1;
        true
    }

    fn as_slice(&self) -> &[u8] {
        // SAFETY: data[..len] 은 초기화되어 있고 len <= data.len() 이다.
        unsafe { std::slice::from_raw_parts(self.data.as_ptr(), self.len) }
    }
}
```

바깥에서는 `push`, `as_slice` 만 보입니다. 필드는 private 이므로 불변식(`len <= data.len()`, `data[..len]` 초기화)을 깰 방법이 없습니다. 이것이 **캡슐화된 unsafe** 입니다.

```mermaid
flowchart TD
    A["안전한 공개 API<br/>push / as_slice / len"] --> B["작은 unsafe 블록<br/>원시 포인터 쓰기·슬라이스 생성"]
    B --> C["불변식<br/>len ≤ capacity<br/>data[..len] 초기화"]
    C --> D["테스트 + Miri<br/>경계·별칭·초기화 검증"]
    D --> A
```

안전한 추상화를 만들 때의 규칙입니다.

- **unsafe 블록을 최소화합니다.** 함수 전체를 unsafe 로 만들지 말고, 계약이 필요한 한 줄만 감쌉니다.
- **`// SAFETY:` 주석을 씁니다.** 어떤 불변식이 왜 성립하는지 적습니다. 미래의 리뷰어와 미래의 자신을 위한 계약입니다.
- **공개 API 는 안전하게.** `pub unsafe fn` 은 정말로 호출자가 계약을 이해해야 할 때만. 가능하면 안전한 함수 안에서 검사를 수행합니다.
- **경계에서 검증합니다.** 인덱스 범위, 널, 길이, 정렬을 안전한 쪽에서 확인하고 unsafe 에는 검증된 값만 넘깁니다.
- **`debug_assert!` 를 활용합니다.** 릴리스에서는 사라지지만, 테스트·디버그 빌드에서 불변식을 조기에 잡습니다.
- **Drop 구현을 신중히.** unsafe 로 자원을 다뤘다면 Drop 에서 정확히 한 번 해제해야 합니다. `ManuallyDrop` 은 마지막 수단입니다.

▶ 오른쪽 IDE의 `examples/03_safe_wrapper.rs` 를 실행해 보세요. `ByteBuffer` 가 unsafe 쓰기·슬라이스 생성을 안전한 API 뒤에 감추고, 용량 초과 시에도 메모리를 덮어쓰지 않는 모습을 볼 수 있습니다.

## 핵심 개념 5: Miri 와 검증 도구

unsafe 코드는 컴파일러가 검사하지 않으므로, 실행해서 UB 를 찾아야 합니다. **Miri** 는 Rust 의 중간 표현(MIR)을 해석해 UB 를 찾는 도구입니다.

```bash
rustup +nightly component add miri
cargo +nightly miri test
```

Miri 가 잡는 대표적인 UB 는 다음과 같습니다.

- 범위를 벗어난 포인터 접근
- 초기화되지 않은 메모리 읽기
- 잘못된 정렬의 포인터 역참조
- 해제된 메모리 사용(use-after-free)
- 별칭 규칙 위반(`&mut` 와 `&` 가 동시에 같은 메모리를 가리킴)
- null 역참조

Miri 는 모든 것을 잡지는 못합니다. FFI 호출은 기본적으로 지원하지 않고(외부 함수는 스텁 처리), 데이터 레이스는 스레드 스케줄에 따라 재현이 어려울 수 있으며, 실행 시간이 느립니다. 그래도 순수 Rust unsafe 코드의 기본 검증으로 매우 유용합니다.

다른 도구도 함께 씁니다.

| 도구 | 잡는 것 | 한계 |
|---|---|---|
| Miri | UB, 별칭, 초기화, 정렬 | 느림, FFI 미지원 |
| ASan/UBSan | 메모리 오류, 일부 UB | 러스트 빌드 설정 필요 |
| proptest/fuzz | 예상 못 한 입력 | UB 자체를 보장하지 않음 |
| 코드 리뷰 | 계약 누락, 소유권 오해 | 사람의 주의력에 의존 |

```mermaid
flowchart LR
    A["Rust 코드"] -->|"extern C"| B["C 라이브러리"]
    B -->|"콜백 · 포인터"| A
    B --> C["OS / 하드웨어"]
    A --> D["Miri<br/>순수 Rust UB 검증"]
    B --> E["ASan · Valgrind<br/>C 쪽 메모리 검사"]
    D -.->|"FFI 경계는 별도"| E
```

Miri 는 크레이트 의존성 없이 `rustc` 로 실행하는 이 코스 샌드박스에서는 바로 돌릴 수 없습니다. 본문의 명령은 로컬 개발 환경 기준이며, 샌드박스 예제는 SAFETY 주석과 경계 검사로 불변식을 드러내는 데 집중합니다.

## 핵심 개념 6: unsafe 를 쓰지 말아야 할 때

대부분의 경우 unsafe 는 필요 없습니다. 다음을 먼저 확인하세요.

- 표준 라이브러리에 이미 안전한 API 가 있는가? (`split_at_mut`, `copy_from_slice`, `get`, `checked_*`)
- 크레이트생태계에 검증된 구현이 있는가? (직접 만들기 전에)
- 성능 문제라면 측정으로 병목이 확인되었는가?
- `static mut` 대신 `OnceLock`, `AtomicUsize`, `Mutex` 로 표현할 수 있는가?
- 원시 포인터 대신 인덱스·ID 로 그래프를 표현할 수 있는가?

unsafe 를 도입하면 얻는 것보다 잃는 것이 클 수 있습니다. 컴파일러의 보증이 사라지고, 리뷰·테스트·Miri·플랫폼별 검증 부담이 생깁니다. "unsafe 를 써서 10% 빨라졌다"면, 그 10% 가 정말 필요한지, 안전한 대안으로 같은 효과를 낼 수 있는지 먼저 따져야 합니다.

## 실무에서는

- **unsafe 블록마다 SAFETY 주석을 답니다.** "왜 이 포인터가 유효한가", "왜 별칭이 겹치지 않는가"를 구체적으로 적습니다. `// SAFETY: 괜찮음`은 주석이 아닙니다.
- **unsafe 를 모듈 경계에 가둡니다.** 공개 API 는 안전하게 유지하고, unsafe 는 작은 내부 함수·모듈에 모읍니다. 리뷰 범위가 줄어듭니다.
- **FFI 경계에서 소유권을 문서화합니다.** 누가 할당하고 누가 해제하는지, 문자열 인코딩은 무엇인지, null 허용 여부를 헤더·doc 주석에 명시합니다.
- **panic 을 경계 밖으로 내보내지 않습니다.** `extern "C"` 함수는 에러 코드를 돌려주고, 내부 panic 은 `catch_unwind` 로 잡습니다.
- **`static mut` 을 피합니다.** `OnceLock`, `LazyLock`, 원자 타입, `Mutex` 로 대체합니다. 전역 가변 상태는 데이터 레이스의 온상입니다.
- **Miri 를 CI 에 넣습니다.** unsafe 코드가 있는 크레이트는 `cargo +nightly miri test` 를 정기적으로 돌립니다. 느리지만 조기 발견 가치가 큽니다.
- **의존성의 unsafe 도 봅니다.** 직접 쓰지 않아도 라이브러리가 unsafe 를 쓸 수 있습니다. `cargo geiger` 같은 도구로 규모를 파악하고, 중요한 의존성은 감사합니다.
- **플랫폼 차이를 테스트합니다.** 포인터 크기, 정렬, C ABI 는 플랫폼마다 다릅니다. 32비트·ARM 에서 깨지는 unsafe 는 흔합니다.

## 정리

- unsafe 는 다섯 가지 연산(원시 포인터 역참조, unsafe 함수 호출, static mut 접근, unsafe 트레이트 구현, union 필드 접근)을 허용하지만, 소유권·빌림·타입 검사는 끄지 않습니다.
- unsafe 는 "컴파일러가 증명하지 못한 불변식을 프로그래머가 보증한다"는 계약입니다. 보증이 틀리면 UB 입니다.
- 원시 포인터는 널·정렬·초기화·범위·수명·별칭 규칙을 모두 만족해야 역참조할 수 있습니다. `from_raw_parts` 와 `get_unchecked` 는 특히 엄격합니다.
- FFI 는 `unsafe extern "C"` 로 함수를 선언하고, `#[unsafe(no_mangle)] pub extern "C"` 로 내보냅니다. `repr(C)`, C 문자열, 소유권, panic 경계를 문서화합니다.
- unsafe 는 작은 블록으로 가두고 안전한 API 뒤에 숨깁니다. SAFETY 주석과 경계 검사가 계약을 지탱합니다.
- Miri 는 순수 Rust UB 를 찾는 강력한 도구지만 FFI·타이밍·성능 문제는 다루지 못합니다.
- 대부분의 코드는 unsafe 없이 작성할 수 있습니다. 안전한 대안과 측정을 먼저 확인합니다.

## 다음 강의 예고

다음 모듈 [동시성](/courses/rust/06-concurrency/01-threads-send-sync)에서는 여러 스레드가 동시에 실행되는 세계로 들어갑니다. `thread::spawn` 과 `join`, 스택을 빌리는 scoped thread, `Send`/`Sync` 가 무엇을 보장하는지, 컴파일러가 데이터 레이스를 어떻게 막는지 배웁니다. unsafe 없이도 안전한 동시성을 설계하는 감각을 만든 뒤, 채널·공유 상태·rayon·async·tokio 로 확장합니다.

## 더 읽을거리

- [The Rustonomicon](https://doc.rust-lang.org/nomicon/)
- [The Rust Programming Language — 20. Unsafe Rust](https://doc.rust-lang.org/book/ch20-00-unsafe-rust.html)
- [Rust Reference — Unsafe Blocks](https://doc.rust-lang.org/reference/expressions/block-expr.html#unsafe-blocks)
- [std::slice::from_raw_parts 문서](https://doc.rust-lang.org/std/slice/fn.from_raw_parts.html)
- [Miri GitHub 저장소](https://github.com/rust-lang/miri)
- [Rust FFI Omnibus](http://jakegoulding.com/rust-ffi-omnibus/)
