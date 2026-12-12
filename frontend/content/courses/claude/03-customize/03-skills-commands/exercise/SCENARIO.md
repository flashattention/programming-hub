# 상황: /release-notes 스킬 만들기

orders-api 팀은 릴리스 때마다 "마지막 태그 이후 커밋을 정리해서 CHANGELOG 에 붙여 줘"를 매번 다르게 요청해 왔습니다.
이 절차를 프로젝트 스킬 `.claude/skills/release-notes/` 로 묶습니다. 집계는 매번 똑같아야 하므로 번들 스크립트가 맡고,
Claude 는 스크립트를 실행해 나온 초안을 CHANGELOG.md 맨 앞에 붙이는 일을 합니다.

## SKILL.md 요구 사항

- 프런트매터
  - `name: release-notes`
  - `description`: 무엇을 하는지와 언제 쓰는지를 함께. "릴리스 노트" 또는 "CHANGELOG" 라는 단어를 넣는다.
    `description` + `when_to_use` 합계 1,536자 이하, `<` `>` 사용 금지 (화면에 `&lt;` 로 보인다)
  - 릴리스 시점은 사람이 정하므로 **Claude 가 스스로 호출하지 못하게** 한다
  - 인자 하나 `version` 을 이름 붙은 인자로 선언하고, `argument-hint` 는 `[version]`
  - `allowed-tools`: 아래 세 명령이 **프롬프트 없이** 실행되게 하되, 다른 명령(예: `git push`, `git commit`, 다른 파이썬 스크립트)은 허용하지 않는다
    - `git describe --tags --abbrev=0`
    - `git log --format=%s v1.3.0..HEAD` (태그 부분은 매번 다름)
    - `python3 "${CLAUDE_SKILL_DIR}/scripts/collect_changes.py" 1.4.0` (버전 부분은 매번 다름)
- 본문
  - 위 명령을 쓰는 절차를 적는다. 스크립트 경로는 반드시 `"${CLAUDE_SKILL_DIR}/scripts/collect_changes.py"` 로 쓰고, 버전 자리는 `$version` 으로 쓴다
  - 커밋·푸시는 하지 않는다는 지시를 넣는다
  - 500줄 이하

## scripts/collect_changes.py 요구 사항

표준 입력으로 커밋 제목을 한 줄에 하나씩 받고(`git log --format=%s` 출력), 첫 번째 인자로 버전을 받아
마크다운을 표준 출력에 씁니다.

- 버전: `1.4.0` 이나 `v1.4.0` 모두 받아 제목은 `## v1.4.0` 으로 쓴다. `X.Y.Z` 형식이 아니거나 인자가 없으면
  표준 오류에 사용법을 쓰고 **종료 코드 2**
- 커밋 형식은 Conventional Commits: `type(scope)!: 설명` — `(scope)` 와 `!` 는 선택
- 분류 (이 순서로 구역을 출력하고, 항목이 없는 구역은 출력하지 않음)
  1. `### Breaking Changes` — 타입 뒤에 `!` 가 붙은 커밋 (타입과 상관없이)
  2. `### Features` — `feat`
  3. `### Fixes` — `fix`
  4. `### Performance` — `perf`
  - `chore`, `ci`, `docs`, `test`, `refactor`, `style`, `build` 와 형식에 맞지 않는 줄은 버린다
  - `!` 가 붙은 커밋은 Breaking Changes 에만 넣는다 (중복 기재 안 함)
- 항목 형식: scope 가 있으면 `- **scope**: 설명`, 없으면 `- 설명`. 입력 순서를 유지하고, 완전히 같은 항목은 한 번만
- 남길 항목이 하나도 없으면 제목 아래에 `- 사용자에게 보이는 변경 없음` 한 줄
- 정상 종료는 종료 코드 0

### 예시

입력(stdin), `python3 collect_changes.py 1.4.0`:

```text
feat(orders): 부분 환불 API 추가
fix: 주문 목록 페이지네이션 off-by-one 수정
chore: 의존성 업데이트
feat(payments)!: 금액 필드를 amount_cents 로 변경
perf(orders): 주문 조회 쿼리에 인덱스 사용
Merge branch 'main' into feat/refund
fix: 주문 목록 페이지네이션 off-by-one 수정
```

출력:

```markdown
## v1.4.0

### Breaking Changes
- **payments**: 금액 필드를 amount_cents 로 변경

### Features
- **orders**: 부분 환불 API 추가

### Fixes
- 주문 목록 페이지네이션 off-by-one 수정

### Performance
- **orders**: 주문 조회 쿼리에 인덱스 사용
```

구역 사이에는 빈 줄 하나를 둡니다. `check.py` 는 줄 끝 공백과 마지막 빈 줄은 무시하고 비교합니다.
