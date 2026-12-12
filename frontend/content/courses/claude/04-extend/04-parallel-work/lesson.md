---
title: "병렬 작업 — worktree와 백그라운드"
summary: "하나의 저장소에서 여러 작업을 동시에 진행하는 법을 배웁니다. git worktree로 작업 공간과 브랜치를 나누고, Claude Code의 백그라운드 세션·에이전트·셸을 활용하며, 의존 관계와 파일 충돌을 고려해 웨이브와 병합 순서를 계획합니다. 마지막에는 작업 목록에서 병렬 실행 계획을 계산하는 코드를 작성합니다."
duration: 55
level: 중급
tags: [claude-code, git-worktree, parallel, background, coordination]
requiresKey: false
objectives:
  - git worktree의 동작과 브랜치·작업 디렉터리 격리를 설명할 수 있다
  - Claude Code의 worktree 세션과 백그라운드 작업을 구분해 사용할 수 있다
  - 작업 의존 관계와 파일 충돌로 병렬 웨이브를 계산할 수 있다
  - 여러 세션의 병합 순서와 통합 검증 절차를 설계할 수 있다
  - 병렬 작업의 비용·충돌·정리 문제를 판단해 세션 수를 조절할 수 있다
---

## 왜 필요한가요?

기능 A의 테스트가 8분 걸립니다. 그동안 기능 B의 코드를 읽고 싶지만, 같은 작업 디렉터리에서 파일을 고치면 A의 테스트가 보는 코드가 바뀝니다. 브랜치를 바꾸면 A의 실행이 깨지고, stash는 쌓여 갑니다. 결국 한 가지 일이 끝날 때까지 다른 일은 기다립니다.

사람이 여러 명이면 저장소를 각자 클론합니다. 한 사람이 여러 작업을 병렬로 하려면 같은 발상이 필요합니다. **작업 공간을 나누는 것**입니다. git의 **worktree**가 그것을 해 줍니다. 하나의 저장소 객체를 공유하면서, 작업 디렉터리와 체크아웃 브랜치만 여러 개 가집니다.

```mermaid
flowchart LR
    R["공유 .git<br/>객체·브랜치"] --> W1["worktree A<br/>feat/refund"]
    R --> W2["worktree B<br/>fix/retry"]
    R --> W3["worktree C<br/>chore/deps"]
    W1 -->|테스트·커밋| M["통합 브랜치"]
    W2 -->|테스트·커밋| M
    W3 -->|테스트·커밋| M
```

Claude Code도 이 위에서 움직입니다. 세션을 worktree에 격리하고, 셸 명령과 에이전트를 백그라운드로 돌릴 수 있습니다. 하지만 **병렬성은 공짜가 아닙니다.** 같은 파일을 두 곳에서 고치면 병합 충돌이 나고, 포트·데이터베이스·환경 변수가 서로를 덮습니다. 이 강의는 "무엇을 동시에 해도 되는가"를 계획하는 데 초점을 둡니다.

## 핵심 개념 1: git worktree의 동작

일반적인 클론은 `.git` 디렉터리와 작업 파일을 함께 가집니다. worktree는 **하나의 `.git`을 공유**하고, 추가 작업 디렉터리에는 `.git` 파일(디렉터리가 아님)이 그 위치를 가리킵니다.

```bash
# 현재 저장소에 새 작업 디렉터리와 브랜치를 만든다
git worktree add ../orders-refund -b feat/refund
git worktree add ../orders-retry -b fix/retry

git worktree list
# /repo              abc1234 [main]
# /orders-refund     def5678 [feat/refund]
# /orders-retry      9876543 [fix/retry]

# 작업이 끝나면 제거
git worktree remove ../orders-refund
git worktree prune
```

중요한 성질입니다.

- **브랜치는 한 worktree에서만 체크아웃됩니다.** 같은 브랜치를 두 곳에서 동시에 체크아웃하려 하면 git이 거부합니다. 그래서 작업마다 브랜치를 만듭니다.
- **커밋·객체·원격 설정은 공유합니다.** 한 worktree에서 커밋한 객체를 다른 worktree에서도 볼 수 있습니다.
- **인덱스와 작업 파일은 분리됩니다.** A에서 파일을 고쳐도 B의 작업 디렉터리는 바뀌지 않습니다.
- **삭제는 작업이 끝난 뒤에.** `git worktree remove`는 커밋하지 않은 변경이 있으면 거부합니다. 강제로 지우면 작업이 사라집니다.
- **디스크를 더 씁니다.** `node_modules`, 빌드 캐시, 가상환경은 worktree마다 따로 필요할 수 있습니다.

