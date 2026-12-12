---
title: "CLAUDE.md와 메모리"
summary: "세션이 바뀌어도 Claude가 프로젝트의 규칙을 알게 만드는 CLAUDE.md와 자동 메모리를 배웁니다. 파일이 어디서 어떤 순서로 로드되는지, 무엇을 쓰고 무엇을 빼야 하는지, 길어진 지시를 규칙 파일과 스킬로 나누는 법을 익힌 뒤 지저분한 CLAUDE.md를 직접 고쳐 씁니다."
duration: 45
level: 중급
tags: [claude-code, claude-md, memory, rules, context]
requiresKey: false
objectives:
  - CLAUDE.md가 놓일 수 있는 위치 네 가지와 로드 순서·시점을 설명할 수 있다
  - "코드를 읽어서 알 수 있는가"라는 기준으로 CLAUDE.md에 넣을 내용과 뺄 내용을 가를 수 있다
  - "@import, .claude/rules/의 paths 규칙, 스킬 가운데 알맞은 곳으로 긴 지시를 옮길 수 있다"
  - 자동 메모리가 무엇을 어디에 저장하고 세션 시작 때 얼마나 로드되는지 설명할 수 있다
  - CLAUDE.md로 충분한 지시와 훅·deny 규칙으로 강제해야 하는 지시를 구분할 수 있다
---

## 왜 필요한가요?

월요일에 Claude에게 "이 리포는 npm이 아니라 pnpm을 써요"라고 말했습니다. 화요일 새 세션에서 Claude는 다시 `npm install`을 실행하려 합니다. [앞 모듈](/courses/claude/02-core-workflows/05-context-management)에서 본 것처럼 **세션은 서로 독립적**이고, 새 세션은 빈 컨텍스트로 시작하기 때문입니다.

같은 말을 두 번째로 하고 있다면 그것은 요청이 아니라 **기록해 둘 사실**입니다. Claude Code에는 세션을 넘어 지식을 들고 가는 장치가 두 가지 있습니다.

- **CLAUDE.md**: 여러분이 쓰는 지시 파일. 매 세션 시작 때 읽힙니다.
- **자동 메모리(auto memory)**: Claude가 여러분의 교정과 선호를 보고 스스로 적는 메모.

반대 방향의 실패도 흔합니다. 팀원들이 생각나는 대로 한 줄씩 덧붙인 CLAUDE.md가 300줄이 되면, 정작 중요한 "결제 금액은 정수 센트로 다룬다" 한 줄이 묻혀 버립니다. 이 강의는 두 실패 사이의 길, 즉 **짧고 정확한 CLAUDE.md**를 만드는 법을 다룹니다.

## 핵심 개념 1: CLAUDE.md는 설정이 아니라 컨텍스트다

가장 먼저 잡아야 할 성질입니다. 공식 문서는 CLAUDE.md를 "강제되는 설정이 아니라 컨텍스트"라고 분명히 말합니다. CLAUDE.md의 내용은 시스템 프롬프트 뒤에 **사용자 메시지로** 전달되고, Claude는 그것을 읽고 따르려 하지만 엄격한 준수가 보장되지는 않습니다.

그래서 Claude Code의 지시는 두 종류로 나뉩니다.

| | 모델이 판단 (비결정적) | Claude Code가 집행 (결정적) |
|---|---|---|
| 무엇을 할지 | 프롬프트, CLAUDE.md, 스킬 | 훅(hook) |
| 무엇을 건드릴 수 있나 | auto 모드 분류기 | deny 규칙, 샌드박스, 관리형 설정 |
| 언제 끝났나 | "증거를 보여 줘", `/goal` | 테스트, `Stop` 훅, CI |

대부분의 지침은 예외가 있고, 현재 모델은 눈앞의 코드를 보고 지침이 들어맞는지 판단하는 데 능합니다. 그래서 "가능하면 named export를 쓴다" 같은 선호는 CLAUDE.md에 두는 것이 맞습니다. 반대로 "`.env`는 절대 읽지 않는다"처럼 **예외가 하나도 없어야 하는 규칙**은 CLAUDE.md에 아무리 강하게 써도 결국 Claude의 판단에 맡겨집니다. 이런 규칙은 [다음 강의](/courses/claude/03-customize/02-settings-permissions)의 deny 규칙이나 [훅](/courses/claude/03-customize/04-hooks)으로 옮깁니다.

> [!TIP]
> 공식 문서의 신호 하나: CLAUDE.md의 같은 줄에 "IMPORTANT", "절대"를 계속 덧붙이는데도 Claude가 놓친다면, 그 줄은 파일이 너무 길어져 묻혔거나 애초에 훅으로 옮겨야 할 규칙입니다. 강조 표시를 늘리는 것은 해결책이 아닙니다.

