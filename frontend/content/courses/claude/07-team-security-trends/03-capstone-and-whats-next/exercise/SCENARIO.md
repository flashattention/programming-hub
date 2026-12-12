# 캡스톤: orders-api 를 Claude-ready 로

`orders-api` 팀이 새 리포를 Claude-ready 로 만들려 합니다. 아래 요구 사항을 만족하도록
`exercise/` 아래 파일을 완성하세요.

## 1. CLAUDE.md

- `## 빌드`, `## 테스트`, `## 규칙` 구역을 둔다.
- `pnpm test`, `pnpm lint`, `pnpm tsc --noEmit` 명령이 들어간다.
- `.env` 와 `src/gen` 을 건드리지 말라는 규칙이 들어간다.
- TODO 가 남아 있지 않고, 300~5,000자.

## 2. .claude/settings.json

- `$schema` 는 `https://json.schemastore.org/claude-code-settings.json`.
- `permissions.deny` 에 `Read(.env)`, `Read(secrets/**)`, `Edit(src/gen/**)`,
  `Bash(curl *)`, `Bash(wget *)`.
- `permissions.ask` 에 `Bash(git push *)`.
- `permissions.allow` 에 `Bash(pnpm test *)`, `Bash(pnpm lint)`,
  `Bash(pnpm tsc --noEmit)`, `Read`.
- `Bash` 전체 허용, `Write(...)` 규칙, `defaultMode`, 위험 모드는 쓰지 않는다.
- `PreToolUse` 훅을 `Edit|Write` 에 걸고 `python3 .claude/hooks/protect.py` 를 실행한다.

## 3. .claude/hooks/protect.py

- stdin 으로 PreToolUse JSON(`tool_name`, `tool_input.file_path`)을 읽는다.
- `.env`, `secrets/`, `src/gen/` 아래 경로는 종료 코드 2와 stderr 이유.
- 일반 경로와 빈 입력은 종료 코드 0.
- 예외로 죽지 않는다.

## 4. .claude/skills/release-check/SKILL.md

- 프런트매터: `name: release-check`, 언제 쓰는지 분명한 `description`,
  `allowed-tools` 에 Read 와 `Bash(pnpm test *)`.
- 본문: 번호 단계 5개 이상, `pnpm tsc --noEmit`·`pnpm test` 실행, 결과 보고.

## 5. .github/workflows/claude-review.yml

- `pull_request` 의 opened·synchronize 트리거.
- 읽기 전용 권한(`contents`, `pull-requests`, `issues` read, `id-token` write).
- `anthropics/claude-code-action@v1`, API 키는 Secrets 참조.
- 리뷰 프롬프트, `--max-turns 6`.
- `pull_request_target`, `write-all`, `--dangerously-skip-permissions` 금지.
