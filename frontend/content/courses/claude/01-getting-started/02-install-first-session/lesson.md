---
title: "설치와 첫 세션"
summary: "Claude Code를 설치하고 로그인한 뒤 첫 세션을 끝까지 진행해 봅니다. 계정 유형별 차이, 매일 쓰는 셸 명령과 세션 명령, 꼭 외워 둘 단축키를 익혀 혼자서 첫 작업을 맡길 수 있게 됩니다."
duration: 35
level: 입문
tags: [claude-code, install, cli, shortcuts]
requiresKey: false
objectives:
  - 운영체제에 맞는 방법으로 Claude Code를 설치하고 설치 상태를 확인할 수 있다
  - 계정 유형(구독·Console·클라우드 제공자)의 차이를 알고 로그인할 수 있다
  - 첫 세션에서 질문 → 수정 → 커밋까지의 흐름을 진행할 수 있다
  - 셸 명령과 세션 명령을 구분하고 상황에 맞는 것을 고를 수 있다
  - Esc, Shift+Tab, @, ! 같은 핵심 단축키를 쓸 수 있다
---

## 왜 필요한가요?

도구를 처음 쓸 때 가장 많은 시간을 잃는 곳은 기능이 아니라 입구입니다. 설치 명령이 셸에 맞지 않아 오류가 나고, 로그인 창이 뜨지 않고, 세션에 들어간 뒤에는 Claude가 엉뚱한 방향으로 달리는데 멈추는 법을 몰라 지켜보기만 합니다.

이 강의는 설치부터 첫 커밋까지를 한 번에 통과하는 것이 목표입니다. 명령과 단축키를 전부 외울 필요는 없습니다. 매일 쓰는 것은 열 개 남짓이고, 나머지는 `/help`와 `?`로 그때그때 찾으면 됩니다.

> [!NOTE]
> 이 플랫폼의 실습 환경에서는 Claude Code를 실행할 수 없습니다. 이 강의는 본문을 읽으면서 자신의 컴퓨터에서 따라 하도록 구성했습니다. 명령과 화면 문구는 2026년 12월 공식 문서 기준입니다.

## 핵심 개념 1: 설치

### 준비물

- **운영체제**: macOS 13.0 이상, Windows 10 1809 이상, Ubuntu 20.04 이상, Debian 10 이상, Alpine Linux 3.19 이상
- **하드웨어**: RAM 4GB 이상, x64 또는 ARM64 프로세서
- **네트워크**: 인터넷 연결 필수
- **계정**: Claude 구독(Pro, Max, Ultra, Team, Enterprise), Claude Console 계정, 또는 지원되는 클라우드 제공자를 통한 접근 권한
- **작업할 프로젝트**: 아무 코드 프로젝트 하나. git은 선택이지만, 되돌리기와 변경 확인을 위해 git 리포에서 시작하기를 권합니다.

### 설치 명령

권장 방법은 네이티브 설치입니다. 운영체제와 셸에 맞는 한 줄을 실행합니다.

```bash
# macOS, Linux, WSL
curl -fsSL https://claude.ai/install.sh | bash
```

```powershell
# Windows PowerShell (프롬프트가 PS C:\ 로 시작)
irm https://claude.ai/install.ps1 | iex
```

```batch
:: Windows CMD (프롬프트가 C:\ 로 시작)
curl -fsSL https://claude.ai/install.cmd -o install.cmd && install.cmd && del install.cmd
```

패키지 매니저를 쓸 수도 있습니다.

```bash
brew install --cask claude-code        # Homebrew
winget install Anthropic.ClaudeCode    # WinGet
```

Debian·Fedora·RHEL·Alpine에서는 apt, dnf, apk로도 설치할 수 있습니다.

설치 방법에 따라 **업데이트 방식이 다릅니다.** 이 차이를 모르면 몇 달 전 버전을 계속 쓰게 됩니다.

| 설치 방법 | 업데이트 |
|---|---|
| 네이티브 설치 | 백그라운드에서 자동 업데이트 |
| Homebrew | 자동 업데이트 없음. `brew upgrade claude-code` 를 직접 실행 |
| WinGet | 자동 업데이트 없음. `winget upgrade Anthropic.ClaudeCode` 를 직접 실행 |

Homebrew에는 cask가 두 개 있습니다. `claude-code`는 보통 일주일쯤 늦게 따라오는 안정(stable) 채널이고, `claude-code@latest`는 새 버전이 나오는 즉시 받습니다.

