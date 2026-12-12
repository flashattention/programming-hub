# Python 코스 — 기초 문법부터 현업 파이썬 엔지니어까지

- **course slug**: `python` · **런타임**: CPython 3.14 (샌드박스) · **IDE**: 있음
- **대상**: 프로그래밍 입문자 ~ 주니어. 끝나면 동시성·병렬 프로그래밍과 주요 라이브러리를 다루는 현업 파이썬 개발자 수준.
- **설계 원칙**: 문법 → 데이터 모델 → 견고한 코드 → 내부 동작 → 동시성·병렬성(가장 깊게) → 툴링 → 라이브러리(데이터·웹·AI) → 최신 트렌드. 모든 레슨에 실행 예제와 자동 채점 과제.
- **레슨 수**: 62

## 01-getting-started — 시작하기
- `01-hello-python` 파이썬 첫걸음 — 파이썬의 특징과 현재(3.14), 인터프리터 실행 모델, print·주석·REPL
- `02-variables-types` 변수와 기본 타입 — 이름과 객체, int/float/bool/None, 연산자, 타입 변환, 부동소수점 주의점
- `03-strings` 문자열 — 인덱싱·슬라이싱, 메서드, f-string, 유니코드와 bytes
- `04-control-flow` 조건과 반복 — if/elif, for/while, range·enumerate·zip, break/continue/else

## 02-data-structures — 자료구조
- `01-list-tuple` 리스트와 튜플 — 가변/불변, 메서드, 복사의 함정, 튜플 언패킹
- `02-dict-set` 딕셔너리와 집합 — 해시 가능성, 순회, setdefault/get, 집합 연산
- `03-comprehensions` 컴프리헨션과 언패킹 — list/dict/set 컴프리헨션, 제너레이터 표현식, 별표 언패킹
- `04-sorting-slicing` 정렬·슬라이싱·검색 — sorted/key, 안정 정렬, bisect, min/max/any/all
- `05-collections-itertools` collections와 itertools — Counter/defaultdict/deque/namedtuple, chain/groupby/product/batched

