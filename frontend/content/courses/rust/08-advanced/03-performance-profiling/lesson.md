---
title: "성능 엔지니어링"
summary: "감이 아니라 측정으로 병목을 찾는 방법을 배웁니다. 프로파일러와 플레임그래프 읽기, 할당 횟수 계측, 데이터 레이아웃과 캐시, LTO·PGO·SIMD 같은 최적화 수단을 비용과 함께 정리합니다."
duration: 65
level: 고급
tags: [rust, performance, profiling, flamegraph, allocation, lto, pgo, simd]
requiresKey: false
objectives:
  - "프로파일링 도구로 CPU 시간과 할당이 어디에 쓰이는지 측정하고 병목을 특정할 수 있다"
  - "커스텀 GlobalAlloc 으로 할당 횟수와 바이트를 계측해 최적화 전후를 비교할 수 있다"
  - "데이터 레이아웃과 캐시 지역성이 성능에 미치는 영향을 설명하고 개선안을 적용할 수 있다"
  - "LTO·codegen-units·PGO·target-cpu 같은 빌드 옵션의 효과와 부작용을 비교할 수 있다"
  - "마이크로벤치마크의 잡음과 편향을 줄이는 측정 방법을 설계할 수 있다"
---

## 왜 필요한가요?

"이 함수가 느린 것 같아요"라는 말은 최적화의 출발점으로는 약합니다. 실제로 느린 곳은 개발자가 예상하지 못한 곳인 경우가 많습니다. 직렬화 코드를 의심했는데 알고 보니 로그 문자열을 매 요청마다 `format!` 으로 만들고 있었거나, 데이터베이스 쿼리보다 JSON 파싱이 병목이었던 식입니다.

성능 문제는 두 종류로 나뉩니다. **처리량(throughput)** 은 단위 시간에 몇 건을 처리하는지, **지연(latency)** 은 한 건이 얼마나 걸리는지입니다. 평균 지연이 낮아도 p99 지연이 크면 사용자는 "가끔 멈춘다"고 느낍니다. 어떤 지표를 개선할지 먼저 정해야 측정도 의미가 있습니다.

Rust 는 "제로 코스트 추상화"를 내세우지만, 그 말은 추상화가 **최적화된 뒤** 비용이 없다는 뜻입니다. `clone()` 한 번, `format!` 한 번, `Box` 한 번은 각각 할당과 복사를 만듭니다. 이번 강의에서는 측정 도구를 세우고, 할당과 레이아웃을 관찰하고, 빌드 옵션과 SIMD 를 적용하는 순서를 익힙니다. 원칙은 하나입니다. **측정하고, 가설을 세우고, 바꾸고, 다시 측정합니다.**

## 핵심 개념 1: 프로파일링으로 병목 찾기

프로파일러는 크게 두 방식입니다.

| 방식 | 원리 | 장점 | 단점 |
|---|---|---|---|
| 샘플링(sampling) | 주기적으로 호출 스택을 캡처 | 오버헤드가 작아 운영에 가까움 | 짧은 구간은 놓칠 수 있음 |
| 계측(instrumentation) | 함수 진입·종료마다 기록 | 호출 횟수·시간이 정확 | 오버헤드가 크고 코드 변경 필요 |

Linux 에서 널리 쓰는 `perf` 는 샘플링 방식입니다.

```bash
# 릴리스 바이너리에 디버그 심볼을 남겨야 함수 이름이 보입니다.
cargo build --release
perf record -g ./target/release/logctl analyze sample.log
perf report
```

`perf report` 는 어떤 함수가 CPU 를 많이 썼는지 보여 줍니다. `-g` 로 호출 그래프를 수집하면 "누가 이 함수를 호출했는지"를 볼 수 있습니다. 이를 시각화한 것이 **플레임그래프(flamegraph)** 입니다. 가로축은 샘플 비율, 세로축은 호출 깊이입니다. 넓은 사각형이 시간을 많이 쓴 함수입니다.

```mermaid
flowchart TD
    A["전체 요청 100%"] --> B["main 98%"]
    B --> C["analyze 82%"]
    C --> D["parse_line 55%"]
    C --> E["aggregate 20%"]
    D --> F["regex 40%"]
    D --> G["String::from 12%"]
    E --> H["BTreeMap insert 15%"]
```

플레임그래프를 읽을 때는 **넓이**를 봅니다. 세로로 긴 것은 호출 깊이일 뿐, 그 자체로 느리다는 뜻이 아닙니다. 가장 넓은 리프 함수부터 공략합니다. 위 그림이라면 정규식 파싱이 첫 번째 후보입니다.