### 설치 확인

설치 명령은 내려받는 동안 진행 상황을 보여 주지 않습니다. 끝나면 **새 터미널 창**을 열고 확인합니다.

```bash
claude --version    # 버전 번호 뒤에 (Claude Code) 가 붙어 출력됨
claude doctor       # 설치·설정 상태 진단 (세션을 시작하지 않는 읽기 전용 검사)
```

> [!WARNING]
> 흔한 실수 세 가지입니다.
> - `claude` 를 찾을 수 없다고 나오면 설치 디렉터리가 아직 PATH에 없는 것입니다. 새 터미널을 열어 다시 확인하고, 그래도 안 되면 공식 문서의 설치 문제 해결 페이지를 봅니다.
> - `The token '&&' is not a valid statement separator` 는 CMD용 명령을 PowerShell에서 실행했다는 뜻입니다.
> - `'irm' is not recognized` 는 반대로 PowerShell용 명령을 CMD에서 실행했다는 뜻입니다.

Windows 네이티브 환경에서는 Git for Windows 설치가 권장됩니다. Claude Code가 Bash 도구를 쓸 수 있게 해 주기 때문입니다. 설치되어 있지 않으면 PowerShell을 셸 도구로 대신 씁니다. WSL에서는 필요 없습니다.

## 핵심 개념 2: 로그인과 계정 유형

프로젝트 디렉터리에서 `claude`를 처음 실행하면 브라우저가 열리고 로그인을 요청합니다.

```bash
cd /path/to/your/project
claude
```

브라우저가 자동으로 열리지 않으면 터미널에서 `c`를 눌러 로그인 URL을 복사한 뒤 브라우저에 붙여 넣습니다. 로그인이 끝나면 터미널에 `Login successful`이 표시되고, 로그인 정보는 저장되어 다음부터는 묻지 않습니다.

로그인할 수 있는 계정 유형은 다음과 같습니다.

| 계정 유형 | 설명 | 과금 방식 |
|---|---|---|
| Claude Pro, Max, Ultra | claude.ai 계정으로 로그인. 공식 문서의 권장 방법 | 구독. 요금제의 사용 한도 안에서 사용 |
| Claude Team, Enterprise | 팀 관리자가 초대한 claude.ai 계정으로 로그인 | 조직 구독 |
| Claude Console | Console 계정으로 로그인 | 선불 크레딧으로 API 사용량만큼 과금 |
| 클라우드 제공자 | Amazon Bedrock, Google Cloud Agent Platform, Microsoft Foundry | 해당 클라우드 계정으로 과금. `claude` 실행 전에 환경 변수 설정 필요 |

`ANTHROPIC_API_KEY` 환경 변수가 설정되어 있으면 Claude Code가 그 키를 쓸지 묻고, 승인하면 로그인 창을 건너뜁니다.

> [!IMPORTANT]
> 구독 계정과 API 키를 모두 가진 사람이 자주 겪는 일입니다. 셸에 `ANTHROPIC_API_KEY`가 남아 있는 줄 모르고 키 사용을 승인하면, 구독 한도가 아니라 API 사용량으로 과금됩니다. 어떤 계정으로 연결됐는지는 세션 안에서 `/status`로 확인합니다.

일부 기능은 계정 유형에 따라 다릅니다. 예를 들어 클라우드에서 도는 심층 코드 리뷰나 터미널 세션을 데스크톱 앱으로 넘기는 기능은 claude.ai 로그인이 필요합니다. 요금제별 가격과 한도는 자주 바뀌므로 이 강의에서는 숫자를 적지 않습니다. 강의 끝의 가격 페이지 링크에서 확인하세요.

세션 안에서 계정을 바꾸려면 `/login`, 로그아웃하려면 `/logout`을 씁니다.

## 핵심 개념 3: 첫 세션을 끝까지

로그인이 끝나면 프롬프트가 나타나고, 그 위에 버전·현재 모델·작업 디렉터리가 표시됩니다. 주문 관리 서비스 리포에서 진행하는 첫 세션을 따라가 봅시다.

**1단계 — 프로젝트 파악.** 코드를 고치기 전에 질문부터 합니다.

```text
> 이 프로젝트가 무슨 일을 하는지 설명해 주세요
```

