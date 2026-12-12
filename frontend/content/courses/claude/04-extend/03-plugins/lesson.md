---
title: "플러그인과 마켓플레이스"
summary: "스킬·에이전트·훅·MCP 설정을 하나의 패키지로 묶어 팀에 배포하는 플러그인을 배웁니다. plugin.json과 자동 발견 디렉터리, marketplace.json의 소스 지정, 설치 스코프와 버전 고정, 플러그인 훅의 ${CLAUDE_PLUGIN_ROOT} 규칙을 익히고, 팀 표준 플러그인과 내부 마켓플레이스를 직접 만듭니다."
duration: 55
level: 중급
tags: [claude-code, plugins, marketplace, distribution, team]
requiresKey: false
objectives:
  - 플러그인의 구성 요소와 자동 발견 디렉터리를 설명할 수 있다
  - plugin.json과 marketplace.json을 올바른 필드로 작성할 수 있다
  - 설치 스코프와 버전 고정이 팀 배포에 어떻게 쓰이는지 설명할 수 있다
  - 플러그인 훅에서 ${CLAUDE_PLUGIN_ROOT}로 번들 스크립트를 참조할 수 있다
  - 팀 표준 플러그인을 만들고 마켓플레이스 항목으로 등록할 수 있다
---

## 왜 필요한가요?

팀마다 같은 파일을 복사하고 있습니다. A 저장소에는 PR 체크리스트 스킬, B 저장소에는 리뷰어 에이전트, C 저장소에는 push를 막는 훅이 있습니다. 어느 저장소가 최신인지 아무도 모르고, 규칙을 바꾸면 세 곳을 각각 고쳐야 합니다.

[스킬](/courses/claude/03-customize/03-skills-commands), [훅](/courses/claude/03-customize/04-hooks), [서브에이전트](/courses/claude/04-extend/02-subagents)은 각각 강력하지만, 배포 단위가 아닙니다. 저장소마다 복사하면 버전도, 변경 이력도, 설치 확인도 없습니다.

**플러그인(plugin)**은 이 구성 요소를 하나의 패키지로 묶습니다. 스킬·에이전트·훅·MCP 서버 설정을 한 폴더에 두고, **마켓플레이스(marketplace)**가 그 패키지를 배포합니다. 팀원은 `/plugin install` 한 번으로 같은 표준을 설치하고, 새 버전이 나오면 업데이트합니다.

| 배포 방식 | 장점 | 단점 |
|---|---|---|
| 저장소마다 파일 복사 | 즉시 시작 | 버전·이력·일관성 없음 |
| 스킬만 개인 폴더에 | 간단 | 팀 공유·훅·에이전트 불가 |
| 플러그인 + 마켓플레이스 | 버전·설치·업데이트·권한 검토 | 초기 구조가 필요 |

플러그인은 편의 기능이 아니라 **공급망**입니다. 설치하는 순간 훅과 MCP 서버가 여러분의 권한으로 실행될 수 있습니다. 그래서 구조만큼이나 검증과 신뢰가 중요합니다.

## 핵심 개념 1: 플러그인의 구조

플러그인 루트에는 `.claude-plugin/plugin.json`이 있어야 합니다. 나머지 구성 요소는 정해진 폴더에서 자동으로 발견됩니다.

```text
team-standards/
├── .claude-plugin/
│   └── plugin.json          # 필수: 이름·버전·설명·저자
├── skills/
│   └── pr-checklist/
│       └── SKILL.md         # /pr-checklist 로 호출
├── agents/
│   └── reviewer.md          # 리뷰어 서브에이전트
├── hooks/
│   ├── hooks.json           # 플러그인 훅 등록
│   └── guard_push.py        # 번들 스크립트
├── commands/
│   └── standup.md           # (선택) 레거시 명령
├── output-styles/
│   └── concise.md           # (선택) 출력 스타일
└── .mcp.json                # (선택) 플러그인 MCP 서버
```

```mermaid
flowchart TD
    R["플러그인 루트"] --> M[".claude-plugin/plugin.json"]
    R --> S["skills/"]
    R --> A["agents/"]
    R --> H["hooks/hooks.json"]
    R --> C["commands/"]
    R --> O["output-styles/ · themes/"]
    R --> P[".mcp.json · .lsp.json"]
    M --> V["이름·버전·설명·저자"]
```

자동 발견되는 폴더는 `skills/`, `agents/`, `commands/`, `hooks/`, `output-styles/`, `themes/`, `workflows/`, `monitors/`이고, 파일은 `.mcp.json`, `.lsp.json`입니다. `plugin.json`의 `skills`, `agents`, `commands` 같은 필드로 **추가 경로**를 지정할 수도 있습니다. 이 필드를 쓰면 해당 폴더의 자동 발견이 대체될 수 있으므로, 처음에는 관례를 따르는 편이 안전합니다.

