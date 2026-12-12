# 강의 작성 규칙 (AUTHORING)

Programming Hub 의 모든 강의는 이 규칙을 따른다. 커리큘럼은 `docs/curriculum/<course>.md` 에 있다.

## 1. 위치와 구조

```
frontend/content/courses/<course>/
  course.json                      ← 건드리지 않는다 (플랫폼 담당)
  <NN-module-slug>/
    _module.json                   ← {"title": "...", "description": "한두 문장", "icon": "lucide 아이콘 이름(kebab-case)"}
    <NN-lesson-slug>/
      lesson.md                    ← 본문 (프런트매터 + 마크다운)
      quiz.json                    ← 이해도 체크
      examples/01_xxx.py …         ← 바로 실행해 보는 예제 (IDE 가 있는 강의)
      exercise.<ext>               ← 실습 과제 (TODO 가 남아 있는 상태)
      solution.<ext>               ← 정답
      check.py                     ← (선택) 채점 스크립트
      그 밖의 보조 파일            ← 데이터(csv/json/txt), setup.sql, 모듈 파일 등
```

- 모듈·레슨 폴더 이름(slug)은 커리큘럼 문서에 적힌 것을 **그대로** 쓴다. 다른 강의에서 링크하기 때문이다.
- 강의 링크는 `/courses/<course>/<module>/<lesson>` 형식의 마크다운 링크로 건다. 예: `[asyncio 기초](/courses/python/07-concurrency-parallelism/05-asyncio-basics)`. 커리큘럼 문서에 있는 강의만 링크한다.
- "이론+퀴즈" 강의(CS 코스 전체, FDE 의 일부)는 `lesson.md` 와 `quiz.json` 만 만든다. 실행 파일이 하나도 없으면 화면에 IDE 가 나타나지 않는다.

## 2. lesson.md

```markdown
---
title: "도구(Tool)와 도구 호출"
summary: "두세 문장. 이 강의에서 무엇을 배우고 무엇을 할 수 있게 되는지."
duration: 35            # 분
level: 초급              # 입문 | 초급 | 중급 | 고급 | 전문가
tags: [python, asyncio]
requiresKey: false      # 실제 LLM 응답을 봐야 의미가 큰 강의만 true
objectives:
  - ~할 수 있다 (3~5개, 검증 가능한 행동으로)
---

## 왜 필요한가요?
(현업에서 이 지식이 필요한 장면으로 시작한다)

## 핵심 개념 1: …
…
```