Claude는 README, 패키지 설정 파일, 디렉터리 구조를 읽고 요약을 돌려줍니다. 파일을 직접 지정하지 않았다는 점에 주목하세요. Claude Code는 필요한 파일을 스스로 찾아 읽습니다.

```text
> 진입점이 어디인가요?
> 주문 상태가 바뀌는 흐름을 API부터 DB까지 따라가 주세요
```

**2단계 — 작은 수정.**

```text
> 주문 목록 API에 status 쿼리 파라미터로 필터링하는 기능을 추가해 주세요.
  기존 필터(created_after)가 구현된 방식을 따르고, 테스트도 추가해서 실행해 주세요.
```

Claude는 관련 파일을 찾고, 기존 필터 구현을 읽고, 코드를 수정하고, 테스트를 추가해 실행합니다. 이때 세션의 **권한 모드(permission mode)**가 Claude가 묻지 않고 할 수 있는 일의 범위를 정합니다. 최신 버전의 터미널 세션은 기본적으로 auto 모드로 시작하는데, 이 모드에서는 별도의 분류기 모델이 행동을 검토하고 위험한 것만 막습니다. 수동(Manual) 모드라면 파일 수정이나 명령 실행 전에 승인 프롬프트가 뜨고, **Yes**를 고르면 진행합니다. `Shift+Tab`으로 언제든 모드를 바꿀 수 있습니다. 모드별 차이는 [에이전트 루프와 권한](/courses/claude/01-getting-started/03-agent-loop-permissions)에서 다룹니다.

**3단계 — 변경 확인.** Claude의 요약만 믿지 말고 실제 변경을 봅니다.

```text
> /diff
```

`/diff`는 작업 트리의 변경을 Claude Code 안에서 보여 줍니다. 터미널을 하나 더 열어 `git diff`를 봐도 됩니다.

**4단계 — 커밋.** git 작업도 말로 합니다.

```text
> 변경한 파일이 뭐가 있죠?
> 변경 내용을 설명하는 메시지로 커밋해 주세요
```

**5단계 — 마무리.** `/exit`로 나가거나 `Ctrl+D`를 두 번 누릅니다. 대화는 로컬에 저장되어 있어서 나중에 이어서 할 수 있습니다.

```bash
claude -c    # 현재 디렉터리의 가장 최근 대화를 이어서
claude -r    # 이전 대화 목록에서 골라서
```

```mermaid
flowchart LR
    A[claude 실행] --> B[질문으로<br/>프로젝트 파악]
    B --> C[작은 수정 요청]
    C --> D["/diff 로 변경 확인"]
    D -->|마음에 안 듦| E[Esc 두 번<br/>되돌리기]
    E --> C
    D -->|좋음| F[커밋 요청]
    F --> G["/exit"]
```

### 세션은 어떻게 저장되는가

**세션(session)**은 프로젝트 디렉터리에 묶인 대화 하나입니다. Claude Code는 메시지, 도구 호출, 결과를 작업하는 동안 계속 `~/.claude/projects/` 아래의 로컬 파일에 기록합니다. 그래서 터미널을 닫아도 대화가 사라지지 않고, 되감기와 이어 가기가 가능합니다.

알아 둘 점은 **세션끼리는 독립적**이라는 것입니다. 새 세션은 빈 컨텍스트로 시작하고 이전 세션의 대화 내용을 알지 못합니다. 어제 세션에서 설명한 팀 규칙을 오늘 새 세션의 Claude는 모릅니다. 세션을 넘어 유지되어야 하는 내용은 CLAUDE.md에 적어 두거나, 어제 세션을 `claude -c`로 이어 갑니다.

## 핵심 개념 4: 셸 명령과 세션 명령

명령은 실행하는 곳에 따라 두 종류입니다. 처음에 가장 많이 헷갈리는 부분입니다.

**셸 명령**은 터미널에서 Claude Code를 시작하거나 이어 갈 때 씁니다.

| 명령 | 하는 일 |
|---|---|
| `claude` | 대화형 세션 시작 |
| `claude "빌드 오류를 고쳐 줘"` | 첫 프롬프트를 주면서 대화형 세션 시작 |
| `claude -p "이 함수를 설명해 줘"` | 한 번 묻고 답을 출력한 뒤 종료 |
| `claude -c` | 현재 디렉터리의 가장 최근 대화 이어 가기 |
| `claude -r` | 이전 대화를 골라 이어 가기 |
| `claude --model sonnet` | 모델을 지정해 시작 |
| `claude --permission-mode plan` | 권한 모드를 지정해 시작 |

