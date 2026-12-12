# 상황: orders-api 팀의 훅

팀 저장소 루트(`/repo`)에서 Claude Code 를 실행합니다. 지난달 사고 두 건 뒤에 다음 규칙을 훅으로
강제하기로 했습니다.

- 운영 비밀 값이 든 `.env` 를 Claude 가 편집한 사고
- 포맷하지 않은 코드가 PR 에 올라간 사고

이번에는 알림도 파일로 남겨, 자리를 비운 동안 무슨 일이 있었는지 확인하려 합니다.

## 만들어야 할 것

### 1. `.claude/settings.json`

- `"$schema": "https://json.schemastore.org/claude-code-settings.json"` 을 맨 위에 둡니다.
- `PreToolUse` 그룹 하나: matcher 는 `Edit`, `Write`, `MultiEdit` 을 모두 포함해야 합니다.
  명령은 `python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/guard_paths.py"` 로 실행합니다.
- `PostToolUse` 그룹 하나: matcher 는 `Edit`, `Write`, `MultiEdit` 을 모두 포함합니다.
  명령은 `python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/format_file.py"` 이고 `timeout` 을 30초로 둡니다.
- `Notification` 그룹 하나: matcher 는 빈 문자열(모든 알림)이고,
  명령은 `python3 "$CLAUDE_PROJECT_DIR/.claude/hooks/notify.py"` 입니다.
- 훅 명령에 절대 경로 `/repo/...` 를 쓰지 않습니다. 작업 디렉터리가 달라도 동작해야 합니다.

### 2. `.claude/hooks/guard_paths.py`

stdin 으로 PreToolUse JSON 을 받아, `tool_input.file_path` 를 검사합니다.

| 경로 | 판정 |
|---|---|
| 이름이 `.env` 이거나 `.env.` 로 시작 | `deny` |
| `.env.example` | 통과 |
| 경로 조각에 `secrets` 가 있음 | `deny` |
| `infra` 뒤에 `prod` 가 있음 | `deny` |
| 경로 조각에 `migrations` 가 있음 | `ask` |
| 그 밖 | 통과 (출력 없이 exit 0) |

- `deny`·`ask` 는 `hookSpecificOutput` 에 `hookEventName`, `permissionDecision`,
  `permissionDecisionReason` 을 담아 JSON 으로 출력합니다.
- 이유는 한국어 한 문장이면 충분합니다.
- `tool_name` 이 `Edit`·`Write`·`MultiEdit` 가 아니면 아무것도 하지 않습니다.
- `file_path` 가 없거나 JSON 이 깨져도 예외로 죽지 않습니다. 이때는 통과가 아니라
  `deny` 로 막는 편이 안전합니다. (채점은 file_path 없음만 확인합니다.)

### 3. `.claude/hooks/format_file.py`

stdin 으로 PostToolUse JSON 을 받아, `tool_input.file_path` 가 `.py` 일 때만
`python -m ruff format --quiet --no-cache <파일>` 을 실행합니다.

- `.py` 가 아니거나 파일이 없으면 exit 0.
- 포맷터가 실패하면 stderr 에 내용을 쓰고 exit 2.
- 성공하면 출력 없이 exit 0.

### 4. `.claude/hooks/notify.py`

stdin 으로 Notification JSON 을 받아, `message` (없으면 `title`, 둘 다 없으면 `Claude Code 알림`)를
스크립트와 같은 폴더의 `notifications.log` 에 한 줄씩 덧붙입니다.

- stdout 에 아무것도 쓰지 않습니다.
- exit 0.

## 채점 방식

`check.py` 가 설정 구조와 matcher 를 확인한 뒤, 세 스크립트를 실제로 실행합니다.

- guard: 보호 경로 6개, 허용 경로 3개, `migrations` ask, `Read` 무시, file_path 없음
- format: 지저분한 `.py` 가 실제로 바뀌는지, `.md` 와 없는 파일은 그대로인지
- notify: 두 알림이 로그에 순서대로 남는지