- **분량**: 본문 9,000~16,000자(한글 기준). 얕은 요약이 아니라, 처음 보는 사람이 이 글만 읽고 이해할 수 있어야 한다. 반대로 같은 말을 반복해 늘리지 않는다.
- **구성**: 왜 필요한가 → 핵심 개념들(각각 설명 + 짧은 코드/도표 + 흔한 실수) → 실무에서는(현업 팁, 함정, 판단 기준) → 정리 → 다음 강의 예고. 강의 중간에 `▶ 오른쪽 IDE의 examples/01_xxx.py 를 실행해 보세요.` 처럼 예제로 보내는 문장을 넣는다.
- **쓸 수 있는 마크다운**: GFM(표, 체크리스트), 코드 블록(언어 표시 필수), ` ```mermaid ` 도표, GitHub 알림(`> [!NOTE]`, `[!TIP]`, `[!IMPORTANT]`, `[!WARNING]`, `[!CAUTION]`), **수식(KaTeX)**: 인라인과 블록 모두 `$$…$$` 로 감싼다(블록은 `$$` 를 줄 단독으로). 달러 하나(`$x$`)는 수식으로 인식하지 않는다(셸 프롬프트·가격과 충돌 방지). 이미지·HTML 은 쓰지 않는다. 도표는 mermaid 로 그린다(강의당 1~3개, 개념 이해에 도움이 될 때만).
- **문체**: 한국어 "~합니다"체. 기술 용어는 처음 나올 때 한글(영문) 병기. 과장·감탄·이모지 남발 금지. 독자를 초보자로 대하되 내용은 현업 수준으로.
- **정확성**: 버전·수치·API 이름은 기억에 의존하지 말고 확인한다. 샌드박스에 설치된 라이브러리는 실제로 실행해 확인하고(§5), 그 밖의 최신 사실(릴리스, 트렌드, 도구 현황)은 웹 검색으로 **2026년 12월 기준**을 확인한다. 확인하지 못한 것은 단정하지 않는다. 오늘 날짜는 2026-12-01 이다.
- 참고 스타일 예시(다른 프로젝트의 강의): `/home/louisjeon/dev/agent-lab/frontend/content/learn/02-langchain-core/04-tools-and-tool-calling/` — lesson.md, examples/, exercise.py, solution.py, quiz.json 의 수준과 형식을 먼저 읽어 본다.

## 3. quiz.json

```json
[
  {"q": "질문", "options": ["보기1", "보기2", "보기3", "보기4"], "answer": 2, "explain": "왜 이것이 정답이고 다른 것은 아닌지"}
]
```

- 보기는 정확히 4개, `answer` 는 0부터 시작하는 인덱스. 코드 실습 강의는 5문항, 이론 강의(CS 등)는 6~8문항.
- 단순 암기보다 이해·적용을 묻는다(상황 제시 → 판단). 정답 위치가 한쪽으로 쏠리지 않게 한다. 오답도 그럴듯해야 한다.

## 4. 예제·과제 파일

| 파일 | 규칙 |
|---|---|
| `examples/NN_name.<ext>` | 2~3개. 그대로 실행하면 **종료 코드 0** 이고, 출력만 봐도 배울 것이 있게 한다. 주석은 한국어. 20초 안에 끝나야 한다(보통 3초 이내). |
| `exercise.<ext>` | 맨 위 주석에 과제 설명. 채워야 할 곳에 `TODO`. **그대로 실행하면 실패**해야 한다(자가 채점 assert 또는 check.py 가 잡는다). 문법 오류로 실패하게 만들지 말고 "실행은 되지만 검증에서 실패"하게 만든다. |
| `solution.<ext>` | exercise 를 완성한 정답. 실행하면 **종료 코드 0**, 마지막에 `✅ 모든 테스트 통과!` 를 출력한다. |
| `check.py` | (선택) 과제 엔트리 실행 뒤에 같은 폴더에서 `python check.py` 로 실행된다. 종료 코드 0 이면 통과. |

채점 방식은 둘 중 하나를 고른다.

1. **자가 채점(기본)**: exercise/solution 파일 아래쪽에 `# ---- 자가 채점` 구역을 두고 assert 로 검증한다. assert 메시지는 학습자가 무엇을 고쳐야 하는지 알려 주는 한국어 문장으로 쓴다. exercise 와 solution 의 채점 구역은 동일해야 한다.
2. **check.py**: 출력·생성 파일·SQL 결과를 밖에서 검사해야 할 때. `from hublab.check import stdout, sql_results, read, load_json, load_yaml, load_toml, frontmatter, run, ok, fail` 를 쓸 수 있다. 환경 변수 `HUB_ENTRY` 는 없다 — check.py 는 exercise 와 solution 양쪽에서 똑같이 동작하도록 "작업 디렉터리의 결과물"만 본다(`.hub/stdout.txt`, `.hub/sql_results.json`, 과제가 만든 파일).

**여러 파일·설정 파일 과제**(실행 파일이 아닌 JSON/YAML/Markdown/Dockerfile 등을 작성시키는 경우):

```
exercise/…            ← 학습자가 고칠 파일들 (예: exercise/.claude/settings.json, exercise/Dockerfile)
solution/…            ← 같은 경로의 정답 파일들
check.py              ← exercise/ 아래 파일을 읽어 검증 (필수)
```
검증 도구는 solution/ 을 exercise/ 위에 덮어쓴 뒤 check.py 가 통과하는지, 덮어쓰기 전에는 실패하는지를 확인한다.

## 5. 실행 환경 (샌드박스)

엔트리 파일의 확장자로 실행 방법이 정해진다.