▶ 오른쪽 IDE의 `examples/01_plugin_layout.py` 를 실행해 보세요. 좋은 구조와 `.claude-plugin/` 안에 컴포넌트를 넣은 나쁜 구조를 비교합니다.

> [!NOTE]
> `.claude-plugin/` 안에는 매니페스트만 둡니다. 스킬과 훅을 그 안에 넣으면 발견되지 않습니다. 흔한 구조 실수입니다.

### plugin.json

```json
{
  "name": "team-standards",
  "version": "0.1.0",
  "description": "orders-api 팀의 PR 체크리스트, 읽기 전용 리뷰어, push 가드",
  "author": {
    "name": "orders-api platform team",
    "email": "platform@example.com"
  },
  "keywords": ["review", "standards", "orders"],
  "license": "MIT"
}
```

- `name`은 플러그인 ID입니다. 경로 구분자·`..`·예약어를 쓸 수 없고, 마켓플레이스 항목과 일치해야 합니다.
- `version`은 semver를 권장합니다. 업데이트 판단과 태그에 쓰입니다.
- `description`은 `/plugin` 목록과 검색에 보입니다. 한 문장으로 무엇을 제공하는지 씁니다.
- `author`는 객체로 씁니다. 문자열만 쓰면 검증에서 경고가 날 수 있습니다.
- `keywords`는 검색성을 높입니다.

자동 발견 대신 경로를 직접 지정할 수도 있습니다. 이 필드들은 해당 폴더의 자동 발견을 **대체**하거나 추가하므로, 구조를 바꿀 때만 씁니다.

| 필드 | 가리키는 것 |
|---|---|
| `skills` | 추가 스킬 디렉터리 경로 |
| `agents` | 추가 에이전트 파일 경로 |
| `commands` | 추가 명령 파일 경로 |
| `hooks` | 추가 훅 설정 파일 경로 |
| `mcpServers` | 플러그인에 포함할 MCP 서버 설정 |
| `outputStyles` | 추가 출력 스타일 경로 |

## 핵심 개념 2: 마켓플레이스

마켓플레이스는 플러그인 **카탈로그**입니다. 저장소 루트의 `.claude-plugin/marketplace.json`에 둡니다.

```json
{
  "name": "orders-marketplace",
  "description": "orders-api 팀의 스킬·에이전트·훅을 배포하는 내부 마켓플레이스",
  "owner": {
    "name": "orders-api platform team",
    "email": "platform@example.com"
  },
  "plugins": [
    {
      "name": "team-standards",
      "source": "./plugins/team-standards",
      "description": "PR 체크리스트, 리뷰어, push 가드",
      "version": "0.1.0",
      "category": "workflow",
      "tags": ["review", "standards"]
    }
  ]
}
```

`source`는 마켓플레이스 루트 기준 상대 경로입니다. 같은 저장소에 플러그인을 두면 `./plugins/team-standards`처럼 씁니다. 원격 소스는 GitHub 저장소·하위 디렉터리·npm 패키지·zip 아카이브 등을 지정할 수 있습니다.

마켓플레이스 자체를 추가하고 플러그인을 설치합니다.

```bash
# 마켓플레이스 추가: GitHub owner/repo, URL, 로컬 경로
claude plugin marketplace add orders-api/claude-plugins

# 설치: 이름@마켓플레이스
claude plugin install team-standards@orders-marketplace

# 설치 스코프 지정
claude plugin install team-standards@orders-marketplace --scope project
```

세션 안에서는 `/plugin`으로 마켓플레이스를 추가하고 플러그인을 설치·활성화합니다. 설치 스코프는 `user`(기본, 나만), `project`(저장소, 팀과 공유), `local`(이 저장소의 나만)입니다. 팀 표준은 `project`로 설치하고 `.claude/settings.json`의 `enabledPlugins`에 기록하는 조합이 자연스럽습니다.

```json
{
  "enabledPlugins": {
    "team-standards@orders-marketplace": true
  }
}
```

팀이 마켓플레이스 위치를 강제하려면 `extraKnownMarketplaces`를 프로젝트 설정에 둡니다. 관리형 설정으로 허용 목록을 두면 조직 밖의 플러그인을 막을 수 있습니다.

### 검증과 버전

```bash
claude plugin validate ./plugins/team-standards
claude plugin validate ./plugins/team-standards --strict
claude plugin tag ./plugins/team-standards
```