## 핵심 개념 2: 어디에 두고, 어떤 순서로 읽히는가

CLAUDE.md는 네 범위(scope)에 둘 수 있습니다.

| 범위 | 위치 | 적용 대상 |
|---|---|---|
| 관리형 정책 | Linux·WSL `/etc/claude-code/CLAUDE.md`, macOS `/Library/Application Support/ClaudeCode/CLAUDE.md`, Windows `C:\Program Files\ClaudeCode\CLAUDE.md` | 조직의 모든 사용자 |
| 사용자 | `~/.claude/CLAUDE.md` | 나, 모든 프로젝트 |
| 프로젝트 | `./CLAUDE.md` 또는 `./.claude/CLAUDE.md` | 팀 (git으로 공유) |
| 로컬 | `./CLAUDE.local.md` | 나, 이 프로젝트만 (`.gitignore`에 추가) |

로드 방식에서 꼭 기억할 점이 세 가지입니다.

1. **덮어쓰지 않고 이어 붙입니다.** 발견된 파일은 모두 컨텍스트에 합쳐집니다. 파일 시스템 루트에서 작업 디렉터리 쪽으로 내려오는 순서라서, 실행 위치에 가까운 지시일수록 나중에 읽힙니다. 같은 디렉터리에서는 `CLAUDE.local.md`가 `CLAUDE.md` 뒤에 붙습니다.
2. **상위는 시작 때, 하위는 필요할 때.** 작업 디렉터리와 그 위 디렉터리들의 파일은 시작할 때 로드됩니다. 하위 디렉터리의 `CLAUDE.md`는 Claude가 그 디렉터리의 파일을 읽거나 고칠 때 비로소 로드됩니다.
3. **충돌은 해결해 주지 않습니다.** 두 파일이 같은 일에 다른 지시를 하면 Claude는 그중 하나를 임의로 고를 수 있습니다.

```mermaid
flowchart TD
    A[관리형 CLAUDE.md] --> B["~/.claude/CLAUDE.md"]
    B --> C[상위 디렉터리의 CLAUDE.md]
    C --> D[작업 디렉터리의 CLAUDE.md]
    D --> E[같은 디렉터리의 CLAUDE.local.md]
    D -. .claude/CLAUDE.md와 같은 우선순위 .- F[paths 없는 .claude/rules/*.md]
    E --> G((세션 시작))
    F --> G
    G -. 하위 폴더 파일을 읽을 때 .-> H[하위 디렉터리 CLAUDE.md]
    G -. 일치하는 파일을 다룰 때 .-> I[paths 규칙]
```

실제로 무엇이 로드됐는지는 세션에서 `/context all`을 실행해 **Memory files** 목록으로 확인합니다. 하위 디렉터리의 CLAUDE.md는 필요할 때 로드되므로 이 목록에 처음부터 보이지 않습니다.

> [!NOTE]
> 리포가 다른 코딩 에이전트용 `AGENTS.md`만 갖고 있다면 Claude Code(v2.1.277 이상)는 CLAUDE.md 대신 그것을 읽습니다. 작업 디렉터리나 그 위에 `CLAUDE.md`·`CLAUDE.local.md`가 하나라도 있으면 기본값으로는 CLAUDE.md 쪽만 읽으므로, 두 파일을 함께 쓰려면 CLAUDE.md 맨 위에 `@AGENTS.md`를 import합니다.

▶ 오른쪽 IDE의 `examples/01_load_order.py` 를 실행해 보세요. 가짜 모노레포를 만들고, 어느 파일이 어떤 순서로 컨텍스트에 들어가는지와 하위 폴더 파일을 읽는 순간 무엇이 추가되는지 출력합니다.

## 핵심 개념 3: 무엇을 쓰고 무엇을 뺄까

공식 모범 사례의 기준은 질문 두 개입니다.

1. Claude가 **코드를 읽어서** 이것을 알 수 있는가?
2. 실제로 **찾아보러 갈** 것인가?

둘 다 "예"라면 쓰지 않습니다. 현재 모델은 파일 구조, 테스트 프레임워크, 기존 컴포넌트 패턴을 여러분이 설명하는 것보다 빠르게 찾아냅니다. CLAUDE.md에 남길 가치가 있는 것은 **리포에 없는 정보**와 **찾는 데 몇 분씩 걸리는 정보**입니다.