## 03-functions-modules — 함수와 모듈
- `01-functions` 함수 — 인자(위치·키워드·기본값·*args/**kwargs), 가변 기본값 함정, docstring
- `02-scope-closures` 스코프와 클로저 — LEGB, nonlocal, 일급 함수, lambda, functools.partial
- `03-decorators` 데코레이터 — 원리, functools.wraps, 인자 있는 데코레이터, 클래스 데코레이터, 실전(재시도·타이머·캐시)
- `04-iterators-generators` 이터레이터와 제너레이터 — 프로토콜, yield, yield from, 지연 평가 파이프라인
- `05-modules-packages` 모듈과 패키지 — import 시스템, `__name__`, 패키지 구조, 상대/절대 import, 순환 import

## 04-oop-data-model — 객체지향과 데이터 모델
- `01-classes` 클래스 기초 — 인스턴스·클래스 속성, 메서드 종류, 캡슐화 관례
- `02-dunder-data-model` 데이터 모델(던더 메서드) — `__repr__/__eq__/__hash__/__len__/__getitem__/__iter__/__call__`, 연산자 오버로딩
- `03-inheritance-protocols` 상속·MRO·ABC·Protocol — super, 다중 상속, 덕 타이핑, 구조적 서브타이핑, 합성 우선
- `04-dataclasses-enum` dataclass·Enum·NamedTuple — field, frozen, slots, kw_only, attrs/pydantic과의 비교
- `05-properties-descriptors` 프로퍼티와 디스크립터 — property, `__getattr__`, 디스크립터 프로토콜, `__slots__`
- `06-metaprogramming` 메타프로그래밍 — `__init_subclass__`, 클래스 데코레이터, 메타클래스, 언제 쓰지 말아야 하는가

## 05-robust-code — 견고한 코드
- `01-exceptions-context` 예외와 컨텍스트 매니저 — 예외 계층, raise from, ExceptionGroup/except*, with·contextlib
- `02-type-hints` 타입 힌트 — 제네릭(PEP 695 문법), Protocol, TypedDict, Literal, overload, mypy/pyright/ty
- `03-files-serialization` 파일과 직렬화 — pathlib, 텍스트/바이너리, json·csv·pickle·tomllib, 인코딩
- `04-testing-pytest` 테스트 — pytest, fixture, parametrize, monkeypatch/mock, 커버리지, 테스트 설계
- `05-logging-debugging-profiling` 로깅·디버깅·프로파일링 — logging 구조, pdb/breakpoint, cProfile, tracemalloc, timeit
- `06-modern-syntax` 최신 문법 — match 문, 왈러스, PEP 695 type 문, 3.12~3.14 변화(t-string, 지연 평가 애너테이션 등)

## 06-internals-performance — 내부 동작과 성능
- `01-cpython-internals` CPython 내부 — 컴파일·바이트코드(dis), 평가 루프, 적응형 인터프리터, JIT
- `02-memory-model` 메모리 모델 — 참조 카운트, 순환 GC, 가변성·별칭, 얕은/깊은 복사, weakref, 인터닝
- `03-gil-free-threading` GIL과 free-threading — GIL이 막는 것과 아닌 것, PEP 703/779, 3.14t 현황, 스레드 안전성
- `04-performance` 성능 최적화 — 측정 먼저, 자료구조 선택, 내장 함수·벡터화, lru_cache, 문자열·루프 비용
- `05-native-extensions` 네이티브 확장 — C API 개요, ctypes/cffi, Cython, Rust(PyO3·maturin), 언제 내려가야 하나

## 07-concurrency-parallelism — 동시성과 병렬성
- `01-concurrency-map` 동시성 지도 — 동시성 vs 병렬성, I/O 바운드 vs CPU 바운드, 선택 기준표
- `02-threading` threading — Thread, 경쟁 조건, Lock/RLock/Event/Condition, queue.Queue, 데몬 스레드
- `03-concurrent-futures` concurrent.futures — ThreadPool/ProcessPool/InterpreterPool Executor, Future, as_completed, map, 예외·취소
- `04-multiprocessing` multiprocessing — Process, start method(spawn/forkserver), Pool, Queue/Pipe, shared_memory, 피클 비용
- `05-asyncio-basics` asyncio 기초 — 코루틴·이벤트 루프·Task, await, gather, 블로킹 호출의 함정
- `06-asyncio-advanced` asyncio 심화 — TaskGroup, 취소와 타임아웃, Semaphore·Queue·Lock, to_thread, 비동기 제너레이터·컨텍스트
- `07-async-patterns` 비동기 패턴 — 생산자-소비자, 레이트 리밋, 재시도·백오프, 구조적 동시성(anyio), 백프레셔, 디버깅
- `08-parallel-future` 서브인터프리터와 free-threaded 실전 — concurrent.interpreters(PEP 734), free-threaded 빌드에서의 병렬, 종합 선택 가이드

## 08-tooling-projects — 프로젝트와 툴링
- `01-uv-packaging` uv와 패키징 — pyproject.toml, 의존성·락파일, 가상환경, 빌드 백엔드, 스크립트 인라인 메타데이터(PEP 723)
- `02-quality-tools` 품질 도구 — ruff(린트·포맷), 타입 체커, pre-commit, CI 구성
- `03-project-structure-cli` 프로젝트 구조·설정·CLI — src 레이아웃, pydantic-settings, argparse/typer, 엔트리 포인트
- `04-distribution` 배포 — wheel·sdist, PyPI 게시, Docker 이미지, 재현 가능한 빌드

## 09-data-libraries — 핵심 라이브러리: 데이터
- `01-numpy` NumPy — ndarray, 브로드캐스팅, 벡터화, 뷰와 복사, dtype
- `02-pandas` pandas — DataFrame, 인덱싱, groupby, merge, 시계열, 흔한 성능 함정
- `03-polars` Polars — 표현식 API, lazy 실행, pandas와 비교
- `04-duckdb-arrow` DuckDB와 Arrow — 프로세스 내 분석 SQL, Parquet, 제로 카피 교환
- `05-pydantic` Pydantic v2 — 모델·검증·직렬화, validator, 설정, 성능
- `06-data-pipeline-project` 미니 프로젝트: 데이터 파이프라인 — 수집·검증·변환·리포트를 하나로

## 10-web-backend-libraries — 핵심 라이브러리: 웹·백엔드
- `01-http-clients` HTTP 클라이언트 — requests/httpx, 세션, 타임아웃, 재시도, 비동기 요청
- `02-fastapi` FastAPI — 라우팅, 검증, 의존성 주입, 미들웨어, 백그라운드 작업, 테스트(TestClient)
- `03-sqlalchemy` SQLAlchemy 2.0 — Core vs ORM, 세션·트랜잭션, 관계, N+1, Alembic 마이그레이션
- `04-async-backend` 비동기 백엔드 구성 요소 — 비동기 DB 드라이버, Redis·캐시, 작업 큐(Celery/arq/Dramatiq), 스케줄링
- `05-scraping-automation` 스크래핑과 자동화 — BeautifulSoup, 파싱 전략, Playwright 개념, 예의 바른 크롤링
- `06-service-design` 테스트 가능한 서비스 설계 — 계층 분리, 의존성 역전, 설정·로깅·오류 처리 표준화

## 11-ai-ml-libraries — 핵심 라이브러리: AI/ML
- `01-scikit-learn` scikit-learn — 추정기 API, 파이프라인, 교차 검증, 지표
- `02-pytorch` PyTorch 기초 — 텐서, autograd, nn.Module, 학습 루프
- `03-llm-sdks` LLM SDK — Anthropic/OpenAI SDK, 스트리밍, 도구 호출, 구조화 출력, 비동기 대량 호출
- `04-data-apps` 데이터 앱과 노트북 — Jupyter/marimo, Streamlit/Gradio, 재현성

## 12-professional-trends — 현업과 최신 트렌드
- `01-design-patterns` 파이썬다운 설계 — 패턴의 파이썬식 표현, 클린 아키텍처, 안티패턴, 코드 리뷰 체크리스트
- `02-capstone` 캡스톤: 비동기 수집 → 파이프라인 → API — 동시성·검증·저장·서빙·테스트를 한 프로젝트로
- `03-python-trends` 2026 파이썬 트렌드 — free-threading 진행 상황, JIT, Rust 기반 툴체인(uv·ruff·ty), 타입 시스템의 진화, 최신 PEP
