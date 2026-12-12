# 상황: orders-api 팀의 개인화

팀은 `.claude/settings.json` 에 기본 모델과 권한 규칙을 두고, 개인 취향은 각자
`~/.claude` 에 두기로 했습니다. 이번 과제에서는 이 저장소에서만 쓰는 개인 설정을
`.claude/settings.local.json` 에 작성합니다.

## 1. 상태줄

`.claude/statusline.py` 를 만들고, 설정에서 다음 명령으로 실행합니다.

```text
python3 "$CLAUDE_PROJECT_DIR/.claude/statusline.py"
```

스크립트는 stdin 으로 상태줄 JSON 을 받아 **정확히 한 줄**을 출력합니다.

```text
<모델> · <폴더> · <브랜치> · ctx <정수>% · $<소수 둘째자리>
```

- 모델: `model.display_name`, 없으면 `Claude`
- 폴더: `workspace.current_dir` 의 마지막 경로 조각, 없으면 `repo`
- 브랜치: `git -C <current_dir> branch --show-current`, 실패하거나 비면 `-`
- 컨텍스트: `context_window.used_percentage` 를 반올림한 정수, 없으면 `0`
- 비용: `cost.total_cost_usd` 를 소수 둘째자리로, 없으면 `0.00`
- 구분자는 가운데 점과 앞뒤 공백(` · `)입니다.
- ANSI 색상 코드는 쓰지 않습니다. 출력은 한 줄이어야 합니다.
- git 호출에는 timeout 을 두고, 실패해도 예외로 죽지 않습니다.

예: `Claude Sonnet 4.5 · orders-api · feat/status · ctx 42% · $0.12`

## 2. 출력 스타일

`.claude/output-styles/concise.md` 를 만듭니다.

- 프런트매터: `name: concise`, `description`(20자 이상, "간결" 포함),
  `keep-coding-instructions: true`
- 본문: 목록 항목 3개 이상, 다음 내용을 포함
  - 첫 문장에 결론을 쓰고 인사말로 시작하지 않는다
  - 목록은 3개 이하로 유지하고, 비교할 때만 표를 쓴다
  - 확인한 사실과 추측을 구분한다

## 3. 설정

`.claude/settings.local.json` 에 다음을 넣습니다.

- `statusLine`: `type` 은 `command`, `command` 는 위의 python3 명령
- `outputStyle`: `concise`

`$schema` 는 `https://json.schemastore.org/claude-code-settings.json` 입니다.

## 채점

`check.py` 가 설정과 스타일 파일을 읽고, 상태줄 스크립트를 세 가지 JSON 으로 실행합니다.

- 전체 필드가 있는 git 저장소
- 대부분의 필드가 빠진 디렉터리
- 빈 객체

출력의 공백·구분자·소수 자리까지 비교합니다.
