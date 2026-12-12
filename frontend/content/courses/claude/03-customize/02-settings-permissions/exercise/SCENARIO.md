# 상황: orders-api 팀의 .claude/settings.json

팀 저장소에 커밋할 `.claude/settings.json` 을 만듭니다. 저장소 루트(`/repo`)에서 Claude Code 를 실행한다고 가정합니다.
이전 담당자가 남긴 파일은 JSON 으로는 올바르지만 규칙이 엉망입니다. 아래 요구 사항대로 고쳐 쓰세요.

## 요구 사항

### 형식
- 맨 위에 `"$schema": "https://json.schemastore.org/claude-code-settings.json"` 을 둔다
- `permissions.defaultMode` 는 쓰지 않는다 (모드는 각자 고른다. 특히 `bypassPermissions` 는 저장소 파일에서 효과도 없다)

### 묻지 않고 실행 (allow)
- `pnpm test` (인자 없이도, 경로 인자를 붙여도)
- `pnpm vitest run <파일>`
- `pnpm lint`
- `pnpm tsc --noEmit`
- 문서 사이트 `docs.stripe.com` 과 `zod.dev` 가져오기(WebFetch)
- **단, `pnpm install`, `pnpm add …` 같은 의존성 변경은 계속 물어야 한다** (`Bash(pnpm *)` 는 너무 넓다)

### 매번 확인 (ask)
- 모든 `git push` (인자가 있든 없든)

### 금지 (deny)
- 네트워크 도구 `curl`, `wget`
- `.env`, `.env.production` 처럼 `.env` 로 시작하는 파일 읽기 — 어느 폴더에 있든. **단 `.env.example` 은 문서라서 읽을 수 있어야 한다**
- `secrets/` 디렉터리 아래 파일 읽기 — 어느 깊이의 `secrets/` 든
- 루트의 `src/gen/` 아래 생성 코드 수정 (다른 곳의 `gen` 폴더는 해당 없음)

### 환경 변수
- 테스트가 시간대에 의존하므로 `TZ` 를 `UTC` 로 둔다

## 채점 방식

`check.py` 가 공식 문서의 매칭 규칙(와일드카드, 복합 명령, 래퍼, gitignore 경로, `!` 예외, WebFetch 도메인)을
구현한 판정기로 30여 개의 도구 호출을 평가합니다. 결과는 deny · ask · allow · default(권한 모드가 결정 → 보통 프롬프트) 중 하나입니다.
참고로 작업 디렉터리 안의 파일 읽기는 규칙이 없어도 allow 입니다.