| 확장자 | 실행 | 비고 |
|---|---|---|
| `.py` | `python file.py` (CPython 3.14) | `test_*.py` 는 pytest 로 실행. 첫 줄 근처에 `# hub: free-threaded` 를 쓰면 GIL 없는 3.14t 로 실행(표준 라이브러리만 사용 가능). |
| `.ts` `.tsx` | `tsc --noEmit`(TypeScript 7, strict, lib=ESNext+DOM) 통과 후 `tsx file.ts` | 타입 오류가 있으면 실행하지 않고 실패. `*.test.ts` 는 `node --test`. `// hub: no-typecheck` (타입 검사 생략), `// hub: typecheck-only` (실행 생략). ESM, top-level await 가능. 자체 `tsconfig.json` 을 두면 그것을 쓴다. |
| `.js` `.mjs` | `node file.js` (Node 22) | |
| `.rs` | `rustc --edition 2024` (크레이트 링크) → 실행 | `#[test]` 가 있으면 테스트도 실행. `fn main` 이 없으면 테스트만. `// hub: release` 로 최적화 빌드. 같은 폴더의 다른 `.rs` 는 `mod` 로 쓸 수 있다. |
| `.sh` | `bash file.sh` | git, jq, curl(외부 접속 불가), python, node 사용 가능. sudo·apt·docker 없음. |
| `.sql` | SQLite(메모리)에서 문장별 실행, 결과 표 출력 | 같은 폴더(또는 강의 루트)의 `setup.sql` 을 먼저 적용. `-- hub: duckdb` 로 DuckDB 사용. |

공통 지시어(파일 앞 12줄 안의 주석): `hub: expect-fail` — 일부러 실패하는 예제(오류 메시지를 보여 주려는 경우)에 표시한다. `hub: no-run` — 검증 도구가 실행하지 않는다(읽기 전용 예제).

제약
- **외부 네트워크가 없다.** 127.0.0.1 로 띄우는 로컬 서버·소켓은 된다. 외부 API 가 필요한 내용은 로컬 가짜 서버(예: `http.server`, FastAPI `TestClient`, `httpx.MockTransport`, Hono `app.request()`)로 실습하게 만든다.
- 샌드박스는 사용자 네임스페이스 안에서 **root 로 실행**된다. 권한 000 파일도 읽히므로 '권한 거부'를 재현하는 실습은 만들지 말고 `stat` 으로 권한 값을 검사한다(실행 권한 없음 → 126 은 재현된다).
- 강의 파일은 **텍스트로만** 복사된다. 파일 권한·심볼릭 링크·빈 폴더는 보존되지 않으므로 그런 준비물은 스크립트 안에서 직접 만든다.
- 실행마다 빈 임시 디렉터리에 강의 폴더의 파일 전체가 복사된다. 파일을 만들고 지워도 된다. 실행 간에 상태는 남지 않는다.
- 시간 제한 30초(전체 스텝 합계), 출력 20만 자. 예제는 빠르게: 무거운 학습 루프는 수 초 안에 끝나도록 작게.
- 설치된 것만 쓸 수 있다. Python: `backend/pyproject.toml`, Node: `backend/sandbox/node/package.json`, Rust: `backend/sandbox/rust/Cargo.toml`. **목록에 없는 라이브러리가 꼭 필요하면 쓰지 말고 최종 보고에 적는다**(본문에서 개념·코드 읽기로 다루는 것은 괜찮다. 그런 코드 블록은 실행 예제가 아니라 본문에만 둔다).
- 무작위성은 시드를 고정한다. 시간·스레드 타이밍에 의존하는 assert 는 넉넉한 여유를 두거나 피한다(예: "2배 이상 빠르다" 대신 결과 값·호출 횟수를 검증).

### LLM·임베딩: `hublab`

LLM 이 필요한 강의는 `hublab` 을 쓴다. API 키가 없으면(기본) 결정적 Mock 으로, 키가 있으면 실제 모델로 실행된다. **모든 예제와 과제는 Mock 모드에서 통과해야 한다.**