> [!NOTE]
> 릴리스 최적화는 인라인과 함수 제거를 수행하므로 스택이 납작해질 수 있습니다. 프로파일링용 빌드에서는 `debug = true`, `strip = false` 를 유지하고, 필요하면 `-C force-frame-pointers=yes` 를 씁니다.

Cargo 프로젝트에서는 `criterion` 으로 마이크로벤치마크를 작성합니다. 이 샌드박스는 `cargo bench` 를 실행하지 않으므로, 본문에서는 `std::time::Instant` 로 직접 측정하는 방법을 사용합니다. 실제 프로젝트에서는 criterion 이 통계 처리와 기준선 비교를 대신해 줍니다.

### 좋은 측정의 조건

- **릴리스 빌드로 측정합니다.** 디버그 빌드는 `opt-level=0` 이라 실제 성능과 다릅니다. 이 샌드박스에서는 파일 첫 줄에 `// hub: release` 를 쓰면 `opt-level=3` 으로 컴파일됩니다.
- **워밍업을 둡니다.** 첫 실행은 페이지 폴트, 분기 예측 미스, JIT(해당되는 경우)의 영향을 받습니다.
- **여러 번 측정하고 중앙값이나 최솟값을 봅니다.** 평균은 이상치 하나에 흔들립니다.
- **입력을 고정합니다.** 난수를 쓴다면 시드를 고정하고, 데이터 크기를 실제와 비슷하게 맞춥니다.
- **결과를 소비합니다.** `black_box` 로 컴파일러가 계산을 제거하지 못하게 합니다.

```rust
use std::hint::black_box;
use std::time::Instant;

let start = Instant::now();
let result = black_box(work(black_box(&data)));
let elapsed = start.elapsed();
```

`black_box` 는 "이 값은 알 수 없다"고 컴파일러에 알려 최적화를 막는 표준 도구입니다. 측정 대상이 순수 함수라면 입력과 출력 모두 감싸세요.

## 핵심 개념 2: 할당 추적

힙 할당은 생각보다 비쌉니다. 할당자는 크기 클래스를 찾고, 락을 잡거나 스레드 로컬 캐시를 갱신하고, 필요하면 시스템 콜을 합니다. 한 번의 할당은 수십 나노초일 수 있지만, 요청마다 수백 번 일어나면 누적됩니다.

Rust 에서는 `#[global_allocator]` 로 할당을 직접 셀 수 있습니다.

```rust
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicUsize, Ordering};

struct Counting;
static ALLOCS: AtomicUsize = AtomicUsize::new(0);

unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        ALLOCS.fetch_add(1, Ordering::Relaxed);
        unsafe { System.alloc(layout) }
    }
    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        unsafe { System.dealloc(ptr, layout) }
    }
}

#[global_allocator]
static GLOBAL: Counting = Counting;
```

이 계측기는 학습·테스트용입니다. 운영에서는 원자 증가 자체가 병목이 될 수 있으므로, 스레드 로컬 카운터를 쓰거나 `dhat`, `heaptrack`, `jemalloc` 의 통계 기능을 사용합니다.

할당을 줄이는 대표적인 방법은 다음과 같습니다.

- **용량을 미리 예약합니다.** `Vec::with_capacity(n)`, `String::with_capacity(bytes)` 로 재할당을 없앱니다.
- **`format!` 대신 `write!` 를 씁니다.** 기존 `String` 에 직접 쓰면 임시 문자열을 만들지 않습니다.
- **`clone()` 을 의심합니다.** `Vec<String>` 의 clone 은 문자열마다 할당합니다. 정말 필요한 소유인지, `&str` 로 빌릴 수 있는지 확인합니다.
- **`Cow<'a, str>` 를 씁니다.** 대부분 빌리고 일부만 바꿀 때 복사를 미룹니다.
- **작은 컬렉션은 스택 배열로.** 원소 수가 고정적이고 작다면 `[T; N]` 이 힙보다 낫습니다. `SmallVec` 같은 크레이트도 있지만, 이 샌드박스에는 없습니다.

```rust
use std::fmt::Write;

let mut out = String::with_capacity(rows.len() * 32);
for row in rows {
    write!(&mut out, "{},{}\n", row.sku, row.qty).unwrap();
}
```

`String::with_capacity` 는 한 번 할당하고, `write!` 는 용량이 충분한 동안 재할당하지 않습니다. 행 수와 최대 길이를 곱해 여유 있게 잡는 것이 핵심입니다. 너무 크게 잡으면 메모리를 낭비하므로, 실제 분포를 보고 결정합니다.