> [!WARNING]
> worktree는 **같은 저장소의 브랜치**를 나눕니다. 서로 다른 저장소를 섞거나, 같은 브랜치를 여러 세션에서 동시에 고치는 용도가 아닙니다. 후자는 마지막에 쓴 쪽이 이기는 덮어쓰기를 만듭니다.

## 핵심 개념 2: Claude Code에서 worktree 쓰기

Claude Code는 세션을 worktree에 격리하는 기능을 제공합니다. 저장소 루트에서 `-w`/`--worktree`로 시작하면, 세션 전용 worktree를 만들고 그 안에서 작업합니다.

```bash
claude --worktree refund
claude -w fix-retry --tmux
```

`--tmux`는 worktree 세션을 tmux 창에서 열어, 여러 세션을 전환하며 볼 때 유용합니다. worktree 이름을 생략하면 자동으로 붙습니다.

▶ 오른쪽 IDE의 `examples/01_git_worktree.py` 를 실행해 보세요. 임시 저장소에 worktree 두 개를 만들고, 각 작업 디렉터리의 브랜치와 파일이 분리되는 모습을 확인합니다.

백그라운드 세션은 터미널을 붙잡지 않고 일을 계속합니다.

```bash
claude --bg "환불 테스트가 통과하도록 고쳐 줘"
claude agents                 # 실행 중·완료된 백그라운드 세션 목록
claude attach <id>            # 세션에 붙어 대화 보기
claude logs <id>              # 최근 출력
claude stop <id>              # 중지
claude rm <id>                # 안전하면 worktree까지 정리
```

세션 안에서는 셸 명령을 백그라운드로 보낼 수 있습니다. 긴 테스트·빌드·개발 서버가 대표적입니다.

- Bash 도구의 `run_in_background`로 실행하면 즉시 제어가 돌아오고, 출력은 파일에 쌓입니다.
- 실행 중인 명령을 `Ctrl+B`로 백그라운드로 보낼 수 있습니다.
- `/bashes`로 이 세션의 백그라운드 셸 목록과 출력을 확인합니다.
- 백그라운드 작업이 끝나면 알림이 옵니다. 그 전에는 "끝났다"고 가정하지 않습니다.

서브에이전트에도 worktree 격리를 줄 수 있습니다. 정의에 `isolation: worktree`를 쓰면 임시 worktree에서 실행되고, 끝나면 정리됩니다. 여러 에이전트가 같은 체크아웃에서 파일을 동시에 고치는 사고를 막습니다. `/batch`처럼 여러 작업을 한꺼번에 돌리는 기능도 각 작업을 격리된 worktree에서 실행합니다.

> [!NOTE]
> 백그라운드 작업은 **같은 파일을 고치지 않을 때**만 안전합니다. 테스트 실행과 코드 편집을 동시에 하면, 테스트가 보는 코드가 실행 중에 바뀝니다. 백그라운드에는 읽기·검증·긴 실행을 맡기고, 편집은 한 곳에서 합니다.

## 핵심 개념 3: 무엇을 병렬로 해도 되는가

병렬화의 첫 질문은 "작업이 독립적인가"입니다. 두 작업이 같은 파일을 건드리거나, 한쪽 결과가 다른 쪽 입력이면 동시에 하면 안 됩니다.

| 관계 | 예 | 처리 |
|---|---|---|
| 독립 | 문서 수정 + 다른 모듈의 버그 수정 | 동시에 가능 |
| 같은 파일 | 두 기능이 같은 `router.ts` 수정 | 순차 또는 파일 분리 |
| 의존 | 스키마 변경 후 API 변경 | 스키마 먼저 |
| 공유 자원 | 같은 DB·포트·lockfile | 자원을 나누거나 순차 |

작업을 **웨이브(wave)**로 나눕니다. 같은 웨이브의 작업은 서로 의존하지 않고 파일도 겹치지 않습니다. 다음 웨이브는 앞 웨이브가 끝난 뒤 시작합니다.

