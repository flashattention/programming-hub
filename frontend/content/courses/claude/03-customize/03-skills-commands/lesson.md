---
title: "Skills와 슬래시 커맨드"
summary: "반복되는 절차와 팀 지식을 SKILL.md로 묶어, 필요할 때만 로드되는 스킬로 만드는 법을 배웁니다. 프런트매터 필드, Claude가 스스로 꺼내 쓰게 하는 description 설계, 인자 치환, 번들 스크립트와 allowed-tools, 동적 컨텍스트 주입을 공식 문서 기준으로 익히고, 릴리스 노트 스킬과 그 스크립트를 직접 만듭니다."
duration: 50
level: 중급
tags: [claude-code, skills, slash-commands, frontmatter, automation]
requiresKey: false
objectives:
  - 스킬이 놓이는 위치와 이름이 정해지는 방식, 컨텍스트에 로드되는 시점을 설명할 수 있다
  - disable-model-invocation과 user-invocable로 누가 스킬을 호출할지 정할 수 있다
  - 무엇을·언제를 앞에 둔 description을 써서 스킬이 알맞은 요청에만 쓰이게 할 수 있다
  - $ARGUMENTS·$N·이름 붙은 인자 치환 결과를 예측할 수 있다
  - "${CLAUDE_SKILL_DIR}와 allowed-tools로 번들 스크립트를 프롬프트 없이 실행하게 만들 수 있다"
---

## 왜 필요한가요?

릴리스 때마다 이렇게 입력하고 있다고 해 봅시다. "마지막 태그 이후 커밋을 모아서, feat는 기능으로 fix는 버그 수정으로 나누고, chore는 빼고, 호환성 깨지는 변경은 맨 위에 따로 적어서 CHANGELOG.md 맨 앞에 붙여 줘. 커밋은 하지 마." 매번 조금씩 다르게 말하니 결과도 매번 조금씩 다릅니다.

[CLAUDE.md 강의](/courses/claude/03-customize/01-claude-md-memory)에서 이런 여러 단계 절차는 CLAUDE.md에서 빼라고 했습니다. CLAUDE.md는 모든 세션의 모든 작업에 로드되기 때문입니다. 절차를 둘 곳이 **스킬(skill)**입니다.

- 평소에는 **이름과 설명만** 컨텍스트에 있고, 본문은 쓸 때만 로드됩니다. 긴 참고 자료를 넣어도 필요할 때까지 거의 비용이 없습니다.
- `/release-notes 1.4.0`처럼 **직접 호출**할 수도, 요청이 설명과 맞으면 **Claude가 스스로** 꺼내 쓸 수도 있습니다.
- 스크립트·템플릿 같은 **파일을 함께 묶을** 수 있습니다.

## 핵심 개념 1: 스킬의 구조와 위치

스킬은 `SKILL.md`가 들어 있는 폴더입니다. `SKILL.md`는 `---` 사이의 YAML 프런트매터와, 스킬이 실행될 때 Claude가 따를 마크다운 본문으로 이루어집니다.

```text
.claude/skills/release-notes/
├── SKILL.md                 # 필수: 프런트매터 + 지시
├── reference.md             # 필요할 때만 읽는 참고 자료
└── scripts/
    └── collect_changes.py   # 실행만 하고 컨텍스트에 싣지 않는 스크립트
```

어디에 두느냐가 어느 세션에서 쓰일지를 정합니다.

```mermaid
flowchart LR
    A["SKILL.md 발견"] --> B["이름·description 인덱싱"]
    B --> C{"호출됨?"}
    C -->|"예"| D["본문을 대화에 로드"]
    C -->|"아니오"| E["인덱스만 유지"]
    D --> F["이후 턴에도 지시 유지"]
```