> [!TIP]
> 할당 횟수는 타이밍보다 안정적인 지표입니다. "2배 빨라졌다"는 기기와 부하에 따라 흔들리지만, "할당이 1,010회에서 1회로 줄었다"는 재현 가능한 사실입니다. 최적화 전후를 비교할 때 할당 예산을 함께 두세요.

## 핵심 개념 3: 데이터 레이아웃과 캐시

CPU 는 메모리를 바이트 단위로 읽지 않고 64바이트 안팎의 **캐시 라인** 단위로 읽습니다. 순차 접근은 캐시 라인을 꽉 채워 쓰지만, 띄엄띄엄 접근하면 한 번 읽고 한 바이트만 쓰는 일이 생깁니다.

```rust
// AoS(Array of Structs): 필드가 한 구조체에 모여 있습니다.
struct Order {
    id: u64,
    status: u8,
    amount: u64,
    note: String,
}

// SoA(Struct of Arrays): 자주 함께 쓰는 필드끼리 모읍니다.
struct Orders {
    ids: Vec<u64>,
    statuses: Vec<u8>,
    amounts: Vec<u64>,
    notes: Vec<String>,
}
```

모든 주문의 금액 합계만 필요하다면 AoS 는 `id`, `status`, `note` 까지 같은 캐시 라인에 끌어옵니다. SoA 는 `amounts` 만 순차 접근해 캐시 효율이 좋습니다. 반대로 한 주문의 모든 필드를 함께 다룬다면 AoS 가 낫습니다. **접근 패턴이 레이아웃을 결정합니다.**

`Vec<Option<T>>` 나 `Vec<Box<T>>` 도 생각해 볼 지점입니다. `Option<T>` 는 `T` 에 따라 크기가 늘고, `Box<T>` 는 값마다 간접 참조가 생깁니다. 자주 순회한다면 `Vec<T>` 와 별도의 `Vec<bool>` 플래그가 더 빠를 수 있습니다.

```rust
fn sum_amounts_soa(amounts: &[u64]) -> u64 {
    amounts.iter().sum()
}

fn sum_amounts_aos(orders: &[Order]) -> u64 {
    orders.iter().map(|order| order.amount).sum()
}
```

두 함수의 연산 수는 같지만, AoS 는 구조체 크기만큼 더 많은 캐시 라인을 읽습니다. `Order` 가 48바이트라면 8개 주문마다 6개의 캐시 라인이 필요합니다. SoA 는 64바이트에 8개의 금액이 들어갑니다.

> [!WARNING]
> 레이아웃을 바꾸면 API 와 직렬화 형식이 함께 바뀔 수 있습니다. 성능을 위해 내부 표현을 바꾸되, 외부 계약은 변환 계층으로 유지하세요. 또 컴파일러의 자동 벡터화는 정렬·별칭·분기 가능성에 민감하므로, 이론적 이득이 항상 실측으로 이어지지는 않습니다.

## 핵심 개념 4: 빌드 옵션 — LTO, codegen-units, PGO

같은 코드라도 빌드 설정에 따라 성능이 크게 달라집니다.

| 옵션 | 의미 | 효과 | 비용 |
|---|---|---|---|
| `opt-level = 3` | 공격적 최적화 | 인라인·벡터화 증가 | 컴파일 시간, 코드 크기 |
| `lto = "thin"` | 크레이트 간 얇은 LTO | 인라인 기회 증가 | 링크 시간 소폭 증가 |
| `lto = "fat"` | 전체 LTO | 최대 최적화 | 링크 시간 크게 증가 |
| `codegen-units = 1` | 단일 코드 생성 단위 | 최적화 품질 향상 | 병렬 컴파일 감소 |
| `panic = "abort"` | 패닉 시 종료 | 코드 크기 감소 | `catch_unwind` 불가 |
| `strip = true` | 심볼 제거 | 바이너리 축소 | 프로파일링 곤란 |

`Cargo.toml` 의 릴리스 프로파일은 다음과 같이 조정합니다.

```toml
[profile.release]
opt-level = 3
lto = "thin"
codegen-units = 1
panic = "abort"
strip = "symbols"
```

모든 옵션을 한꺼번에 켜면 무엇이 효과 있었는지 알 수 없습니다. 하나씩 바꾸고 같은 벤치마크로 비교하세요. 특히 `panic = "abort"` 는 라이브러리 사용자의 `catch_unwind` 에 영향을 주므로, 바이너리 크레이트에만 적용합니다.

**PGO(Profile-Guided Optimization)** 는 실제 실행 프로파일을 이용해 분기 배치와 인라인을 결정합니다. 절차는 대략 다음과 같습니다.

