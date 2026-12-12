# Rust 코스 — 기초 문법부터 현업 Rust 엔지니어까지

- **course slug**: `rust` · **런타임**: stable Rust (2024 edition), cargo, 사전 빌드된 크레이트 세트 · **IDE**: 있음
- **대상**: 다른 언어 경험이 조금 있거나 없는 사람. 끝나면 소유권 모델을 체화하고 async 서비스·CLI를 만들어 배포할 수 있는 수준.
- **설계 원칙**: 컴파일러 오류를 읽는 법을 처음부터 훈련한다(일부러 틀린 코드 → 오류 해석 → 수정). 소유권·라이프타임·트레이트를 가장 깊게. 과제는 `fn main()` 안의 `assert!` 또는 `#[test]` 로 자동 채점.
- **사용 가능 크레이트**: `backend/sandbox/rust/Cargo.toml` 참조 (tokio, serde, serde_json, anyhow, thiserror, rayon, clap, axum, tower, reqwest 없음(네트워크 차단), rusqlite, tracing, rand, regex, chrono, itertools, futures, crossbeam, parking_lot, dashmap, bytes 등)
- **레슨 수**: 45

## 01-getting-started — 시작하기
- `01-why-rust-cargo` 왜 Rust인가, cargo 첫걸음 — 메모리 안전성과 성능, 툴체인(rustup·cargo·clippy·rustfmt), hello world, 에디션
- `02-variables-types` 변수와 타입 — let/mut, 섀도잉, 스칼라·튜플·배열, 타입 추론, 정수 오버플로
- `03-functions-control-flow` 함수와 제어 흐름 — 표현식 지향, if/loop/while/for, 범위, 블록 값
- `04-ownership-first-look` 소유권 첫 만남 — 스택과 힙, String, move, 왜 이런 규칙인가

## 02-ownership — 소유권 시스템
- `01-move-copy-clone` Move·Copy·Clone — 소유권 이전, Copy 타입, clone 비용, 함수 인자와 반환
- `02-references-borrowing` 참조와 빌림 — &T와 &mut T, 빌림 규칙, 댕글링 방지, NLL
- `03-slices-strings` 슬라이스와 문자열 — &str vs String, &[T], UTF-8, 문자열 API
- `04-lifetimes-basics` 라이프타임 기초 — 왜 필요한가, 애너테이션 읽기, 함수 시그니처
- `05-lifetimes-advanced` 라이프타임 심화 — 생략 규칙, 구조체의 라이프타임, 'static, 흔한 오류와 해결 전략

## 03-types — 타입 만들기
- `01-structs-methods` 구조체와 메서드 — struct, impl, 연관 함수, 튜플 구조체, derive
- `02-enums-pattern-matching` 열거형과 패턴 매칭 — 데이터를 담는 enum, match, if let·let else, 패턴 문법
- `03-option-result` Option과 Result — null 없는 설계, 콤비네이터(map/and_then/ok_or), unwrap을 피하는 법
- `04-error-handling` 에러 처리 — ? 연산자, From 변환, thiserror(라이브러리)·anyhow(애플리케이션), panic 정책
- `05-modules-crates` 모듈과 크레이트 — mod/use/pub, 파일 구조, 가시성, Cargo.toml·의존성·feature

## 04-abstraction — 추상화
- `01-generics` 제네릭 — 제네릭 함수·타입, 단형화, 트레이트 바운드, where 절
- `02-traits` 트레이트 — 정의·구현, 기본 메서드, 연관 타입, 고아 규칙, impl Trait
- `03-trait-objects` 트레이트 객체 — dyn Trait, vtable, 객체 안전성, 정적 vs 동적 디스패치
- `04-std-traits` 표준 트레이트 — Debug/Display, From/Into/TryFrom, AsRef/Borrow, Default, PartialEq/Ord/Hash, Deref/Drop
- `05-closures` 클로저 — 캡처 방식, Fn/FnMut/FnOnce, move, 클로저 반환, 함수 포인터
- `06-iterators` 이터레이터 — Iterator 트레이트, 어댑터·소비자, 지연 평가, 직접 구현, 성능