```text
wave 1: schema-migration
wave 2: repository, api-handler      (서로 다른 파일)
wave 3: integration-test
wave 4: docs
```

파일 소유권을 미리 정하는 것도 효과적입니다. "이번 작업에서 `src/orders/repository.py`는 A만, `src/orders/api.py`는 B만 고친다"처럼 경계를 정합니다. 공유 파일이 꼭 필요하면 한 사람이 먼저 고치고, 다른 사람은 그 뒤에 rebase합니다.

> [!TIP]
> 작업 계획을 `PLAN.md`에 적고 worktree마다 같은 파일을 봅니다. "내 작업의 파일 목록"과 "다른 작업의 파일 목록"이 겹치는지 눈으로 확인할 수 있습니다. 계획이 바뀌면 파일도 갱신합니다.

## 핵심 개념 4: 병합 순서와 통합 검증

worktree에서 각자 커밋했다면, 마지막에는 합쳐야 합니다. 병합 순서는 **의존 관계의 역순**입니다. 스키마 변경이 먼저, 그 위의 API가 다음, 통합 테스트가 마지막입니다.

```bash
# 통합 브랜치에서 각 작업을 순서대로 병합
git switch main
git pull
git merge --no-ff feat/schema
git merge --no-ff feat/repository
git merge --no-ff feat/api
```

각 단계마다 테스트를 돌립니다. 마지막에만 돌리면, 어느 병합에서 깨졌는지 알기 어렵습니다. 충돌이 나면 **그 worktree에서** rebase해 해결합니다.

```bash
cd ../orders-refund
git fetch origin
git rebase origin/main
# 충돌 해결 후
git rebase --continue
```

rebase는 커밋 해시를 바꿉니다. 이미 공유한 브랜치를 rebase했다면 force push가 필요하고, 다른 사람의 작업을 덮을 수 있습니다. 혼자 쓰는 feature 브랜치에서만 습관적으로 rebase하고, 공유 브랜치는 merge를 씁니다.

### 충돌이 났을 때

충돌은 "계획이 틀렸다"는 신호입니다. 당황해서 한쪽을 통째로 선택하지 말고, 다음 순서로 처리합니다.

1. **멈추고 범위를 확인합니다.** 충돌 파일이 계획에 있던 공유 파일인지, 예상 밖의 파일인지 봅니다.
2. **양쪽 의도를 읽습니다.** 두 변경이 각각 무엇을 하려는지 커밋 메시지와 diff로 확인합니다.
3. **작은 단위로 해결합니다.** 한 번에 한 파일씩, 테스트 가능한 상태로 합칩니다.
4. **다시 검증합니다.** 충돌 해결은 새로운 변경입니다. 단위 테스트와 타입 검사를 다시 돌립니다.
5. **기록합니다.** 왜 이렇게 합쳤는지 커밋 메시지에 남깁니다. 다음 사람이 같은 충돌을 반복하지 않습니다.

예상 밖의 파일에서 충돌이 반복되면 파일 소유권을 다시 나눕니다. 같은 파일을 두 작업이 계속 건드린다면, 병렬화가 잘못된 것입니다. 한 작업으로 합치거나 순서를 정합니다.

통합 검증은 다음을 포함합니다.

- 각 worktree의 단위 테스트
- 병합 후 전체 테스트·타입 검사·린트
- 실제 앱 실행(가능하면 브라우저까지)
- 마이그레이션·환경 변수·설정 파일의 일관성

## 핵심 개념 5: 자원과 환경을 나누기

코드가 겹치지 않아도 실행 환경이 겹치면 문제가 됩니다.

| 자원 | 충돌 | 대응 |
|---|---|---|
| 포트 | 두 개발 서버가 3000을 씀 | worktree마다 `PORT` 지정 |
| 데이터베이스 | 같은 DB를 마이그레이션 | worktree별 DB 이름·스키마 |
| `.env` | 한쪽이 다른 값을 씀 | 로컬 env 파일, 비밀은 공유 금지 |
| lockfile | 동시에 `install` | 한 번만 실행하거나 순차 |
| 캐시 | 같은 빌드 캐시를 덮음 | 캐시 디렉터리 분리 |
| 로그 | 같은 파일에 섞임 | 세션·worktree별 로그 파일 |