```bash
# 1) 계측 빌드
RUSTFLAGS="-Cprofile-generate=/tmp/pgo-data" cargo build --release
./target/release/app < workload.txt

# 2) 프로파일 병합 (llvm-profdata 는 llvm-tools-preview 컴포넌트에 포함)
#    rustup component add llvm-tools-preview
llvm-profdata merge -o /tmp/pgo-data/merged.profdata /tmp/pgo-data

# 3) 프로파일 사용 빌드
RUSTFLAGS="-Cprofile-use=/tmp/pgo-data/merged.profdata" cargo build --release
```

PGO 는 워크로드가 대표적일 때 효과가 큽니다. 편향된 입력으로 학습하면 다른 입력에서 성능이 나빠질 수 있습니다. 배포 파이프라인에 넣기 전에 여러 시나리오로 검증하세요.

**`target-cpu`** 는 CPU 기능(AVX2, AVX-512 등)을 사용할지 결정합니다.

```bash
RUSTFLAGS="-C target-cpu=native" cargo build --release
```

배포 바이너리에 `native` 를 쓰면 빌드한 CPU 에서만 동작할 수 있습니다. 서버 플릿이 균일하지 않다면 `x86-64-v3` 처럼 명시적인 마이크로아키텍처 수준을 지정하는 편이 안전합니다. 이 샌드박스는 `target-cpu` 를 바꾸지 않으므로, 예제의 SIMD 비교는 자동 벡터화 가능성만 보여 줍니다.

## 핵심 개념 5: SIMD 와 자동 벡터화

SIMD(Single Instruction, Multiple Data)는 한 명령으로 여러 값을 동시에 처리합니다. Rust 에서 가장 쉬운 방법은 **자동 벡터화**입니다. 컴파일러가 루프를 보고 SIMD 명령으로 바꿉니다.

자동 벡터화가 잘 되는 조건은 다음과 같습니다.

- 반복 횟수를 알 수 있고, 경계 검사가 루프 밖으로 나갈 수 있어야 합니다.
- 데이터가 연속되어 있어야 합니다(`Vec`, 슬라이스).
- 반복 간 의존성이 없어야 합니다(누적 합은 허용, 순서가 중요한 연산은 어려움).
- 분기가 적어야 합니다.

```rust
fn sum_sq(data: &[u64]) -> u64 {
    let mut chunks = data.chunks_exact(4);
    let aligned = chunks
        .by_ref()
        .map(|chunk| {
            chunk[0].wrapping_mul(chunk[0])
                + chunk[1].wrapping_mul(chunk[1])
                + chunk[2].wrapping_mul(chunk[2])
                + chunk[3].wrapping_mul(chunk[3])
        })
        .fold(0u64, u64::wrapping_add);
    // 4의 배수가 아닌 꼬리는 remainder 로 따로 처리합니다.
    aligned
        + chunks
            .remainder()
            .iter()
            .map(|value| value.wrapping_mul(*value))
            .fold(0u64, u64::wrapping_add)
}
```

`chunks_exact(4)` 는 길이가 4의 배수인 부분을 잘라 내고, 남은 부분은 `remainder()` 로 처리합니다. 고정 크기 청크는 컴파일러가 SIMD 로 바꾸기 쉽습니다. 다만 실제 벡터화 여부는 target CPU, 최적화 수준, 별칭 분석 결과에 따라 달라집니다. **어셈블리를 확인하거나 측정으로 검증해야 합니다.**

```bash
# 벡터화 결과를 확인하는 방법
cargo rustc --release -- --emit asm
grep -E "pxor|paddq|vpmuludq|ymm" target/release/deps/*.s
```

이식성 있는 SIMD API(`std::simd`)는 stable 채널에서의 안정화 여부를 버전별로 확인해야 합니다. 안정화되지 않았다면 `wide`, `bytemuck` 같은 크레이트나 플랫폼 내장 함수(`std::arch`)를 사용합니다. `std::arch` 는 `unsafe` 이고 CPU 기능 검사(`is_x86_feature_detected!`)가 필요합니다.

▶ 오른쪽 IDE의 `examples/01_allocation_count.rs` 를 실행해 보세요. 같은 결과를 만드는 두 구현의 할당 횟수가 1,010회와 1회로 갈리는 것을 볼 수 있습니다.

▶ `examples/02_bench_methodology.rs` 에서는 선형 탐색·이진 탐색·해시 조회를 같은 데이터로 비교하며 워밍업, 반복, 중앙값, `black_box` 를 사용합니다.

▶ `examples/03_simd_friendly.rs` 에서는 인덱스 루프, `chunks_exact`, `fold` 세 가지 모양의 합계 루프를 비교합니다. 측정값은 기기마다 다릅니다.