| 위치 | 경로 | 로드되는 곳 |
|---|---|---|
| 개인 | `~/.claude/skills/<이름>/SKILL.md` | 이 기계의 내 모든 프로젝트 |
| 프로젝트 | `.claude/skills/<이름>/SKILL.md` | 이 저장소의 세션 (커밋해 팀과 공유) |
| 중첩 | `<하위폴더>/.claude/skills/<이름>/SKILL.md` | 그 폴더에서 시작했거나 Claude가 그 폴더 파일을 다룬 뒤 |
| 플러그인 | `<plugin>/skills/<이름>/SKILL.md` | 플러그인이 켜진 곳, `/plugin-name:skill-name` |
| 관리형 | 관리형 설정 디렉터리의 `.claude/skills/` | 조직이 배포한 모든 기계 |

**슬래시 커맨드는 스킬에 합쳐졌습니다.** 기존 `.claude/commands/deploy.md`는 그대로 `/deploy`로 동작하지만, 스크립트 같은 보조 파일을 묶으려면 `.claude/skills/deploy/SKILL.md`로 옮깁니다. 폴더 이름(또는 프런트매터 `name`)이 명령 이름이 되므로 여전히 `/deploy`로 부릅니다. `/doctor`, `/code-review`, `/loop` 같은 **번들 스킬**도 같은 원리로 만들어진 프롬프트 기반 스킬입니다.

**로드 시점.** 스킬을 호출하면 렌더링된 `SKILL.md` 내용이 메시지 하나로 대화에 들어가 이후 턴에도 남습니다. Claude Code는 이후 턴에 파일을 다시 읽지 않으므로, 작업 내내 지켜야 할 지침은 "테스트를 실행한다"가 아니라 "수정할 때마다 테스트를 실행한다"처럼 계속 적용되는 문장으로 씁니다. 자동 압축 뒤에는 각 스킬의 최근 호출이 앞쪽 5,000토큰까지, 전체 25,000토큰 예산 안에서 다시 붙습니다. 그래서 **중요한 지시는 SKILL.md 앞쪽에** 둡니다. 공식 권장은 SKILL.md 500줄 미만이고, 자세한 내용은 보조 파일로 뺍니다.

## 핵심 개념 2: 프런트매터와 "누가 호출하는가"

모든 필드는 선택이고, `description`만 권장입니다. 필드 이름이 표와 정확히 같아야 하며 **모르는 필드는 오류 없이 무시**됩니다. 여는 `---`가 파일의 첫 줄이어야 프런트매터로 읽힙니다.

| 필드 | 하는 일 |
|---|---|
| `name` | `/` 메뉴에 보이는 명령 이름. 기본값은 폴더 이름 |
| `description` | 무엇을 하고 언제 쓰는지. Claude가 자동 호출을 판단하는 근거 |
| `when_to_use` | 트리거 문구·요청 예시. description 뒤에 붙어 함께 길이 제한을 받음 |
| `argument-hint` | 자동 완성에 보일 인자 힌트, 예: `[version]` |
| `arguments` | 이름 붙은 위치 인자 목록 (`$version` 치환용) |
| `disable-model-invocation` | `true`면 Claude가 스스로 호출하지 못함 |
| `user-invocable` | `false`면 `/` 메뉴에서 숨겨 Claude만 호출 |
| `allowed-tools` | 스킬을 호출한 턴 동안 프롬프트 없이 쓸 도구 |
| `disallowed-tools` | 스킬이 활성인 동안 쓸 수 없게 뺄 도구 |
| `model`, `effort` | 그 턴(또는 fork된 서브에이전트)의 모델·노력 수준 |
| `context`, `agent` | `context: fork`면 `agent`로 지정한 서브에이전트에서 격리 실행 |
| `paths` | 이 glob에 맞는 파일을 다룰 때만 자동 활성화 |
| `hooks` | 스킬이 호출된 뒤 등록되는 훅 |

호출 주체를 정하는 두 필드의 차이가 중요합니다.

| 프런트매터 | 내가 호출 | Claude가 호출 | 컨텍스트 |
|---|---|---|---|
| (기본) | 예 | 예 | 설명은 항상, 본문은 호출 때 |
| `disable-model-invocation: true` | 예 | 스스로는 아니요 | 설명도 없음, 본문은 호출 때 |
| `user-invocable: false` | 아니요 | 예 | 설명은 항상, 본문은 호출 때 |