| 넣는다 | 뺀다 |
|---|---|
| 정확한 설치·테스트·타입 검사·린트 명령, **파일 하나만** 테스트하는 법 | 디렉터리 트리, 의존성 목록, 아키텍처 개요 (코드에서 보임) |
| 코드가 오해를 부르는 곳 (어디에나 있지만 따라 하면 안 되는 옛 패턴, 안 쓰는 것 같지만 쓰는 폴더) | "코드를 깔끔하게"처럼 검증할 수 없는 문장 |
| 회의에서 정한 결정 (어느 에러 헬퍼를 쓰는가, 배포 방식) | 여러 단계짜리 절차 (스킬로) |
| 이미 두 번 교정한 것 | 특정 폴더에서만 의미 있는 규칙 (paths 규칙으로) |
| 통합 테스트에 필요한 환경 변수 같은 함정 | 개인 취향 (CLAUDE.local.md로), 비밀 값 (어디에도) |

문장은 **검증할 수 있을 만큼 구체적으로** 씁니다. "코드를 적절히 포맷한다" 대신 "들여쓰기는 2칸", "변경을 테스트한다" 대신 "커밋 전에 `pnpm test`를 실행한다"처럼요.

통과한 CLAUDE.md는 자연스럽게 짧아집니다. 공식 권장은 **파일당 200줄 미만**이고, 길수록 컨텍스트를 더 먹고 준수율이 떨어집니다.

```markdown
# Commands
- Install: pnpm install
- Run one test file: pnpm vitest run path/to/file.test.ts
- Typecheck: pnpm tsc --noEmit

# Conventions
- Use the error helpers in src/lib/errors.ts, never throw raw strings
- src/legacy/ is still live but don't copy its patterns into new code

# Gotchas
- Integration tests need DATABASE_URL set, see .env.example
```

위 예시에서 타입 검사 줄이 "명령"만 적혀 있다는 점에 주목하세요. Claude가 스스로 작업을 확인하려면 명령을 알아야 합니다. "끝내기 전에 반드시 타입 검사를 통과시켜라"를 **강제**하고 싶다면 그것은 CLAUDE.md가 아니라 `Stop` 훅의 일입니다.

**사람에게만 보이는 메모.** CLAUDE.md의 블록 수준 HTML 주석(`<!-- 메모 -->`)은 컨텍스트에 넣기 전에 제거됩니다. 유지보수 메모를 토큰 비용 없이 남길 수 있습니다. 코드 블록 안의 주석은 그대로 남습니다.

> [!WARNING]
> 흔한 실수: `/init`이 만든 초안을 그대로 커밋하는 것. `/init`은 코드베이스를 분석해 빌드 명령과 관례를 적어 주지만, 거기서부터의 작업은 대부분 **지우는 일**입니다. `/doctor`는 코드에서 알 수 있는 내용(디렉터리 배치, 의존성 목록)을 잘라 내자고 제안하고, `/doctor prompt-audit`(v2.1.283 이상)은 오래된 지시, 없는 파일을 가리키는 지시, 서로 모순되는 지시를 찾아 줍니다.

▶ `examples/03_audit_claude_md.py` 를 실행해 보세요. 이 절의 기준을 작은 린터로 옮겨 지저분한 CLAUDE.md에 적용한 결과를 보여 줍니다.

## 핵심 개념 4: 길어진 지시를 나누는 세 가지 방법

CLAUDE.md가 길어지면 내용의 성격에 따라 옮길 곳이 다릅니다.

**① `@` import — 정리용, 절약용은 아님.** CLAUDE.md 안에 `@docs/git-instructions.md`처럼 쓰면 그 파일이 함께 로드됩니다. 상대 경로는 작업 디렉터리가 아니라 **import하는 파일 기준**이고, import는 최대 4단계까지 재귀합니다. 백틱으로 감싼 `` `@README` ``는 import되지 않습니다. 중요한 점은 import된 파일도 함께 로드되므로 **컨텍스트 비용은 줄지 않는다**는 것입니다. 프로젝트 파일이 작업 디렉터리 밖을 import하면 처음 한 번 승인 대화상자가 뜹니다.

**② `.claude/rules/` — 일부 파일에만 필요한 규칙.** `.claude/rules/` 아래의 `.md` 파일은 하위 폴더까지 모두 발견됩니다. 프런트매터에 `paths`를 쓰면 Claude가 일치하는 파일을 Read·Write·Edit할 때만 로드됩니다.

```markdown
---
paths:
  - "src/api/**/*.ts"
---
- Validate request bodies with the zod schemas in src/api/schemas/
- Every new endpoint needs an entry in openapi.yaml, CI fails without it
```