`validate`는 매니페스트와 스킬·에이전트·명령의 형식을 검사합니다. `--strict`는 경고도 실패로 처리하므로 CI에 넣기 좋습니다. `tag`는 `{name}--v{version}` 형식의 git 태그를 만들며, 매니페스트와 마켓플레이스 항목의 버전이 일치하는지 확인합니다.

> [!TIP]
> 설치 전에 `--plugin-dir`로 로컬 폴더를 바로 불러올 수 있습니다. `claude --plugin-dir ./plugins/team-standards`로 시험하고, 검증이 끝나면 마켓플레이스에 올립니다.

### 설치 후 확인과 업데이트

```bash
claude plugin list
claude plugin details team-standards@orders-marketplace
claude plugin update team-standards@orders-marketplace
```

`list`는 설치된 플러그인과 활성 상태를, `details`는 포함된 스킬·에이전트·훅과 예상 토큰 비용을 보여 줍니다. 업데이트는 새 버전을 내려받은 뒤 재시작해야 적용되는 경우가 있으므로, `/plugin`에서 변경 사항을 확인합니다. 플러그인은 캐시된 복사본에서 로드되므로, 폴더를 직접 고쳐도 설치본에는 반영되지 않습니다. 개발 중에는 `--plugin-dir`를 쓰고, 배포는 버전을 올려 마켓플레이스를 갱신합니다.

## 핵심 개념 3: 플러그인 훅과 경로

플러그인의 훅은 `hooks/hooks.json`에 등록합니다. 형식은 [Hooks 강의](/courses/claude/03-customize/04-hooks)와 같지만, 경로 기준이 다릅니다.

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"${CLAUDE_PLUGIN_ROOT}/hooks/guard_push.py\""
          }
        ]
      }
    ]
  }
}
```

`${CLAUDE_PLUGIN_ROOT}`는 설치된 플러그인의 루트입니다. `$CLAUDE_PROJECT_DIR`를 쓰면 사용자 프로젝트를 가리키므로, 번들 스크립트를 찾지 못합니다. 스킬 안에서 번들 스크립트를 부를 때는 `${CLAUDE_SKILL_DIR}`을 씁니다.

```markdown
---
name: pr-checklist
description: PR 전에 테스트·보안·릴리스 노트를 점검한다. PR 준비나 체크리스트 요청 시 사용.
---

