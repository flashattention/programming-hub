---
title: "캡스톤과 최신 흐름"
summary: "리포 하나를 Claude-ready로 완성합니다. 짧은 CLAUDE.md, 최소 권한과 보호 훅, 릴리스 점검 스킬, 읽기 전용 리뷰 워크플로를 한 세트로 만들고 채점기로 검증합니다. 마지막에는 최근 기능 변화를 따라가는 방법을 정리합니다."
duration: 70
level: 고급
tags: [claude-code, capstone, claude-md, hooks, skills, ci]
requiresKey: false
objectives:
  - Claude-ready 리포의 구성 요소와 각 요소의 역할을 설명할 수 있다
  - 팀에 맞는 짧은 CLAUDE.md와 최소 권한 설정을 작성할 수 있다
  - PreToolUse 훅의 입력·종료 코드 계약을 구현하고 검증할 수 있다
  - 설명이 명확한 스킬과 읽기 전용 리뷰 워크플로를 작성할 수 있다
  - 캡스톤 산출물을 채점기로 검증하고 운영 체크리스트로 정리할 수 있다
---

## 왜 필요한가요?

지금까지 배운 것을 한 리포에 모아 봅시다. 목표는 "Claude가 이 리포에서 팀의 방식대로, 안전하게, 반복 가능하게 일하는 상태"입니다. 이를 **Claude-ready**라고 부르겠습니다.

```mermaid
flowchart TB
    A[Claude-ready 리포] --> B[CLAUDE.md<br/>무엇을 어떻게]
    A --> C[settings.json<br/>무엇을 허락할까]
    A --> D[hooks<br/>무엇을 막을까]
    A --> E[skills<br/>반복 절차]
    A --> F[CI workflow<br/>자동 검증]
    B --> G[일관된 결과]
    C --> H[사고 반경 축소]
    D --> H
    E --> I[재현 가능한 작업]
    F --> I
    G --> J[팀 생산성]
    H --> J
    I --> J
```

구성 요소는 서로 대체하지 않습니다. CLAUDE.md는 방향을 주지만 강제하지 못하고, 권한 규칙은 위험을 줄이지만 절차를 가르치지 않습니다. 훅은 결정적이지만 모든 판단을 담을 수 없고, 스킬은 절차를 담지만 권한을 스스로 넓히지 못합니다. **각자 다른 층을 맡기 때문에 함께 있어야** 합니다.

캡스톤은 설정 파일 몇 개를 만드는 과제가 아닙니다. "이 리포에 새로 합류한 사람이 30분 안에 안전하게 첫 PR을 만들 수 있는가"를 기준으로 설계합니다.

## 핵심 개념 1: Claude-ready의 다섯 조각

| 조각 | 위치 | 맡는 일 | 없으면 |
|---|---|---|---|
| 컨텍스트 | `CLAUDE.md` | 빌드·테스트·규칙·함정 | 매번 같은 설명을 반복 |
| 권한 | `.claude/settings.json` | allow/ask/deny | 위험한 명령이 그대로 실행 |
| 보호 훅 | `.claude/hooks/*` | 결정적 차단·포맷 | 규칙을 모델 판단에 맡김 |
| 스킬 | `.claude/skills/*/SKILL.md` | 반복 절차 | 사람마다 다른 순서 |
| CI | `.github/workflows/*` | PR 자동 검증 | 리뷰가 사람 손에만 의존 |

우선순위는 **권한 → 훅 → 컨텍스트 → 스킬 → CI** 순으로 잡습니다. 안전장치 없이 편의 기능부터 만들면 사고가 난 뒤에 되돌리게 됩니다.

### 성숙도 단계

1. **동작**: Claude가 테스트를 돌리고 고칠 수 있다.
2. **일관**: 팀 규칙과 검증 명령이 문서화되어 있다.
3. **안전**: 비밀·생성 코드·위험 명령이 규칙과 훅으로 막힌다.
4. **자동**: PR 리뷰와 릴리스 점검이 파이프라인에 있다.
5. **측정**: 사용량·비용·품질을 보고 개선한다.

캡스톤은 4단계까지 만듭니다. 5단계는 [팀 도입](/courses/claude/07-team-security-trends/02-team-adoption)에서 다뤘습니다.

▶ 오른쪽 IDE의 `examples/01_ready_checklist.py`를 실행해 보세요. 다섯 조각을 점수로 계산해 어느 층이 빠졌는지 보여 줍니다. `examples/02_hook_contract.py`는 보호 훅의 종료 코드 계약을, `examples/03_skill_lint.py`는 SKILL.md 프런트매터 검사를 보여 줍니다.

## 핵심 개념 2: CLAUDE.md는 계약서가 아니라 안내판