`paths`가 Claude Code가 규칙 파일에서 읽는 유일한 필드이고, 다른 필드는 오류 없이 무시됩니다. 패턴은 규칙의 기준 디렉터리(그 `.claude` 폴더를 가진 디렉터리)에 상대적입니다. `**/*.ts`는 어디서든, `/*.md`는 기준 디렉터리 바로 아래만 일치합니다. `{ts,tsx}` 같은 중괄호 확장도 됩니다. `paths`가 없는 규칙은 `.claude/CLAUDE.md`와 같은 우선순위로 시작 때 로드됩니다. 모든 프로젝트에 적용할 개인 규칙은 `~/.claude/rules/`에 둡니다.

**③ 스킬 — 여러 단계짜리 절차.** 릴리스 절차, 장애 대응 런북처럼 "이 일을 할 때만" 필요한 절차는 [스킬](/courses/claude/03-customize/03-skills-commands)로 옮깁니다. 스킬은 평소에 이름과 설명만 컨텍스트에 있고, 본문은 쓸 때만 로드됩니다.

```mermaid
flowchart LR
    Q{이 지시는?} -->|모든 작업에 필요한 사실| M[CLAUDE.md]
    Q -->|특정 파일에서만 의미| R[".claude/rules/ + paths"]
    Q -->|특정 작업의 절차| S[스킬]
    Q -->|예외 없이 지켜야 함| H[훅 · deny 규칙]
    Q -->|나만의 취향| L["CLAUDE.local.md · ~/.claude/"]
```

▶ `examples/02_path_rules.py` 를 실행해 보세요. 여러 `paths` 패턴이 어떤 파일에 일치하는지 표로 보여 줍니다. `*.md`와 `/*.md`의 차이를 꼭 확인하세요.

## 핵심 개념 5: 자동 메모리

자동 메모리는 Claude가 여러분 대신 적는 노트입니다. 로컬 세션에서는 기본으로 켜져 있고, Claude는 네 종류를 기록합니다.

- `user`: 여러분의 역할, 전문성, 작업 선호
- `feedback`: 여러분이 준 교정과 확인해 준 접근 방식
- `project`: 코드나 git 기록에서 알 수 없는 진행 중인 일, 마감, 결정
- `reference`: 이슈 트래커·대시보드처럼 프로젝트 밖 정보의 위치

코드베이스에서 알 수 있는 것(아키텍처, 파일 경로)과 CLAUDE.md에 이미 있는 것은 적지 않습니다.

**저장 위치.** 프로젝트마다 `~/.claude/projects/<project>/memory/`에 저장됩니다. `<project>`는 git 리포에서 도출되므로 같은 리포의 워크트리와 하위 디렉터리가 하나의 메모리를 공유합니다. 기계에만 있고 다른 기계나 클라우드로 공유되지 않습니다.

```text
~/.claude/projects/<project>/memory/
├── MEMORY.md           # 색인. 한 줄에 메모리 하나, 세션 시작 때 로드
├── user_role.md        # 주제 파일 (필요할 때만 읽음)
└── feedback_testing.md
```

세션 시작 때는 `MEMORY.md`의 **처음 200줄 또는 25KB 중 먼저 닿는 쪽**만 로드됩니다. 주제 파일은 시작 때 로드되지 않고 Claude가 필요할 때 일반 파일 도구로 읽습니다. 이 한도는 `MEMORY.md`에만 적용되며, 시작 때 로드되는 CLAUDE.md는 4MiB 이하이면 전체가 들어갑니다.

**조작법.**

- `/memory`: CLAUDE.md·CLAUDE.local.md·메모리 파일 목록을 보고 편집기로 열며, 자동 메모리를 켜고 끕니다(`~/.claude/settings.json`의 `autoMemoryEnabled`로 저장).
- 한 프로젝트에서만 끄기: 그 프로젝트 설정에 `"autoMemoryEnabled": false`
- 환경 변수로 끄기: `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`

> [!IMPORTANT]
> "항상 pnpm을 써"처럼 **"기억해"라고 말하면 자동 메모리**에 저장됩니다. 그 메모는 여러분의 기계에만 있습니다. 팀 전체가 알아야 하는 사실이라면 "이걸 CLAUDE.md에 추가해"라고 명시하거나 직접 편집해 커밋합니다.

## 실무에서는

**CLAUDE.md는 코드처럼 리뷰합니다.** 프로젝트 CLAUDE.md는 팀 전체의 모든 세션에 들어가는 프롬프트입니다. 한 줄 추가가 모든 작업의 주의를 조금씩 가져가므로, PR에서 "이 줄은 코드를 읽으면 알 수 있지 않나?"를 묻습니다.