**세션 명령**은 Claude Code 안에서 `/`로 시작합니다. `/`만 입력하면 쓸 수 있는 명령과 스킬 목록이 나오고, `Tab`으로 자동 완성합니다.

| 명령 | 하는 일 | 언제 |
|---|---|---|
| `/help` | 도움말과 사용 가능한 명령 표시 | 명령이 기억나지 않을 때 |
| `/clear` | 빈 컨텍스트로 새 대화 시작. 이전 대화는 `/resume`으로 복구 가능 | 관련 없는 작업으로 넘어갈 때 |
| `/resume` | 이전 대화로 전환 | 어제 하던 작업을 이어 갈 때 |
| `/model` | 모델 전환 | 작업 성격이 바뀔 때 |
| `/diff` | 작업 트리의 변경 보기 | Claude가 수정을 마친 뒤 |
| `/rewind` | 코드나 대화를 이전 시점으로 되돌리기 | 방향이 틀렸을 때 |
| `/context` | 컨텍스트를 무엇이 차지하는지 보기 | 세션이 길어졌을 때 |
| `/usage` | 세션 비용과 요금제 사용량 보기 | 한도가 걱정될 때 |
| `/init` | 프로젝트용 CLAUDE.md 초안 생성 | 리포에서 처음 쓸 때 |
| `/doctor` | 설치·설정 문제 진단과 수정 제안 | 뭔가 이상할 때 |
| `/exit` | 종료 | |

> [!TIP]
> 명령을 외우는 대신 Claude에게 물어도 됩니다. "Claude Code에서 훅은 어떻게 설정해?" 같은 질문에 Claude는 현재 공식 문서를 찾아 답합니다. `/powerup`은 기능을 짧은 대화형 레슨으로 보여 줍니다.

## 핵심 개념 5: 꼭 외울 단축키

단축키는 수십 개지만 첫 주에 필요한 것은 아래가 전부입니다.

