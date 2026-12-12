# 상황: orders-api 팀의 플러그인

팀 표준을 저장소마다 복사하던 일을 끝내려 합니다. 하나의 플러그인에 PR 체크리스트 스킬,
읽기 전용 리뷰어 에이전트, push 가드 훅을 묶고, 같은 저장소의 마켓플레이스에 등록합니다.

## 1. 플러그인 매니페스트

`plugins/team-standards/.claude-plugin/plugin.json`

- `name`: `team-standards`
- `version`: `0.1.0`
- `description`: 30자 이상, 무엇을 제공하는지
- `author`: `{"name": "..."}` 객체
- `keywords`: 2개 이상의 문자열 배열

## 2. PR 체크리스트 스킬

`plugins/team-standards/skills/pr-checklist/SKILL.md`

- 프런트매터: `name: pr-checklist`, `description` 30자 이상이며 "PR"과 "체크"를 포함
- 본문: 목록 항목 4개 이상
- 다음 내용을 포함: `테스트`, `보안`, `릴리스 노트`

## 3. 리뷰어 에이전트

`plugins/team-standards/agents/reviewer.md`

- `name: reviewer`
- `description`: 30자 이상, "리뷰" 포함
- `tools: Read, Grep, Glob` — 정확히 세 개, 쓰기 도구 금지
- `model: sonnet` 또는 `inherit`
- 본문 100자 이상, `파일:줄`과 `수정하지` 포함

## 4. push 가드 훅

`plugins/team-standards/hooks/hooks.json`

- `PreToolUse`, matcher `Bash`
- 명령은 `python3 "${CLAUDE_PLUGIN_ROOT}/hooks/guard_push.py"`

`plugins/team-standards/hooks/guard_push.py`

- stdin JSON의 `tool_input.command`를 읽습니다.
- 명령이 `git push`로 시작하고 `--dry-run`이 없으면 `deny` JSON을 출력합니다.
  - `hookSpecificOutput.hookEventName` = `PreToolUse`
  - `permissionDecision` = `deny`
  - `permissionDecisionReason`에 push 전 검토가 필요하다는 한국어 문장
- 그 밖의 명령은 출력 없이 exit 0.
- 명령이 없거나 JSON이 깨져도 예외로 죽지 않습니다. 이때는 통과시킵니다.

## 5. 마켓플레이스

`.claude-plugin/marketplace.json`

- `name`: `orders-marketplace`
- `owner`: `name`과 `email`을 가진 객체
- `plugins`: `team-standards` 항목 하나
  - `source`: `"./plugins/team-standards"`
  - `version`: `"0.1.0"` (매니페스트와 같아야 함)
  - `description`, `category`, `tags` 포함

## 채점

`check.py`가 매니페스트·마켓플레이스·스킬·에이전트·훅을 읽고, `guard_push.py`를 실제로 실행합니다.
`git push`, `git push --dry-run`, `git status`, `npm test`에 대한 판정을 확인합니다.
