# TypeScript 코스 — 기초 문법부터 현업 TypeScript 엔지니어까지

- **course slug**: `typescript` · **런타임**: Node 22 + TypeScript 7(`tsc --noEmit` 타입 검사) + tsx 실행 · **IDE**: 있음
- **대상**: 입문자 ~ 주니어. JavaScript를 몰라도 시작할 수 있다. 끝나면 타입 시스템을 깊이 이해하고 Node 백엔드와 React 프론트엔드를 타입 안전하게 만드는 수준.
- **설계 원칙**: JS 런타임 동작과 TS 타입 시스템을 분리해 가르친다. 타입 레벨 과제는 "타입 검사를 통과해야 정답"인 형태(`Expect<Equal<…>>`)로 채점, 런타임 과제는 `node:assert`.
- **사용 가능 패키지**: `backend/sandbox/node/package.json` 참조 (zod, hono, fastify, react, react-dom, drizzle-orm, @modelcontextprotocol/sdk, @anthropic-ai/sdk 등)
- **레슨 수**: 44

## 01-getting-started — 시작하기
- `01-js-and-ts` JavaScript와 TypeScript — 관계, 실행 방법(Node·브라우저), tsc와 타입 지우기, TypeScript 7(네이티브 컴파일러) 현재
- `02-values-variables` 값과 변수 — let/const, 원시 타입, 동등 비교(===), 템플릿 문자열, null과 undefined
- `03-functions` 함수 — 선언·화살표, 매개변수(선택·기본·나머지), 반환 타입, 함수 타입
- `04-objects-arrays` 객체와 배열 — 리터럴, 구조 분해, 스프레드, 배열 메서드(map/filter/reduce), 불변 업데이트