`${CLAUDE_SKILL_DIR}/scripts/check.sh`를 실행해 결과를 요약한다.
```

플러그인 에이전트는 `agents/<name>.md`, 스킬은 `skills/<name>/SKILL.md`에 둡니다. 파일 형식은 프로젝트에 두는 것과 같습니다. 다른 점은 **설치된 위치가 사용자마다 다르다**는 것입니다. 절대 경로를 코드에 쓰지 말고 플러그인 루트 변수를 씁니다.

## 핵심 개념 4: 팀 표준 패키징

플러그인에 무엇을 넣을지 정하는 기준은 "우리 팀이 모든 저장소에서 같은 방식으로 해야 하는 일"입니다.

| 구성 요소 | 팀 표준 예 | 개인 취향이면 |
|---|---|---|
| 스킬 | PR 체크리스트, 릴리스 노트 절차 | 내가 쓰는 메모 스킬 |
| 에이전트 | 읽기 전용 리뷰어, 테스트 수정자 | 내 탐색 프롬프트 |
| 훅 | 포맷터, 보호 파일, push 가드 | 내 알림음 |
| MCP | 사내 이슈·문서 서버 | 개인 노트 서버 |
| 출력 스타일 | 팀 리뷰 형식 | 내 응답 스타일 |

플러그인은 **버전이 있는 계약**입니다. 훅으로 `git push`를 막으면 팀원 모두의 워크플로가 바뀝니다. 그래서 다음을 지킵니다.

- 변경은 PR로 리뷰하고, 훅 스크립트의 부작용을 확인합니다.
- `version`을 올리고 태그를 남깁니다.
- 마이그레이션 방법을 릴리스 노트에 씁니다.
- 긴급하게 끌 수 있는 방법(`enabledPlugins`에서 false, `disableAllHooks`)을 문서화합니다.

> [!CAUTION]
> 플러그인은 설치 시 훅과 MCP 서버를 실행할 수 있습니다. 출처를 모르는 마켓플레이스의 플러그인을 설치하기 전에 `plugin.json`과 `hooks/`, `.mcp.json`을 읽습니다. `claude plugin validate`는 형식을 검사할 뿐 악성 코드를 판별하지 않습니다.

## 실무에서는

**한 저장소에 마켓플레이스와 플러그인을 함께 둡니다.** `plugins/` 아래에 플러그인을 두고 루트의 `.claude-plugin/marketplace.json`에서 상대 경로로 가리키면, 버전과 코드가 한 PR에서 움직입니다. 별도 저장소로 나누면 릴리스 동기화가 필요합니다.

**설치는 project, 활성화는 settings에.** 팀 저장소에서 `--scope project`로 설치하고 `enabledPlugins`를 커밋하면, 새 팀원이 저장소를 열었을 때 같은 플러그인이 켜집니다. 개인적으로 시험할 때는 `--scope local`을 씁니다.

**버전을 고정합니다.** 마켓플레이스 소스에 `ref`(브랜치·태그·커밋)를 지정해, 예고 없이 바뀌는 최신 버전을 따라가지 않게 합니다. 보안 검토를 마친 커밋을 고정하는 것이 가장 확실합니다.

**CI에서 검증합니다.** `claude plugin validate --strict`를 PR 검사에 넣습니다. 매니페스트 오타, 없는 스킬 경로, 잘못된 훅 JSON을 조기에 잡습니다.

**권한을 최소로.** 플러그인 에이전트의 `tools`를 좁히고, 훅은 필요한 이벤트에만 답니다. 플러그인이 모든 Bash 명령을 허용하는 권한 규칙을 넣지 않게 합니다. 문제가 생겼을 때는 `enabledPlugins`에서 그 플러그인만 끄고 원인을 좁힙니다.

**흔한 실패 패턴**을 정리합니다.

- **컴포넌트를 `.claude-plugin/`에 넣음**: 발견되지 않습니다.
- **마켓플레이스 `source`를 플러그인 루트로 착각**: `source`는 마켓플레이스 루트 기준입니다.
- **`$CLAUDE_PROJECT_DIR`로 번들 스크립트 참조**: 설치 위치를 찾지 못합니다. `${CLAUDE_PLUGIN_ROOT}`를 씁니다.
- **버전을 올리지 않고 배포**: 설치된 클라이언트가 업데이트를 인식하지 못합니다.
- **검증 없이 훅 포함 플러그인 설치**: 설치 즉시 코드가 실행됩니다.

## 과제

오른쪽 IDE의 `exercise/SCENARIO.md`를 읽고, `team-standards` 플러그인과 내부 마켓플레이스를 완성하세요.

1. `exercise/plugins/team-standards/.claude-plugin/plugin.json`
2. `exercise/plugins/team-standards/skills/pr-checklist/SKILL.md`
3. `exercise/plugins/team-standards/agents/reviewer.md`
4. `exercise/plugins/team-standards/hooks/hooks.json` + `guard_push.py`
5. `exercise/.claude-plugin/marketplace.json`

`check.py`는 매니페스트와 마켓플레이스의 필드·경로·버전 일치를 확인하고, 훅 스크립트를 실제 JSON으로 실행해 `git push`는 막고 `--dry-run`과 `git status`는 통과시키는지 검사합니다.

## 정리

- 플러그인은 스킬·에이전트·훅·MCP 설정을 묶는 배포 단위입니다. `.claude-plugin/plugin.json`이 필수입니다.
- 구성 요소는 `skills/`, `agents/`, `hooks/`, `.mcp.json` 등 정해진 위치에서 자동 발견됩니다.
- 마켓플레이스는 `.claude-plugin/marketplace.json`의 카탈로그이고, `source`는 마켓플레이스 루트 기준입니다.
- 설치는 user·project·local 스코프가 있고, 팀은 project 설치와 `enabledPlugins`를 씁니다.
- 플러그인 훅은 `${CLAUDE_PLUGIN_ROOT}`, 스킬 스크립트는 `${CLAUDE_SKILL_DIR}`로 참조합니다.
- 플러그인은 코드를 실행합니다. 검증·버전 고정·리뷰 없이 설치하지 않습니다. 플러그인은 설치 단위이자 신뢰 단위입니다.

## 다음 강의 예고

다음 강의 [병렬 작업](/courses/claude/04-extend/04-parallel-work)에서는 하나의 저장소에서 여러 작업을 동시에 진행하는 법을 배웁니다. git worktree로 작업 공간을 나누고, 백그라운드 세션과 에이전트를 조율하며, 충돌을 줄이는 계획을 세웁니다.

## 더 읽을거리

- [Plugins — structure, manifest and distribution](https://code.claude.com/docs/en/plugins)
- [Plugins reference — components and hooks](https://code.claude.com/docs/en/plugins-reference)
- [Plugin marketplaces](https://code.claude.com/docs/en/plugin-marketplaces)
- [Discover and install plugins](https://code.claude.com/docs/en/discover-plugins)
- [Settings — enabledPlugins and extraKnownMarketplaces](https://code.claude.com/docs/en/settings)