**부작용이 있는 절차**(배포, 커밋, 슬랙 전송)에는 `disable-model-invocation: true`를 답니다. "코드가 준비된 것 같아서" Claude가 배포를 시작하면 안 되니까요. 반대로 옛 시스템 설명처럼 사람이 명령으로 실행할 일이 없는 배경 지식은 `user-invocable: false`로 둡니다.

> [!NOTE]
> `/deploy staging`처럼 **메시지 맨 앞**에 쓰면 스킬이 바로 실행됩니다. "그럼 /deploy 해 줘"처럼 문장 중간에 쓰면 바로 실행되지 않고, 그 메시지 한정으로 Claude에게 호출 권한을 준 것으로 취급됩니다.

▶ 오른쪽 IDE의 `examples/01_skill_listing.py` 를 실행해 보세요. 스킬 네 개의 프런트매터를 읽어 `/` 메뉴에 보이는 것과 Claude의 스킬 목록에 들어가는 것을 나눠 출력합니다.

## 핵심 개념 3: description 설계

Claude가 스킬을 스스로 쓸지는 거의 description으로 결정됩니다. 공식 문서의 지침을 정리하면 이렇습니다.

1. **무엇을 하는지 + 언제 쓰는지**를 함께 씁니다. 사용자가 실제로 말할 단어를 넣습니다.
2. **핵심 용도를 앞에** 둡니다. `description`과 `when_to_use`를 합친 글은 스킬 목록에서 **1,536자**에서 잘립니다.
3. 스킬이 많으면 전체 목록이 컨텍스트 창의 1% 예산에 맞춰지고, 덜 쓰는 스킬의 설명부터 빠집니다. 짧고 정확할수록 살아남습니다.
4. `<`와 `>`는 `&lt;`, `&gt;`로 표시됩니다. 자리 표시는 `[version]`처럼 대괄호를 쓰거나 `argument-hint`로 옮깁니다.

```yaml
# 나쁜 예: 무엇인지도 언제인지도 모호함
description: 릴리스 도우미

# 좋은 예: 무엇 + 언제, 사용자가 쓸 단어 포함
description: 마지막 태그 이후의 Conventional Commits 를 기능·버그 수정·호환성 변경으로 묶어 CHANGELOG.md 초안을 만든다. 릴리스 노트, 변경 로그, 새 버전 정리를 요청할 때 사용.
```

스킬이 **안 불린다면** 설명에 사용자가 쓰는 단어가 있는지, "What skills are available?"에 보이는지 확인합니다. **너무 자주 불린다면** 설명을 좁히거나 `disable-model-invocation: true`로 수동 전용으로 만듭니다. 프런트매터 YAML이 깨지면 스킬은 빈 메타데이터로 로드되어 `/이름`은 되지만 자동 호출은 안 됩니다. `claude plugin validate .claude/skills`로 파싱 오류를 찾을 수 있습니다.

## 핵심 개념 4: 인자 치환

스킬을 `/fix-issue 123`처럼 호출하면 뒤의 텍스트가 인자가 됩니다.

| 자리 표시 | 치환 결과 |
|---|---|
| `$ARGUMENTS` | 입력한 인자 문자열 전체 |
| `$ARGUMENTS[N]`, `$N` | 0부터 시작하는 N번째 인자 (`$0`이 첫째) |
| `$name` | 프런트매터 `arguments`에 선언한 이름. 순서대로 위치에 대응 |
| `${CLAUDE_SKILL_DIR}` | `SKILL.md`가 있는 폴더 |
| `${CLAUDE_PROJECT_DIR}` | 프로젝트 루트 |
| `${CLAUDE_EFFORT}`, `${CLAUDE_SESSION_ID}` | 현재 노력 수준, 세션 ID |

경계 사례가 시험에 잘 나옵니다.