좋은 CLAUDE.md는 짧고 실행 가능합니다.

```markdown
# orders-api

## 빌드
- `pnpm install`
- `pnpm tsc --noEmit`

## 테스트
- 전체: `pnpm test`
- 단일: `pnpm vitest run src/orders/api.test.ts`
- 린트: `pnpm lint`

## 규칙
- 응답 필드 이름은 바꾸지 않는다. 모바일 앱이 의존한다.
- 금액은 정수 센트로 다룬다.
- `src/gen/` 은 생성 코드다. 직접 수정하지 않는다.
- `.env` 와 `secrets/` 는 읽지 않는다.

## 함정
- 통합 테스트는 `DATABASE_URL` 이 필요하다. 없으면 단위 테스트만 돈다.
- 같은 시각 주문의 정렬은 `id` 를 보조 키로 쓴다.
```

넣을 것과 뺄 것을 다시 정리합니다.

| 넣는다 | 뺀다 |
|---|---|
| 빌드·테스트·린트 명령 | 파일 구조 설명 |
| 깨뜨리면 안 되는 계약 | 코드에서 보이는 타입·이름 |
| 생성 코드·비밀 경로 | 개인 취향 |
| 알려진 함정·환경 변수 | 오래된 절차 |
| 리뷰 기준 | 일반적인 코딩 조언 |

길이는 40~80줄을 목표로 합니다. 300줄이 되면 중요한 한 줄이 묻힙니다. 자세한 절차는 스킬로, 영역별 규칙은 `.claude/rules/`로 옮깁니다.

## 핵심 개념 3: 권한과 훅

### settings.json

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "permissions": {
    "deny": [
      "Read(.env)",
      "Read(secrets/**)",
      "Edit(src/gen/**)",
      "Bash(curl *)",
      "Bash(wget *)"
    ],
    "ask": ["Bash(git push *)", "Bash(rm *)"],
    "allow": [
      "Bash(pnpm test *)",
      "Bash(pnpm lint)",
      "Bash(pnpm tsc --noEmit)",
      "Read"
    ]
  },
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write",
        "hooks": [
          {"type": "command", "command": "python3 .claude/hooks/protect.py"}
        ]
      }
    ]
  }
}
```

- `deny`는 비밀·생성 코드·외부 다운로드.
- `ask`는 되돌리기 어려운 push·삭제.
- `allow`는 매일 쓰는 테스트·린트·타입 검사.
- `Read` 전체 허용은 deny가 우선하므로 비밀 파일은 여전히 막힙니다.

`Write(...)` 규칙은 아무것에도 일치하지 않습니다. 쓰기 차단은 `Edit(...)`으로 씁니다.

### 훅의 계약

PreToolUse 훅은 stdin으로 JSON을 받고, 종료 코드로 결정합니다.

```json
{
  "tool_name": "Edit",
  "tool_input": {"file_path": "src/gen/models.ts", "old_string": "...", "new_string": "..."}
}
```

| 종료 코드 | 의미 |
|---|---|
| 0 | 허용 |
| 2 | 차단. stderr가 모델에게 이유로 전달됨 |
| 그 밖 | 오류. 설정에 따라 경고 후 진행 |

보호 훅의 예입니다.

```python
#!/usr/bin/env python3
import json
import sys
from pathlib import Path

payload = json.load(sys.stdin)
tool_input = payload.get("tool_input") or {}
raw = tool_input.get("file_path") or ""
path = Path(raw).as_posix()

protected = (".env", "secrets/", "src/gen/")
if any(part in path or path.endswith(part.rstrip("/")) for part in protected):
    print(f"보호된 경로는 수정할 수 없습니다: {raw}", file=sys.stderr)
    raise SystemExit(2)
raise SystemExit(0)
```

경로 비교는 문자열 포함만으로는 부족합니다. `src/generated/`와 `src/gen/`을 구분하려면 경로 세그먼트로 비교합니다. 실습에서는 단순화하되, 실제 코드에서는 `PurePath.parts`와 정규화를 씁니다.

> [!WARNING]
> 훅은 샌드박스 밖에서 여러분의 권한으로 실행됩니다. 훅 자체가 공격면이므로 저장소에 커밋하기 전에 리뷰하고, 외부 입력을 그대로 셸로 넘기지 않습니다.

## 핵심 개념 4: 스킬과 CI

### 스킬

```markdown
---
name: release-check
description: 릴리스 전에 테스트·타입·변경 범위를 점검하고 보고서를 만든다. "릴리스 점검", "배포 전 확인" 요청에 사용한다.
allowed-tools: Read, Grep, Bash(pnpm test *), Bash(pnpm tsc --noEmit), Bash(git diff *)
---
1. `git diff --stat origin/main...HEAD` 로 변경 범위를 확인한다.
2. `pnpm tsc --noEmit` 을 실행한다.
3. `pnpm test` 를 실행한다.
4. 실패가 있으면 로그의 핵심 줄을 인용하고 멈춘다.
5. 모두 통과하면 변경 요약·위험 요소·롤백 방법을 세 구역으로 보고한다.
```

`description`은 모델이 스킬을 고르는 근거입니다. "릴리스 점검을 한다"보다 어떤 요청에서 쓰는지 적습니다. `allowed-tools`는 스킬이 필요한 도구만 엽니다.

### CI

```yaml
name: Claude Review
on:
  pull_request:
    types: [opened, synchronize, ready_for_review, reopened]