```python
from hublab import llm, embed

r = llm.chat("질문", system="…", tools=[…], json_schema={…}, mock=…)   # → r.text, r.tool_calls, r.data, r.usage, r.stop_reason
llm.is_mock()                       # Mock 여부
llm.tool_result(call, "결과")        # 도구 결과 메시지 만들기
r.to_message()                      # 응답을 대화 기록에 붙일 assistant 메시지로
for piece in llm.stream("질문"): …  # 스트리밍

vecs = embed.encode(["문서1", "문서2"])            # (n, 384) float32, 정규화. 로컬 다국어 모델(multilingual-e5-small) — 실제 의미 유사도
q = embed.encode("질의", kind="query")
embed.encode(texts, backend="hash")               # 글자 n-gram 해시 임베딩(어휘 겹침만)
```

- 메시지·도구 형식은 Anthropic Messages API 형식이다. 자세한 것은 `backend/sandbox/python/hublab/llm.py` 의 docstring 을 읽는다.
- Mock 의 기본 동작은 규칙 기반 흉내다. **예제의 흐름을 정확히 보여 주려면 `mock=` 으로 응답을 직접 지정한다**(문자열, `{"tool": 이름, "input": {...}}`, `{"data": {...}}`, 리스트, 함수). 채점은 모델의 답 내용이 아니라 **학습자가 짠 코드의 구조·동작**(도구가 실행됐는가, 메시지 순서가 맞는가, 검색 결과가 맞는가)을 검증한다.
- Anthropic/OpenAI SDK 를 직접 다루는 강의(Claude API 등)는 본문과 예제에서 실제 SDK 코드를 보여 주되, 실행 예제는 키가 없을 때 `httpx.MockTransport` 등으로 가짜 응답을 주입하거나 `hublab` 으로 대체해 종료 코드 0 이 되게 한다.
- `tiktoken` 은 o200k_base·cl100k_base 인코딩이 오프라인 캐시에 들어 있어 샌드박스에서 바로 쓸 수 있다.
- 임베딩은 실제 모델이므로 의미 검색 예제가 진짜로 동작한다. 단, 유사도 값 자체를 소수점까지 assert 하지 말고 순위·대소 관계를 검증한다.

## 6. 검증 (필수)

작성한 강의는 반드시 실제 러너로 검증한다.

```bash
cd /home/louisjeon/dev/programming-hub/backend
uv run python scripts/check_content.py <course>/<module>            # 내 담당 모듈만
uv run python scripts/check_content.py <course>/<module>/<lesson> -v # 실패 출력 전체 보기
```

- mermaid 도표를 썼다면 문법도 검사한다: `cd /home/louisjeon/dev/programming-hub/frontend && node scripts/check-mermaid.mjs <course>/<module>` → `0 오류` 여야 한다.
- 모든 줄이 ✅ 이고 `0 failures` 가 나올 때까지 고친다. 다른 사람이 맡은 모듈은 실행하지도 고치지도 않는다.
- `/tmp` 볼륨이 거의 가득 차 있다. 검증 명령 앞에 `TMPDIR=$HOME/.cache/tmp-hub` 를 붙여 실행하고, `/tmp` 에 큰 파일을 만들지 않는다.
- 이 머신은 메모리가 작다(5GB). 검증은 한 번에 한 명령만 돌리고, 전체 코스를 통째로 돌리지 않는다.
- 플랫폼 코드(`backend/app`, `backend/sandbox`, `frontend/src`)는 고치지 않는다. 플랫폼 버그나 부족한 기능을 발견하면 우회하고 최종 보고에 적는다.

## 7. 품질 기준

- 한 강의는 하나의 주제를 끝까지 판다. "A 도 있고 B 도 있다"식 나열 대신, 왜 그런지·언제 쓰는지·어떻게 틀리는지를 쓴다.
- 예제는 장난감이어도 현업 냄새가 나게: 주문·로그·고객 문의·배송 같은 실제 도메인 데이터.
- 과제는 본문에서 배운 것만으로 풀 수 있어야 하고, 15~30분 분량. 채점은 요령으로 통과할 수 없게 여러 입력으로 검증한다.
- 코스 후반(트렌드) 강의는 2026년 12월 기준 최신 상황을 웹에서 확인해 쓴다. 확인한 출처 URL 을 본문 끝 `## 더 읽을거리` 에 링크한다.