- 인덱스 인자는 셸처럼 따옴표를 존중합니다. `/my-skill "hello world" second`에서 `$0`은 `hello world`입니다.
- 인자가 모자라면 **인덱스 자리(`$2`)는 글자 그대로 남고**, **이름 붙은 자리(`$issue`)는 빈 문자열**이 됩니다.
- 본문에 자리 표시가 하나도 없는데 인자를 주면 끝에 `ARGUMENTS: <입력>`이 덧붙습니다.
- 산문에서 `$1.00` 같은 글자가 필요하면 `\$1.00`으로 이스케이프합니다.

▶ `examples/02_arguments.py` 를 실행해 보세요. 위 규칙으로 같은 본문이 인자에 따라 어떻게 렌더링되는지 보여 줍니다.

## 핵심 개념 5: 번들 스크립트, allowed-tools, 동적 컨텍스트

**스크립트는 실행하고, 싣지 않는다.** 집계·변환처럼 정확해야 하는 일은 지시문으로 설명하는 것보다 스크립트로 묶는 편이 결정적입니다. 스크립트는 `${CLAUDE_SKILL_DIR}`로 참조해야 작업 디렉터리가 어디든 같은 파일을 가리킵니다.

**`allowed-tools`로 프롬프트 없애기.** 이 필드는 스킬을 호출한 **그 턴 동안만** 나열한 도구를 프롬프트 없이 쓰게 하고, 다음 메시지를 보내면 사라집니다. 도구를 제한하는 필드가 아니므로 다른 도구는 여전히 쓸 수 있고 평소 권한 설정을 따릅니다. `${CLAUDE_SKILL_DIR}`는 `allowed-tools`의 Bash 규칙 안에서도 치환되므로, 본문과 규칙에 같은 변수를 쓰면 정확히 그 스크립트만 허용됩니다.

```yaml
---
name: render-chart
description: Render a chart from a CSV file
allowed-tools: Bash("${CLAUDE_SKILL_DIR}/scripts/render.sh" *)
---
Run `"${CLAUDE_SKILL_DIR}/scripts/render.sh" <csv-file>` to render the chart.
```

[앞 강의](/courses/claude/03-customize/02-settings-permissions)의 매칭 규칙이 그대로 적용됩니다. `git log … | python3 …`처럼 파이프로 이으면 **두 하위 명령 모두** 허용되어야 하고, `Bash(python3 *)`처럼 넓게 쓰면 아무 파이썬 스크립트나 허용됩니다.

> [!CAUTION]
> 프로젝트 스킬의 `allowed-tools`는 신뢰하지 않은 폴더의 `claude -p` 실행에서도 적용됩니다. 스킬은 스스로에게 넓은 도구 권한을 줄 수 있으므로, 남의 저장소에 들어 있는 스킬의 `allowed-tools`는 실행 전에 읽어 봅니다.