permissions:
  contents: read
  pull-requests: read
  issues: read
  id-token: write
jobs:
  review:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v6
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          prompt: "이 PR의 diff를 검토하고 버그 가능성·빠진 테스트·비밀 노출만 보고해 줘."
          claude_args: "--max-turns 6"
```

리뷰는 읽기 전용입니다. 수정이 필요하면 별도 워크플로로 분리합니다. 자세한 내용은 [GitHub Actions와 CI](/courses/claude/05-automation/02-github-actions-ci)를 참고합니다.

## 핵심 개념 5: 검증과 운영

### 로컬 검증

캡스톤의 채점기는 다음을 봅니다.

1. CLAUDE.md가 존재하고, 빌드·테스트·규칙 구역과 필수 명령·금지 경로를 담고 있는가.
2. settings.json이 엄격한 JSON이고, deny/ask/allow가 요구대로인가. 위험한 모드·전체 허용이 없는가.
3. 보호 훅이 보호 경로에서 종료 코드 2, 일반 경로에서 0을 내는가.
4. SKILL.md 프런트매터와 본문이 요구 사항을 갖췄는가.
5. 리뷰 워크플로가 최소 권한·트리거·상한을 지키는가.

### 훅을 직접 시험한다

```bash
echo '{"tool_name":"Edit","tool_input":{"file_path":".env"}}' | python3 .claude/hooks/protect.py; echo $?
echo '{"tool_name":"Edit","tool_input":{"file_path":"src/orders/api.py"}}' | python3 .claude/hooks/protect.py; echo $?
```

첫 명령은 2, 둘째는 0이어야 합니다. 훅은 입력이 비어 있거나 예상과 달라도 죽지 않아야 합니다.

### 운영 체크리스트

- [ ] 새 팀원이 30분 안에 첫 PR을 만들 수 있다.
- [ ] 비밀·생성 코드 경로가 규칙과 훅으로 막혀 있다.
- [ ] 테스트·린트·타입 검사 명령이 문서와 CI에서 같다.
- [ ] 리뷰 워크플로가 읽기 전용이고 상한이 있다.
- [ ] 스킬·훅·워크플로의 소유자가 정해져 있다.
- [ ] 분기마다 권한과 자산을 감사한다.

## 실무에서는

**작은 것부터.** 첫 주에는 CLAUDE.md와 읽기 전용 권한만 둡니다. 팀이 익숙해지면 훅과 스킬을 추가합니다. 한 번에 다 넣으면 어느 설정이 문제인지 찾기 어렵습니다. 각 단계마다 채점기로 확인하면 회귀도 줄어듭니다.

**훅은 결정적이고 짧게.** 포맷터·보호 경로·금지 명령처럼 규칙이 명확한 것만 훅으로 만듭니다. 판단이 필요한 것은 프롬프트나 리뷰에 맡깁니다.

**문서와 설정을 같은 PR에서 바꿉니다.** CLAUDE.md의 테스트 명령과 CI의 명령이 다르면 신뢰가 깨집니다. 한 곳을 바꿀 때 다른 곳도 함께 봅니다.

**검증을 자동화합니다.** 캡스톤의 채점기 같은 스크립트를 리포에 두고, 설정 변경 PR에서 돌립니다. 사람이 눈으로 확인하는 검증은 금방 낡습니다.

**최신 기능을 따라가는 루틴을 만듭니다.** 공식 문서의 변경 로그, Claude Code 릴리스 노트, 모델·API 문서를 구독하고, 분기마다 "우리 설정에 영향을 주는 변경"을 확인합니다. 새 기능을 모두 도입하지 말고, 문제를 푸는 것만 채택합니다.

## 최신 흐름: 무엇이 바뀌고 있나

이 코스 작성 시점(2026년 12월)의 큰 흐름을 정리합니다. 세부 기능은 빠르게 바뀌므로, 단정보다 **방향**을 기억합니다.

- **에이전트의 기본화**: Claude Code, Agent SDK, 클라우드 세션, Managed Agents가 같은 루프를 공유하며 실행 표면만 달라집니다.
- **사고의 기본화**: 최신 모델은 adaptive thinking이 기본이고, effort로 깊이를 조절합니다. "생각을 켜는" 설정보다 "얼마나 일할지" 조절이 중요해졌습니다.
- **구조화 출력의 표준화**: JSON Schema 강제와 strict tool use로 후처리 파싱이 줄어듭니다.
- **자동화의 확장**: GitHub Actions, 예약 실행, 클라우드 세션, 헤드리스가 하나의 연속선에 놓입니다.
- **보안의 층위화**: 권한 규칙만으로는 부족해 샌드박스·자격 증명 프록시·감사가 함께 요구됩니다.
- **팀 운영의 제도화**: 관리형 설정, 플러그인 마켓플레이스, 사용량 분석이 도입의 기본 요소가 됩니다.

따라오는 방법은 단순합니다. **공식 문서와 릴리스 노트를 1차 자료로** 삼고, 블로그·SNS의 주장은 재현 가능한지 확인합니다. 새 기능이 나오면 작은 리포에서 먼저 시험하고, 평가셋과 비용으로 판단합니다. 기능 이름이 바뀌어도 "무엇을 자동화하고 무엇을 승인할 것인가"라는 질문은 그대로입니다. 그 질문에 답하는 설정과 절차를 쌓아 두면 도구가 바뀌어도 자산은 남습니다.

## 과제

`exercise/`의 파일을 채워 리포를 Claude-ready로 만드세요.

| 파일 | 요구 사항 |
|---|---|
| `CLAUDE.md` | 빌드·테스트·규칙 구역, `pnpm test`·`pnpm lint`·`pnpm tsc --noEmit`, `.env`·`src/gen` 금지, TODO 없음 |
| `.claude/settings.json` | `$schema`, deny(비밀·생성 코드·curl/wget), ask(git push), allow(테스트·린트·타입 검사·Read), 위험 모드 없음 |
| `.claude/hooks/protect.py` | PreToolUse JSON을 읽고 보호 경로는 exit 2, 일반 경로는 exit 0 |
| `.claude/skills/release-check/SKILL.md` | name·description·allowed-tools, 5단계 이상, 테스트·타입 검사·보고 |
| `.github/workflows/claude-review.yml` | PR 트리거, 읽기 전용 권한, Action v1, 리뷰 프롬프트, `--max-turns 6`, 금지 설정 없음 |

`check.py`는 구조 검사와 함께 보호 훅을 실제로 실행해 종료 코드를 확인합니다. 실패하면 어느 파일의 무엇이 왜 틀렸는지 알려 줍니다.

## 정리

- Claude-ready는 컨텍스트·권한·훅·스킬·CI의 다섯 조각으로 구성됩니다.
- CLAUDE.md는 짧고 실행 가능하게, 비밀·생성 코드·계약·함정을 담습니다.
- 권한은 deny → ask → allow로 배분하고, 쓰기 차단은 Edit 규칙으로 씁니다.
- PreToolUse 훅은 stdin JSON과 종료 코드(0 허용, 2 차단)로 결정합니다.
- 스킬은 설명·입력·출력·도구를 명확히 하고, CI 리뷰는 읽기 전용·상한을 지킵니다.
- 설정과 문서를 같은 PR에서 바꾸고, 채점기 같은 자동 검증을 둡니다.
- 최신 기능은 공식 문서로 확인하고, 작은 리포에서 평가한 뒤 채택합니다.
- 캡스톤의 산출물은 한 번 만들고 끝이 아닙니다. 소유자와 감사 주기를 정해 두고, 변경할 때마다 채점기와 리뷰로 확인합니다.

## 다음 강의 예고

이것으로 Claude 마스터 코스의 여정이 끝납니다. 다음 단계는 여러분의 리포에 캡스톤을 적용하고, 팀의 첫 파일럿을 시작하는 것입니다. [팀 도입](/courses/claude/07-team-security-trends/02-team-adoption)의 골든 패스와 측정 지표를 그대로 사용할 수 있습니다.

## 더 읽을거리

- [Best practices](https://code.claude.com/docs/en/best-practices)
- [Memory (CLAUDE.md)](https://code.claude.com/docs/en/memory)
- [Hooks](https://code.claude.com/docs/en/hooks)
- [Skills](https://code.claude.com/docs/en/skills)
- [Claude Code changelog](https://code.claude.com/docs/en/release-notes)
- [Anthropic engineering blog](https://www.anthropic.com/engineering)