| 입력 | 동작 |
|---|---|
| `Esc` | Claude를 즉시 멈춤. 그때까지 한 작업은 유지됨 |
| `Esc` `Esc` (입력창이 비어 있을 때) | 되감기 메뉴 열기. 코드·대화를 이전 시점으로 복원 |
| `Shift+Tab` | 권한 모드 순환 |
| `Ctrl+C` | 실행 중인 작업 중단. 아무것도 실행 중이 아니면 입력 지우기, 한 번 더 누르면 종료 |
| `Ctrl+D` 두 번 | 세션 종료 |
| `↑` | 이전 입력 불러오기 |
| `Ctrl+R` | 입력 기록 역방향 검색 |
| `Ctrl+O` | 트랜스크립트 뷰어 전환. 도구 호출의 상세 내용 보기 |
| `\` + `Enter` 또는 `Ctrl+J` | 줄바꿈(여러 줄 입력). 모든 터미널에서 동작 |
| `?` (입력창이 비어 있을 때) | 단축키 도움말 패널 |

입력창 맨 앞의 문자 세 개도 기억해 둡니다.

| 접두 | 뜻 | 예 |
|---|---|---|
| `/` | 명령 또는 스킬 | `/clear` |
| `@` | 파일 경로 언급. 자동 완성이 뜨고, 파일 내용이 대화에 포함됨 | `@src/orders/api.py 의 필터 로직을 설명해 줘` |
| `!` | 셸 모드. 명령을 Claude를 거치지 않고 직접 실행하고, 출력을 대화에 넣음 | `! npm test` |

`!`가 유용한 이유는 왕복을 줄이기 때문입니다. `! npm test`를 실행하면 출력이 대화에 들어가고, Claude가 그 출력에 자동으로 응답합니다. "테스트 좀 돌려 줘"라고 말하고 Claude가 명령을 고르기를 기다리는 것보다 빠릅니다.

`Shift+Enter`로 줄바꿈하는 것은 iTerm2, WezTerm, Ghostty, Kitty, Warp, Windows Terminal 1.25 이상에서 바로 됩니다. VS Code 내장 터미널·Alacritty·Zed 같은 일부 터미널은 `/terminal-setup`으로 키 바인딩을 설치할 수 있고, 어디서든 `Ctrl+J`는 동작합니다.

단축키는 운영체제와 터미널에 따라 다를 수 있습니다. macOS에서 `Option` 키 조합(예: 모델 전환 `Option+P`)을 쓰려면 터미널에서 Option을 Meta 키로 설정해야 하는 경우가 있습니다.

## 실무에서는

**첫 주에 들일 습관 네 가지**입니다.

1. **첫 1분을 지켜봅니다.** Claude가 어떤 파일을 읽고 어느 방향으로 가는지 보다가, 어긋나는 순간 `Esc`를 누릅니다. 다 끝난 뒤 고치게 하는 것보다 훨씬 쌉니다.
2. **두 번 고쳐서 안 되면 새로 시작합니다.** 같은 것을 두 번 지적했는데도 틀리면, 세 번째 지적은 실패한 시도 두 개가 쌓인 대화에 내용을 보탤 뿐입니다. `/clear` 후 배운 것을 담아 프롬프트를 새로 쓰는 편이 거의 항상 낫습니다.
3. **작업이 바뀌면 `/clear`.** 비용이 들지 않고, 다음 작업이 앞 작업의 기록 값을 계속 치르지 않게 됩니다.
4. **깨끗한 git 상태에서 시작합니다.** 체크포인트는 Claude가 파일 편집 도구로 고친 것만 되돌립니다. Bash 명령으로만 바뀐 파일은 추적되지 않으므로, 커밋된 깨끗한 상태가 가장 확실한 안전망입니다.

**설치가 팀 표준과 다를 때.** 회사에서 Bedrock이나 Agent Platform 같은 클라우드 제공자를 통해 쓰도록 정해 두었다면, `claude`를 실행하기 전에 필요한 환경 변수를 설정해야 합니다. 로그인 화면에서 **3rd-party platform**을 고르면 Bedrock과 Agent Platform용 대화형 설정 마법사가 실행됩니다. 조직이 관리하는 설정이 있다면 개인이 바꿀 수 없는 항목도 있으니 팀 문서를 먼저 확인합니다.

**버전을 최신으로.** 이 코스에서 다루는 기능 가운데 일부는 최근 버전에서 추가됐습니다. 본문에 나온 명령이 없다고 나오면 버전부터 확인합니다. 네이티브 설치는 자동으로 올라가고, 수동으로는 `claude update`를 실행합니다.

## 정리

- 권장 설치는 네이티브 설치 한 줄이고, Homebrew·WinGet은 자동 업데이트가 없어 직접 올려야 합니다.
- `claude --version`과 `claude doctor`로 설치를 확인합니다.
- 계정은 구독(Pro·Max·Ultra·Team·Enterprise), Console, 클라우드 제공자 가운데 하나입니다. `ANTHROPIC_API_KEY`가 있으면 과금 경로가 달라질 수 있으니 `/status`로 확인합니다.
- 첫 세션은 질문 → 작은 수정 → `/diff` → 커밋 순서로 진행합니다.
- 셸 명령(`claude -c`, `claude -p`)과 세션 명령(`/clear`, `/resume`)은 실행하는 곳이 다릅니다.
- `Esc`(멈춤), `Esc` 두 번(되감기), `Shift+Tab`(권한 모드), `@`(파일), `!`(셸)은 첫날부터 씁니다.

## 다음 강의 예고

다음 강의 [에이전트 루프와 권한](/courses/claude/01-getting-started/03-agent-loop-permissions)에서는 Claude가 쓰는 도구와 권한 모드를 자세히 보고, 무엇을 맡기고 무엇을 직접 확인할지 판단하는 기준을 세웁니다.

## 더 읽을거리

- [Quickstart](https://code.claude.com/docs/en/quickstart)
- [Advanced setup — 설치 옵션, 업데이트, 제거](https://code.claude.com/docs/en/setup)
- [Authentication](https://code.claude.com/docs/en/authentication)
- [Interactive mode — 단축키 전체](https://code.claude.com/docs/en/interactive-mode)
- [Commands — 세션 명령 전체](https://code.claude.com/docs/en/commands)
- [CLI reference — 셸 명령과 플래그](https://code.claude.com/docs/en/cli-reference)
- [Troubleshoot installation and login](https://code.claude.com/docs/en/troubleshoot-install)
- [Claude 요금제](https://claude.com/pricing)