**동적 컨텍스트 주입.** 본문의 `` !`명령` ``은 Claude가 스킬을 보기 **전에** 실행되어 출력으로 바뀝니다. 여러 줄은 ` ```! ` 코드 블록으로 씁니다.

```markdown
## Current changes
!`git diff HEAD`
```

- 명령이 실패(0이 아닌 종료 코드)하면 **스킬 호출 전체가 중단**되고 Claude는 내용을 보지 못합니다. `grep` 같은 검색·비교 명령의 종료 코드 1은 정상 결과로 취급되고, 문제를 찾으면 1로 끝나는 검사 스크립트에는 `|| true`를 붙입니다.
- 주입 명령은 프롬프트를 띄우지 않습니다. deny 규칙에 걸리면 중단되고, auto 모드 밖에서는 허용되지 않은 명령도 중단되므로 `allowed-tools`로 미리 허용합니다.
- 관리형 설정의 `"disableSkillShellExecution": true`로 이 기능을 끌 수 있습니다.

▶ `examples/03_dynamic_context.py` 를 실행해 보세요. 주입 명령의 성공·실패·종료 코드 1 예외를 흉내 냅니다.

## 실무에서는

**커밋하고 리뷰합니다.** 프로젝트 스킬은 `.claude/skills/`에 커밋해 팀이 같은 절차를 쓰게 합니다. 스킬 본문도 CLAUDE.md처럼 "Claude가 스스로 알 수 있는 것은 쓰지 않는다"는 기준을 적용합니다.

**효과를 잰다.** 스킬이 불렸다는 것과 원하는 결과를 냈다는 것은 다릅니다. 현실적인 요청 몇 개를 새 세션에서 스킬을 켠 채로, 그리고 `skillOverrides`에 `"off"`로 끈 채로 각각 실행해 비교합니다. `skill-creator` 플러그인이 이 비교를 자동화합니다.

**안 쓰는 스킬을 정리합니다.** 목록에 있는 스킬은 쓰이지 않아도 매 턴 컨텍스트를 차지합니다. `/skill-doctor`(v2.1.252 이상)가 스킬별 비용과 사용 빈도를 보여 줍니다. 파일을 고치지 않고 숨기려면 `skillOverrides`(`"on"`, `"name-only"`, `"user-invocable-only"`, `"off"`)를 씁니다.

**권한으로도 통제합니다.** 권한 규칙의 `Skill(name)`은 정확한 이름, `Skill(name *)`은 인자가 붙은 호출까지 일치합니다. `Skill(deploy)`와 `Skill(deploy *)`를 deny에 두면 Claude가 그 스킬을 호출하지 못하고, 모든 스킬을 막으려면 맨 `Skill`을 deny에 둡니다.

## 과제

`exercise/SCENARIO.md`를 읽고 `/release-notes` 스킬을 완성하세요. 두 파일을 고칩니다.

1. `exercise/.claude/skills/release-notes/SKILL.md`: 프런트매터(`name`, description, 수동 전용, 인자, `allowed-tools`)와 본문
2. `exercise/.claude/skills/release-notes/scripts/collect_changes.py`: 커밋 제목을 표준 입력으로 받아 릴리스 노트 마크다운을 출력하는 번들 스크립트

`check.py`는 프런트매터를 파싱해 필드를 검사하고, `allowed-tools` 규칙이 본문의 명령에는 일치하되 다른 명령에는 일치하지 않는지 판정하며, 스크립트를 여러 커밋 목록으로 실제 실행해 출력을 비교합니다.

## 정리

- 스킬은 `SKILL.md` 폴더입니다. 평소엔 이름·설명만, 호출하면 본문이 로드되어 대화에 남습니다.
- 부작용 있는 절차는 `disable-model-invocation: true`, 배경 지식은 `user-invocable: false`.
- description은 "무엇 + 언제"를 앞에, `description`+`when_to_use` 합계 1,536자 안에 씁니다.
- 인덱스 인자는 모자라면 글자 그대로, 이름 붙은 인자는 빈 문자열이 됩니다.
- 번들 스크립트는 `${CLAUDE_SKILL_DIR}`로 참조하고, 같은 경로로 `allowed-tools`를 좁게 허용합니다. 동적 주입 명령이 실패하면 스킬 전체가 중단됩니다.

## 다음 강의 예고

스킬도 결국 Claude가 읽고 따르는 지시입니다. 예외 없이 **매번** 일어나야 하는 일, 예를 들어 수정할 때마다 포맷터를 돌리거나 위험한 명령을 막는 일은 다음 강의 [Hooks](/courses/claude/03-customize/04-hooks)에서 Claude Code가 직접 실행하는 스크립트로 만듭니다.

## 더 읽을거리

- [Extend Claude with skills — frontmatter, arguments, dynamic context](https://code.claude.com/docs/en/skills)
- [Commands — built-in commands and bundled skills](https://code.claude.com/docs/en/commands)
- [Best practices — Put team procedures in skills](https://code.claude.com/docs/en/best-practices)
- [Skill authoring best practices (Claude Platform)](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)
- [Agent Skills open standard](https://agentskills.io)