## 실무에서는

- **프로덕션 프로파일링은 샘플링으로.** 상시 프로파일러는 1~5% 수준의 오버헤드를 목표로 하고, 요청 경로에 계측 코드를 넣지 않습니다. 필요할 때만 켜는 기능 플래그를 두세요.
- **p50 과 p99 를 함께 봅니다.** 평균만 보면 꼬리 지연을 놓칩니다. 히스토그램(예: HdrHistogram 방식)으로 분포를 기록하세요.
- **할당 예산을 테스트에 넣습니다.** 이번 강의의 실습처럼 "렌더링은 1회 이하"를 자동 검증하면, 나중에 누군가 `format!` 을 추가했을 때 CI 가 잡아냅니다.
- **콜드 패스를 최적화하지 않습니다.** 시작 시 한 번 실행되는 코드, 오류 경로, 관리자 전용 기능은 최적화 우선순위가 낮습니다. 핫패스에 집중하세요.
- **벤치마크를 CI 에 넣습니다.** 절대 시간 대신 기준선 대비 회귀율을 봅니다. 노이즈가 큰 환경에서는 여러 번 실행해 중앙값을 비교하고, 임계값을 여유 있게 잡습니다.
- **최적화 전후를 커밋으로 분리합니다.** 기능 변경과 성능 변경이 섞이면 회귀 원인을 찾기 어렵습니다. 벤치마크 결과를 PR 설명에 남기세요.
- **의존성의 비용도 측정합니다.** 정규식 하나, 직렬화 라이브러리 하나가 핫패스에 들어오면 큰 비용이 될 수 있습니다. 기능 플래그로 경량 경로를 제공하세요.
- **`unsafe` 최적화는 마지막 수단입니다.** `get_unchecked` 로 경계 검사를 없애는 최적화는 안전성 검토와 벤치마크를 동반해야 합니다. 안전한 코드로 충분한지 먼저 확인하세요.

> [!CAUTION]
> "최적화"라는 이름으로 가독성을 크게 해친 코드는 유지보수 비용으로 돌아옵니다. 병목이 확인된 좁은 구간에만 적용하고, 왜 그렇게 했는지 주석과 벤치마크 링크를 남기세요.

## 정리

- 성능 문제는 처리량과 지연으로 나누어 정의하고, p50·p99 같은 분포 지표를 함께 봅니다.
- 샘플링 프로파일러(`perf`)와 플레임그래프로 넓은 리프 함수를 찾습니다. 릴리스 빌드와 심볼을 준비합니다.
- 할당 횟수는 안정적인 지표입니다. `with_capacity`, `write!`, `Cow`, 레이아웃 개선으로 줄입니다.
- 캐시 라인과 접근 패턴이 성능을 좌우합니다. AoS 와 SoA 는 사용 방식에 따라 선택합니다.
- LTO, `codegen-units`, PGO, `target-cpu` 는 효과와 부작용이 모두 있습니다. 하나씩 바꾸고 측정합니다.
- SIMD 는 자동 벡터화가 기본이고, 보장되지 않습니다. 어셈블리와 측정으로 확인합니다.
- 최적화는 측정 → 가설 → 변경 → 재측정의 반복이며, 병목이 확인된 곳에만 적용합니다.

## 다음 강의 예고

다음 강의 [다른 세계와 만나기](/courses/rust/08-advanced/04-wasm-embedded-interop)에서는 Rust 코드를 WebAssembly 로 빌드해 브라우저에서 실행하고, `no_std` 임베디드 환경의 제약을 살펴보며, PyO3·napi 같은 바인딩으로 Python·Node 생태계와 연결하는 방법을 다룹니다. 이번 강의에서 배운 성능 측정이 WASM 크기·시작 시간·경계 비용을 판단하는 데 어떻게 쓰이는지도 확인합니다.

## 더 읽을거리

- [The Rust Performance Book](https://nnethercote.github.io/perf-book/)
- [perf wiki — Linux profiling with performance counters](https://perf.wiki.kernel.org/index.php/Main_Page)
- [Brendan Gregg — Flame Graphs](https://www.brendangregg.com/flamegraphs.html)
- [Criterion.rs — statistics-driven benchmarking](https://bheisler.github.io/criterion.rs/book/)
- [rustc book — Profile-guided optimization](https://doc.rust-lang.org/rustc/profile-guided-optimization.html)
- [Cargo book — Profiles](https://doc.rust-lang.org/cargo/reference/profiles.html)
- [Rust SIMD performance guide (std::arch)](https://doc.rust-lang.org/core/arch/index.html)