worktree마다 `node_modules`를 새로 설치하면 시간과 디스크가 듭니다. pnpm처럼 공유 저장소를 쓰는 패키지 매니저는 도움이 되지만, 네이티브 모듈은 여전히 별도 빌드가 필요할 수 있습니다. "설치 비용"을 병렬화 이득에 포함해 판단합니다.

## 핵심 개념 6: 세션 수를 조절한다

병렬 세션이 많다고 빨라지지 않습니다. 사람의 주의, CPU·메모리, API 비용, 병합 비용이 함께 늘어납니다.

- **2~3개가 대부분의 상한입니다.** 사람은 한 번에 두세 개의 흐름을 추적할 수 있습니다.
- **긴 실행은 백그라운드로, 편집은 한 곳에서.** 테스트·빌드·로그 수집은 병렬 이득이 크고, 코드 편집은 충돌 위험이 큽니다.
- **의존 작업은 직렬로.** "스키마 → API → UI"를 동시에 시작하면 세 번 기다리는 대신 세 번 충돌합니다.
- **비용을 봅니다.** 각 세션은 별도 모델 호출입니다. `/usage`와 세션 비용을 확인합니다.
- **정리 시간을 포함합니다.** worktree 삭제, 브랜치 정리, 포트 회수까지가 작업입니다.

## 예시: 환불 기능과 재시도 버그를 함께 처리하기

두 작업이 있다고 해 봅시다. 환불 기능은 `refund.py`, `refund_test.py`, `api.py`를 건드리고, 재시도 버그는 `retry.py`, `retry_test.py`를 건드립니다. `api.py`는 환불 기능만 수정합니다. 파일이 겹치지 않으므로 병렬로 진행할 수 있습니다.

```bash
git worktree add ../orders-refund -b feat/refund
git worktree add ../orders-retry -b fix/retry

cd ../orders-refund && claude -w refund
# 다른 터미널
cd ../orders-retry && claude -w retry
```

환불 worktree에서는 테스트를 백그라운드로 돌립니다.

```text
> pytest tests/orders/test_refund.py 를 백그라운드로 실행하고,
  끝나면 실패 목록만 요약해 줘.
```

재시도 worktree에서는 로그를 읽으며 원인을 좁힙니다. 두 세션 모두 상대 worktree의 파일을 보지 않으므로, 테스트가 서로의 편집에 흔들리지 않습니다.

두 작업이 끝나면 통합 세션을 하나 엽니다. `main`에서 환불을 먼저 병합하고 테스트, 그다음 재시도를 병합하고 전체 테스트를 돌립니다. `api.py`는 환불 쪽에서만 바뀌었으므로 충돌이 나지 않아야 합니다. 충돌이 난다면 계획에서 놓친 공유 파일이 있었다는 신호입니다.

```bash
git switch main && git pull
git merge --no-ff feat/refund && pytest
git merge --no-ff fix/retry && pytest
git worktree remove ../orders-refund
git worktree remove ../orders-retry
```

이 흐름에서 병렬화한 것은 **테스트 실행과 독립된 파일 편집**입니다. 같은 파일을 고치는 두 작업을 동시에 돌리지는 않았습니다. 병렬성의 이득은 대기 시간에서 나오고, 위험은 공유 자원에서 나온다는 점을 기억합니다.

## 실무에서는

**작업마다 브랜치와 worktree를 하나씩.** 이름은 `feat/refund`, `fix/retry`처럼 목적이 드러나게 짓습니다. worktree 경로도 `../orders-refund`처럼 저장소 이름과 작업을 포함합니다.

**세션을 시작하기 전에 계획을 씁니다.** 작업 목록, 의존 관계, 건드릴 파일, 검증 명령을 적습니다. 이 계획이 없으면 두 세션이 같은 파일을 고치고, 나중에 누가 무엇을 했는지 모릅니다.

**백그라운드 출력을 확인합니다.** `run_in_background`의 출력은 파일에 쌓입니다. 완료 알림을 받은 뒤에도 마지막 줄만 보지 말고 종료 코드와 실패 로그를 확인합니다.

