# FDE 콘텐츠 집필 에이전트 브리프

이 문서는 Programming Hub 의 FDE 코스 남은 모듈을 집필하는 에이전트가 따른다.

## 먼저 읽을 것

- `docs/AUTHORING.md` — 모든 강의 작성 규칙
- `docs/curriculum/fde.md` — 담당 모듈의 레슨 목록과 slug
- 기존 고품질 예시
  - `frontend/content/courses/fde/05-web-api-integration/02-auth/`
  - `frontend/content/courses/fde/05-web-api-integration/03-fastapi-service/`
  - `frontend/content/courses/fde/04-data-sql/01-relational-select/`
  - `frontend/content/courses/fde/04-data-sql/06-messy-data/`

## 작업 범위

- 배정받은 모듈 디렉터리 안의 파일만 만든다. 다른 모듈·플랫폼 코드·패키지 파일은 건드리지 않는다.
- `git commit`, `git push`를 하지 않는다. 파일 작성과 검증만 한다.
- 모듈 폴더와 레슨 slug는 `docs/curriculum/fde.md`에 적힌 것을 그대로 쓴다.
- `_module.json`이 없으면 만든다. `{"title": "...", "description": "한두 문장", "icon": "lucide-kebab-name"}`.
- 코딩 레슨은 `examples/`, `exercise.<ext>`, `solution.<ext>`, 선택 `check.py`를 만든다. 이론 레슨은 `lesson.md`와 `quiz.json`만 만든다.

## lesson.md

- 프런트매터: `title`, `summary`, `duration`(40~70), `level`(입문/초급/중급/고급/전문가), `tags`, `requiresKey: false`, `objectives` 5개(문자열).
- 본문 9,000~16,000자(한글 기준). `~합니다`체. 과장·이모지 금지.
- 구성: `## 왜 필요한가요?` → 핵심 개념 4~7개 → `## 실무에서는` → `## 정리` → `## 다음 강의 예고` → `## 더 읽을거리`.
- 표·코드 블록(언어 표시)·Mermaid 1~3개. Mermaid는 실제 파서로 검증한다.
- 수식은 필요할 때만 `$$...$$`. 이미지·HTML 금지.
- 버전·수치·최신 사실은 확인 가능한 것만 단정한다. 확인하지 못한 수치는 "가정" 또는 "예시"로 표시한다.
- 예제로 보내는 문장: `▶ 오른쪽 IDE의 examples/01_xxx.py 를 실행해 보세요.`

## quiz.json

- 배열. 각 항목 `{q, options(4개), answer(0~3), explain}`.
- 코딩 레슨 5문항, 이론 레슨 6~8문항.
- 암기보다 이해·적용. 정답 위치를 한쪽으로 몰지 않는다.

## 실행 파일

- `examples/NN_name.*` 2~3개. 그대로 실행하면 종료 코드 0, 20초 이내.
- `exercise.*`: 그대로 실행하면 실패해야 한다. 문법 오류가 아니라 채점 assert/check.py 에서 실패해야 한다.
- `solution.*`: 실행하면 종료 코드 0, 마지막에 `✅ 모든 테스트 통과!` 출력.
- 자가 채점 assert 메시지는 학습자가 무엇을 고쳐야 하는지 한국어로 알려 준다.
- 외부 네트워크 없음. `127.0.0.1` 로컬 서버, `httpx.MockTransport`, `TestClient` 등은 사용 가능.
- LLM·임베딩이 필요하면 `backend/sandbox/python/hublab`의 `llm`·`embed`를 쓰고, 모든 예제가 Mock 모드에서 통과해야 한다.
- 바이너리 파일(PDF·xlsx·이미지)을 강의 폴더에 두지 않는다. 필요하면 코드에서 생성한다.
- 설치되지 않은 라이브러리를 새로 추가하지 않는다. `backend/pyproject.toml`, `backend/sandbox/node/package.json`, `backend/sandbox/rust/Cargo.toml`을 확인한다.
- 시간·스레드 타이밍에 의존하는 assert는 피하고, 결과 값·호출 횟수·순서를 검증한다.
- SQLite에서 `BEGIN`/`COMMIT`을 쓰는 예제는 `sqlrun.py`가 자동 커밋 모드로 동작한다.

## 검증 (필수)

```bash
cd /home/louisjeon/dev/programming-hub/backend
TMPDIR=$HOME/.cache/tmp-hub uv run python scripts/check_content.py fde/<module> -v
```

- `0 failures`가 나올 때까지 고친다.
- Mermaid를 썼다면:

```bash
cd /home/louisjeon/dev/programming-hub/frontend
node scripts/check-mermaid.mjs fde/<module>
```

- `0 오류`여야 한다.
- 본문 글자 수와 프런트매터 타입(objectives가 문자열 배열인지)을 확인한다.
- 검증은 한 번에 하나씩 실행한다(메모리 제약).

## 보고

완료 후 다음을 보고한다.

- 만든 파일 목록
- `check_content.py` 결과 요약 (레슨 수, checks, failures)
- `check-mermaid.mjs` 결과
- 미완성·확인 필요 항목
