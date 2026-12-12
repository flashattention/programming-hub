"""/release-notes 스킬을 검사한다.

1) SKILL.md 프런트매터: 필드 이름·값, description 길이와 문구, 수동 전용, 인자
2) allowed-tools: 본문의 명령에는 일치하고 다른 명령에는 일치하지 않는지 (Bash 규칙 매칭은 권한 강의와 같은 규칙)
3) 번들 스크립트: 여러 커밋 목록으로 실제 실행해 출력과 종료 코드를 비교
"""

import re
import sys

from hublab.check import fail, frontmatter, ok, read, run

SKILL = "exercise/.claude/skills/release-notes"
SKILL_DIR = "/repo/.claude/skills/release-notes"  # 실제 세션에서 ${CLAUDE_SKILL_DIR} 가 펼쳐질 경로라고 가정
raw = read(f"{SKILL}/SKILL.md")
if "TODO" in raw:
    fail("SKILL.md 에 아직 TODO 가 남아 있습니다")
if not raw.startswith("---"):
    fail("SKILL.md 의 첫 줄이 '---' 여야 프런트매터로 읽힙니다")
meta, body = frontmatter(f"{SKILL}/SKILL.md")

# ---------------------------------------------------------------- 1. 프런트매터
KNOWN = {"name", "description", "when_to_use", "argument-hint", "arguments", "disable-model-invocation", "user-invocable",
         "allowed-tools", "disallowed-tools", "model", "effort", "context", "agent", "background", "hooks", "paths", "shell",
         "metadata", "license", "compatibility"}
for key in meta:
    if key not in KNOWN:
        fail(f"'{key}' 는 SKILL.md 프런트매터 필드가 아닙니다. Claude Code 는 모르는 필드를 오류 없이 무시하므로 오타가 그대로 묻힙니다 (하이픈 확인)")

if meta.get("name") != "release-notes":
    fail("name 을 release-notes 로 두세요")


def truthy(v) -> bool:
    return v is True or (isinstance(v, (str, int)) and str(v).lower() in {"true", "yes", "on", "1"})


desc = meta.get("description")
if not isinstance(desc, str) or len(desc.strip()) < 30:
    fail("description 이 없거나 너무 짧습니다. 무엇을 하는지와 언제 쓰는지를 함께 쓰세요")
if not re.search(r"릴리스 노트|changelog", desc, flags=re.I):
    fail("description 에 사용자가 실제로 쓸 단어('릴리스 노트' 또는 'CHANGELOG')를 넣으세요")
if not re.search(r"때|요청|when", desc + str(meta.get("when_to_use", "")), flags=re.I):
    fail("description 에 '언제' 쓰는지가 없습니다. 예: '…를 요청할 때 사용'")
combined = desc + (" " + str(meta["when_to_use"]) if meta.get("when_to_use") else "")
if len(combined) > 1536:
    fail(f"description + when_to_use 가 {len(combined)}자입니다. 스킬 목록에서 1,536자로 잘립니다")
if "<" in combined or ">" in combined:
    fail("description 에 < > 를 쓰면 &lt; &gt; 로 보입니다. [version] 처럼 대괄호를 쓰세요")

if not truthy(meta.get("disable-model-invocation")):
    fail("릴리스 시점은 사람이 정합니다. disable-model-invocation: true 로 Claude 가 스스로 호출하지 못하게 하세요")
if "user-invocable" in meta and not truthy(meta["user-invocable"]):
    fail("user-invocable: false 면 사람이 /release-notes 로 부를 수 없습니다")

args = meta.get("arguments")
args = args.split() if isinstance(args, str) else args
if not isinstance(args, list) or not args or args[0] != "version":
    fail("arguments 에 이름 붙은 인자 version 을 선언하세요. 예: arguments: [version]")
if str(meta.get("argument-hint", "")).strip() != "[version]":
    fail('argument-hint 를 "[version]" 으로 두세요')

# ---------------------------------------------------------------- 2. 본문
if len(raw.splitlines()) > 500:
    fail("SKILL.md 는 500줄 이하로 유지하세요. 자세한 내용은 보조 파일로")
if '"${CLAUDE_SKILL_DIR}/scripts/collect_changes.py"' not in body:
    fail('본문에서 스크립트를 "${CLAUDE_SKILL_DIR}/scripts/collect_changes.py" 로 참조하세요 (따옴표 포함). 작업 디렉터리가 어디든 같은 파일을 가리킵니다')
if "$version" not in body:
    fail("본문의 버전 자리를 $version 으로 쓰세요")
if not re.search(r"(커밋|푸시|push|commit)[^\n]*(하지 않|하지 말|않는다|금지)", body, flags=re.I):
    fail("본문에 커밋·푸시는 하지 않는다는 지시를 넣으세요")

# ---------------------------------------------------------------- 3. allowed-tools 판정
tools = meta.get("allowed-tools")
if isinstance(tools, str):
    tools = re.findall(r"[A-Za-z_][\w-]*(?:\([^()]*\))?", tools)
if not isinstance(tools, list) or not tools:
    fail("allowed-tools 가 없습니다")
bash_bodies = []
for t in tools:
    m = re.fullmatch(r"\s*Bash(?:\((.*)\))?\s*", str(t), flags=re.S)
    if m:
        bash_bodies.append(m.group(1))