## 02-javascript-core — JavaScript 핵심
- `01-scope-closures-this` 스코프·클로저·this — 렉시컬 스코프, 호이스팅/TDZ, this 바인딩 규칙
- `02-prototypes-classes` 프로토타입과 클래스 — 프로토타입 체인, class 문법, private(#)·static, 상속
- `03-iterators-collections` 이터레이터와 컬렉션 — 이터러블 프로토콜, 제너레이터, Map/Set/WeakMap, 이터레이터 헬퍼
- `04-event-loop-promises` 이벤트 루프와 Promise — 콜 스택·태스크·마이크로태스크, Promise 상태와 체이닝
- `05-async-await-patterns` async/await와 동시성 패턴 — 에러 처리, Promise.all/allSettled/race/any, 동시성 제한, AbortController
- `06-modules-errors` 모듈과 에러 — ESM vs CommonJS, import/export, Error 서브클래스·cause, using(명시적 자원 관리)

## 03-type-system-basics — 타입 시스템 기초
- `01-inference-annotations` 타입 추론과 애너테이션 — 어디에 타입을 쓰는가, 넓히기(widening), as const
- `02-interfaces-structural` 객체 타입과 구조적 타이핑 — interface vs type, 선택·readonly, 초과 프로퍼티 검사, 인덱스 시그니처
- `03-unions-narrowing` 유니온과 내로잉 — 리터럴 타입, typeof/in/instanceof, 타입 가드, 단언 함수
- `04-discriminated-unions` 판별 유니온 — 상태 모델링, exhaustive 검사(never), 불가능한 상태를 표현 불가능하게
- `05-generics-basics` 제네릭 기초 — 타입 매개변수, 제약(extends), 기본값, 제네릭 함수·타입·클래스
- `06-any-unknown-never` any·unknown·never와 단언 — 안전한 탈출구, satisfies, non-null 단언, 타입 구멍 찾기

## 04-type-system-advanced — 타입 시스템 심화
- `01-keyof-typeof-indexed` keyof·typeof·인덱스 접근 타입 — 값에서 타입 끌어내기, 룩업 타입
- `02-mapped-types` 매핑된 타입 — 수정자(+/- readonly, ?), 키 리매핑(as), 동형 매핑
- `03-conditional-infer` 조건부 타입과 infer — 분배 법칙, infer 패턴, 재귀 조건부 타입
- `04-template-literal-types` 템플릿 리터럴 타입 — 문자열 조작 타입, 라우트·이벤트 이름 타이핑
- `05-utility-types` 유틸리티 타입 직접 구현 — Partial/Pick/Omit/Record/ReturnType/Awaited/NoInfer 를 손으로
- `06-type-level-programming` 타입 레벨 프로그래밍과 한계 — 변성(variance), 타입 성능, 과한 타입을 피하는 판단

## 05-practical-typescript — 실무 TypeScript
- `01-tsconfig` tsconfig와 strict — 핵심 옵션, 모듈 해석(node16/bundler), erasableSyntaxOnly·isolatedModules, 프로젝트 레퍼런스
- `02-runtime-validation` 런타임 검증 — 경계에서의 타입(zod), 스키마에서 타입 추론, 환경 변수·API 응답 검증
- `03-error-handling-branded` 에러 처리와 브랜드 타입 — Result 패턴, 예외 vs 값, 브랜드/명목 타입, 도메인 모델링
- `04-classes-decorators-di` 클래스 실무 — 접근 제한자, 추상 클래스, 표준 데코레이터, 의존성 주입
- `05-declaration-files` 선언 파일 — .d.ts, 모듈 보강, 전역 선언, 타입 없는 라이브러리 다루기

## 06-node-backend — Node 백엔드
- `01-node-runtime` Node 런타임 — 내장 모듈(fs·path·events), 스트림·백프레셔, 프로세스·시그널, Node의 TS 직접 실행
- `02-http-server` HTTP 서버 — Hono/Fastify, 라우팅·미들웨어, 검증, 에러 처리
- `03-database` 데이터베이스 — node:sqlite 실습, Drizzle/Prisma/Kysely 비교, 마이그레이션, 타입 안전 쿼리
- `04-testing` 테스트 — node:test·vitest, 목·스파이, 타입 테스트, 통합 테스트
- `05-performance-workers` 성능과 워커 — 이벤트 루프 블로킹, worker_threads, 프로파일링, 메모리 누수

## 07-frontend — 프론트엔드
- `01-browser-dom` 브라우저와 DOM — 렌더링 파이프라인, 이벤트, fetch, 웹 표준 API 타입
- `02-react-typescript` React + TypeScript — 컴포넌트·props 타이핑, hooks(useState/useEffect/useReducer/useRef), 이벤트 타입, 서버 렌더링으로 실습
- `03-state-data-fetching` 상태 관리와 데이터 패칭 — 서버 상태 vs 클라이언트 상태, TanStack Query, Zustand, 캐시 무효화
- `04-nextjs` Next.js App Router — 서버 컴포넌트, 서버 액션/함수, 캐싱, 라우팅, 스트리밍
- `05-forms-accessibility` 폼·검증·접근성 — 제어/비제어, 스키마 검증 공유, ARIA 기본

## 08-tooling-architecture — 툴링과 아키텍처
- `01-package-managers-monorepo` 패키지 매니저와 모노레포 — npm/pnpm/bun, 락파일, 워크스페이스, Turborepo
- `02-bundlers-build` 번들러와 빌드 — Vite(Rolldown)·esbuild·tsdown, 트리 셰이킹, 소스맵, ESM/CJS 이중 배포
- `03-lint-format` 린트와 포맷 — ESLint(typescript-eslint)·Biome·Oxlint, 타입 인지 린트, CI
- `04-library-api-design` 라이브러리 설계 — 공개 API 타이핑, exports 맵, 버전 관리, 문서화

## 09-capstone-trends — 캡스톤과 최신 트렌드
- `01-capstone-typesafe-api` 캡스톤 1: 끝에서 끝까지 타입 안전한 API — zod 스키마 → Hono 서버 → 타입 추론 클라이언트 → 테스트
- `02-capstone-mcp-tool` 캡스톤 2: TypeScript로 MCP 서버 만들기 — 도구 정의, 스키마 검증, 에이전트가 쓰는 도구 설계
- `03-typescript-trends` TypeScript 최신 트렌드 — TS 7 네이티브 컴파일러, 타입 지우기 실행(Node·Deno·Bun), 최신 ECMAScript, AI SDK·에이전트 프레임워크, 생태계 방향