## 05-collections-memory — 컬렉션과 메모리
- `01-collections` 컬렉션 — Vec/VecDeque/HashMap/BTreeMap/HashSet, entry API, 용량과 재할당
- `02-smart-pointers` 스마트 포인터 — Box, Rc/Weak, Arc, 재귀 자료구조, 순환 참조
- `03-interior-mutability` 내부 가변성 — Cell/RefCell, Mutex/RwLock, OnceLock/LazyLock, 패턴과 대가
- `04-memory-layout-performance` 메모리 레이아웃과 성능 — 크기·정렬, 제로 코스트 추상화, 할당 줄이기, Cow, 벤치마크
- `05-unsafe-ffi` unsafe와 FFI — unsafe의 다섯 가지 능력, 불변식, 원시 포인터, extern "C", 안전한 추상화로 감싸기, Miri

## 06-concurrency — 동시성
- `01-threads-send-sync` 스레드와 Send/Sync — spawn/join, scoped threads, 컴파일 타임 데이터 레이스 방지
- `02-channels-shared-state` 채널과 공유 상태 — mpsc, Arc<Mutex<T>>, 원자 타입, 데드락, crossbeam
- `03-rayon` rayon 데이터 병렬성 — par_iter, 워크 스틸링, 언제 빨라지고 언제 느려지나
- `04-async-fundamentals` async/await 원리 — Future 트레이트, poll, 상태 기계, 런타임이 필요한 이유
- `05-tokio` tokio 실전 — spawn/JoinSet, select!, 채널(mpsc/oneshot/broadcast/watch), 타임아웃, 취소 안전성, 블로킹 작업

## 07-ecosystem — 생태계와 실무
- `01-testing-docs` 테스트와 문서 — 단위/통합/문서 테스트, 프로퍼티 테스트 개요, rustdoc
- `02-serde` serde — Serialize/Deserialize, 속성, enum 표현, 커스텀 (역)직렬화
- `03-cli-clap` CLI 만들기 — clap derive, 서브커맨드, 종료 코드, 표준 입출력, 사용자 친화적 오류
- `04-web-axum` 웹 서비스: axum — 라우터, 추출자, 상태, 에러 응답, tower 미들웨어, 테스트(oneshot)
- `05-database` 데이터베이스 — rusqlite 실습, sqlx(컴파일 타임 검증)·SeaORM·Diesel 비교, 커넥션 풀, 마이그레이션
- `06-observability` 로깅과 관측 — tracing·span, 구조화 로그, 메트릭, OpenTelemetry 개요
- `07-macros` 매크로 — macro_rules!, 위생, 절차적 매크로(derive·attribute)의 구조와 읽는 법
- `08-workspaces-release` 워크스페이스와 릴리스 — 워크스페이스, feature 플래그, 릴리스 프로파일, 크로스 컴파일, CI, crates.io 게시

## 08-advanced — 고급 주제
- `01-advanced-traits-typestate` 고급 트레이트와 타입 상태 — 연관 상수, GAT, PhantomData, 타입 상태·뉴타입·빌더 패턴, 봉인 트레이트
- `02-pin-async-internals` Pin과 async 내부 — 자기 참조, Pin/Unpin, Stream, async trait·async closure, 직접 만드는 미니 실행기
- `03-performance-profiling` 성능 엔지니어링 — 프로파일링(perf·flamegraph), 할당 추적, 인라인·LTO·PGO, SIMD 개요
- `04-wasm-embedded-interop` 다른 세계와 만나기 — WebAssembly, 임베디드(no_std), Python(PyO3)·Node(napi) 바인딩

## 09-capstone-trends — 캡스톤과 최신 트렌드
- `01-capstone-cli` 캡스톤 1: 로그 분석 CLI — 파싱·이터레이터·rayon·serde·에러 처리를 하나로
- `02-capstone-async-service` 캡스톤 2: 비동기 키-값 서비스 — tokio·axum·공유 상태·영속화·테스트
- `03-rust-trends` Rust 최신 트렌드 — 2024 에디션 이후의 언어 변화, async 생태계 현황, 리눅스 커널·클라우드·AI 인프라에서의 Rust, 채용 시장