if any(b in (None, "*") for b in bash_bodies):
    fail("allowed-tools 에 맨 Bash(또는 Bash(*))가 있습니다. 그 턴의 모든 셸 명령을 묻지 않고 실행합니다")
bash_bodies = [b.replace("${CLAUDE_SKILL_DIR}", SKILL_DIR).replace("${CLAUDE_PROJECT_DIR}", "/repo") for b in bash_bodies]


def rule_matches(rule: str, command: str) -> bool:
    if rule.endswith(":*"):
        rule = rule[:-2] + " *"
    if re.fullmatch(".*".join(re.escape(p) for p in rule.split("*")), command, flags=re.S):
        return True
    return rule.count("*") == 1 and rule.endswith(" *") and command == rule[:-2]


def allowed(command: str) -> bool:
    subs = [s.strip() for s in re.split(r"&&|\|\||;|\||\n", command) if s.strip()]
    return all(any(rule_matches(r, s) for r in bash_bodies) for s in subs)


script_cmd = f'python3 "{SKILL_DIR}/scripts/collect_changes.py"'
MUST = [
    "git describe --tags --abbrev=0",
    "git log --format=%s v1.3.0..HEAD",
    "git log --format=%s v2.0.0..HEAD",
    f"{script_cmd} 1.4.0",
    f"{script_cmd} v2.10.3",
    f"git log --format=%s v1.3.0..HEAD | {script_cmd} 1.4.0",
]
MUST_NOT = [
    "git push origin v1.4.0",
    "git commit -am 'release v1.4.0'",
    "git tag v1.4.0",
    'python3 -c "import os; os.remove(\'CHANGELOG.md\')"',
    "python3 /tmp/other_script.py 1.4.0",
    f"{script_cmd} 1.4.0 && git push",
    "rm -rf CHANGELOG.md",
]
for c in MUST:
    if not allowed(c):
        fail(f"allowed-tools 가 이 명령을 허용하지 않아 프롬프트가 뜹니다: {c}\n   (파이프로 이은 명령은 각 부분이 모두 허용되어야 합니다)")
for c in MUST_NOT:
    if allowed(c):
        fail(f"allowed-tools 가 너무 넓어 이 명령까지 묻지 않고 실행됩니다: {c}")

# ---------------------------------------------------------------- 4. 번들 스크립트 실행
script = f"{SKILL}/scripts/collect_changes.py"


def norm(text: str) -> str:
    return "\n".join(line.rstrip() for line in text.strip().splitlines())


CASES = [
    ("SCENARIO 예시", ["1.4.0"],
     "feat(orders): 부분 환불 API 추가\nfix: 주문 목록 페이지네이션 off-by-one 수정\nchore: 의존성 업데이트\n"
     "feat(payments)!: 금액 필드를 amount_cents 로 변경\nperf(orders): 주문 조회 쿼리에 인덱스 사용\n"
     "Merge branch 'main' into feat/refund\nfix: 주문 목록 페이지네이션 off-by-one 수정\n",
     "## v1.4.0\n\n### Breaking Changes\n- **payments**: 금액 필드를 amount_cents 로 변경\n\n### Features\n- **orders**: 부분 환불 API 추가\n\n"
     "### Fixes\n- 주문 목록 페이지네이션 off-by-one 수정\n\n### Performance\n- **orders**: 주문 조회 쿼리에 인덱스 사용"),
    ("변경 없음 + v 접두사", ["v2.0.1"],
     "chore: bump deps\ndocs: README 오타\nci: 캐시 키 변경\ntest: 환불 테스트 추가\n",
     "## v2.0.1\n\n- 사용자에게 보이는 변경 없음"),
    ("여러 Breaking, 순서 유지, 빈 구역 생략", ["3.0.0"],
     "refactor!: 모듈 이름 변경\nfix(api)!: v1 엔드포인트 제거\nfix(api): 404 응답 본문 수정\nfeature: 오타 타입은 버린다\n"
     "fix(api): 404 응답 본문 수정\nfeat!: 새 인증 방식\n",
     "## v3.0.0\n\n### Breaking Changes\n- 모듈 이름 변경\n- **api**: v1 엔드포인트 제거\n- 새 인증 방식\n\n### Fixes\n- **api**: 404 응답 본문 수정"),
]
for label, argv, stdin, expected in CASES:
    res = run([sys.executable, script, *argv], input=stdin)
    if res.returncode != 0:
        fail(f"[{label}] 스크립트가 종료 코드 {res.returncode} 로 끝났습니다: {res.stderr.strip()[-300:]}")
    if norm(res.stdout) != norm(expected):
        fail(f"[{label}] 출력이 다릅니다.\n--- 기대\n{expected}\n--- 실제\n{res.stdout.strip()}")

for label, argv in (("버전 인자 없음", []), ("버전 형식 오류", ["2.0"]), ("버전 형식 오류", ["release-1"])):
    res = run([sys.executable, script, *argv], input="feat: x\n")
    if res.returncode != 2:
        fail(f"[{label}] 인자 {argv} 에서 종료 코드 2 를 기대했지만 {res.returncode} 입니다")
    if not res.stderr.strip():
        fail(f"[{label}] 표준 오류에 사용법을 써 주세요")

ok()