**worktree를 정리합니다.** `git worktree list`로 남은 것을 보고, 끝난 것은 `git worktree remove`로 지웁니다. `git worktree prune`은 사라진 디렉터리의 기록을 정리합니다. 오래된 worktree는 디스크와 브랜치를 어지럽힙니다.

**통합 담당을 정합니다.** 여러 세션의 결과를 합치는 세션 하나를 둡니다. 통합 세션은 코드를 새로 쓰지 않고, 병합·테스트·충돌 해결만 합니다.

**대화가 아니라 커밋으로 소통합니다.** worktree 사이에는 채팅 기록이 공유되지 않습니다. 결정과 이유를 커밋 메시지와 PR 설명에 남기면, 다른 세션이 코드와 기록을 보고 맥락을 복원할 수 있습니다.

**흔한 실패 패턴**을 정리합니다.

- **같은 브랜치를 두 worktree에서**: git이 거부하거나, 우회하면 덮어쓰기가 납니다.
- **같은 파일을 동시에 편집**: 병합 충돌과 논리 충돌이 납니다.
- **테스트 실행 중 코드 편집**: 테스트가 일관되지 않은 코드를 봅니다.
- **worktree 방치**: 디스크·브랜치·포트가 쌓입니다.
- **모든 작업을 백그라운드로**: 결과를 기다리는 동안 다른 일을 벌려 추적이 어려워집니다.

## 과제

오른쪽 IDE의 `exercise.py`를 완성하세요. 작업 목록에서 병렬 실행 계획을 계산합니다.

- `plan_waves(tasks)`: 의존 관계와 파일 충돌을 고려해 웨이브 목록을 반환
- `branch_name(task_id, prefix="feat")`: 브랜치 이름 생성
- `merge_order(waves)`: 병합 순서로 평탄화

작업은 `{"id": str, "deps": [str], "files": [str]}` 형태입니다. 같은 웨이브의 작업은 의존하지 않고 파일도 겹치지 않아야 합니다. 파일 경로는 같거나 한쪽이 다른 쪽의 상위 디렉터리면 충돌로 봅니다.

자가 채점이 다음을 확인합니다.

- 의존 관계만 있을 때의 웨이브
- 파일 충돌이 웨이브를 나누는지
- 순환 의존·없는 의존·중복 ID가 `ValueError`인지
- 디렉터리 접두사 충돌
- 브랜치 이름의 소문자·하이픈·길이 제한

## 정리

- git worktree는 하나의 `.git`을 공유하며 작업 디렉터리와 브랜치를 분리합니다. 브랜치는 한 worktree에서만 체크아웃됩니다.
- Claude Code는 `--worktree`로 세션을 격리하고, `--bg`·`run_in_background`·`Ctrl+B`로 긴 작업을 백그라운드에 둡니다.
- 병렬화는 의존 관계와 파일 충돌로 결정합니다. 같은 웨이브는 독립적이고 파일이 겹치지 않아야 합니다.
- 병합은 의존의 역순으로 하고, 단계마다 테스트합니다. 충돌은 해당 worktree에서 해결합니다.
- 포트·DB·env·lockfile 같은 실행 자원도 나눕니다.
- 세션은 2~3개로 제한하고, 정리와 비용까지 계획합니다. 병렬화는 대기 시간을 줄이는 도구이지, 생각보다 많은 일을 동시에 떠안는 도구가 아닙니다.

## 다음 강의 예고

다음 강의 [IDE·브라우저·데스크톱 통합](/courses/claude/04-extend/05-ide-browser)에서는 터미널 밖의 표면을 작업 흐름에 넣습니다. VS Code·JetBrains의 diff와 선택 컨텍스트, Chrome으로 UI를 직접 확인하는 법, 데스크톱 앱의 computer use를 다룹니다.

## 더 읽을거리

- [git worktree documentation](https://git-scm.com/docs/git-worktree)
- [Claude Code CLI reference — --worktree, --bg, agents](https://code.claude.com/docs/en/cli-reference)
- [Common workflows — parallel sessions](https://code.claude.com/docs/en/common-workflows)
- [Manage costs — parallel sessions and subagents](https://code.claude.com/docs/en/costs)
- [Best practices — parallel sessions](https://code.claude.com/docs/en/best-practices)