**언제 추가하는가.** 공식 문서의 신호는 네 가지입니다. Claude가 같은 실수를 두 번 할 때, 코드 리뷰가 Claude가 알았어야 할 것을 잡았을 때, 지난 세션에 입력한 교정을 또 입력할 때, 새 팀원이 같은 맥락을 필요로 할 때.

**압축 뒤에도 살아남는 곳.** 프로젝트 루트의 CLAUDE.md는 `/compact` 뒤에 디스크에서 다시 읽혀 주입됩니다. 대화에서만 말한 지시는 요약에서 사라질 수 있으므로, 세션 내내 지켜져야 하는 지시는 CLAUDE.md에 둡니다.

**모노레포에서 남의 지시가 섞일 때.** 상위 디렉터리에 다른 팀의 CLAUDE.md가 있다면 `.claude/settings.local.json`의 `claudeMdExcludes`에 glob 패턴으로 제외합니다. 관리형 CLAUDE.md는 제외할 수 없습니다.

**어떤 파일이 언제 로드됐는지 모를 때.** `InstructionsLoaded` 훅은 CLAUDE.md와 규칙 파일이 로드될 때마다 실행되어 로드 이유(`session_start`, `path_glob_match` 등)를 기록할 수 있습니다.

## 과제

`exercise/` 폴더에는 "orders-api" 팀이 1년 동안 덧붙인 지저분한 `CLAUDE.md`가 있습니다. `exercise/SCENARIO.md`에 팀이 정한 사실이 정리되어 있으니, 이 강의의 기준으로 세 파일을 고쳐 쓰세요.

1. `exercise/CLAUDE.md`: 50줄 이하로 줄입니다. 제목에 "명령", "규칙", "주의"가 들어간 구역 세 개를 두고, 정확한 명령(설치·파일 하나 테스트·타입 검사·린트)과 코드만 봐서는 모르는 사실만 남깁니다. 디렉터리 트리, 막연한 문장, 강조 표시 남발, 여러 단계짜리 릴리스 절차, 비밀 값, 모순되는 npm 명령은 지웁니다.
2. `exercise/.claude/rules/api.md`: API 핸들러에만 적용되는 규칙을 옮기고, `paths` 프런트매터로 `src/api/` 아래의 TypeScript 파일에만 로드되게 합니다.
3. `exercise/CLAUDE.local.md`: 팀과 공유하면 안 되는 개인 설정을 옮깁니다.

`check.py`가 줄 수, 필수 구역과 명령, 금지 패턴, `paths` 패턴이 실제로 어떤 파일에 일치하는지를 검사합니다. 정답 문장을 요구하지 않으니 자기 문장으로 써도 됩니다.

## 정리

- CLAUDE.md는 강제되는 설정이 아니라 컨텍스트입니다. 예외가 없어야 하는 규칙은 훅·deny 규칙으로 옮깁니다.
- 관리형·사용자·프로젝트·로컬 네 범위가 있고, 모두 이어 붙여 로드됩니다. 상위는 시작 때, 하위 디렉터리는 필요할 때 로드됩니다.
- "코드를 읽으면 알 수 있고 실제로 찾아보는가"가 빼는 기준입니다. 파일당 200줄 미만을 목표로 합니다.
- `@` import는 정리용이고 컨텍스트를 줄이지 않습니다. 일부 파일용 규칙은 `.claude/rules/`의 `paths`로, 절차는 스킬로 옮깁니다.
- 자동 메모리는 `~/.claude/projects/<project>/memory/`에 저장되고 `MEMORY.md`의 처음 200줄 또는 25KB만 시작 때 로드됩니다.

## 다음 강의 예고

CLAUDE.md는 Claude에게 **부탁**합니다. 다음 강의 [settings.json과 권한 규칙](/courses/claude/03-customize/02-settings-permissions)에서는 Claude Code가 **집행**하는 설정을 다룹니다. 설정 파일의 계층과 우선순위, allow·ask·deny 규칙 문법이 실제로 어떤 명령과 경로에 일치하는지, 환경 변수와 샌드박스까지 익힙니다.

## 더 읽을거리

- [How Claude remembers your project — CLAUDE.md, rules, auto memory](https://code.claude.com/docs/en/memory)
- [Best practices — Keep CLAUDE.md short](https://code.claude.com/docs/en/best-practices)
- [Explore the .claude directory](https://code.claude.com/docs/en/claude-directory)
- [Extend Claude Code — 기능별 사용처 비교](https://code.claude.com/docs/en/features-overview)
- [Hooks reference — InstructionsLoaded](https://code.claude.com/docs/en/hooks)
