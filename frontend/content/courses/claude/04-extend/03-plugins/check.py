"""team-standards 플러그인과 마켓플레이스, push 가드 훅을 검사한다."""

import json
import re
import sys
from pathlib import Path

from hublab.check import fail, frontmatter, load_json, ok, read, run

ROOT = Path("exercise/plugins/team-standards")
MANIFEST = ROOT / ".claude-plugin/plugin.json"
MARKET = Path("exercise/.claude-plugin/marketplace.json")
SKILL = ROOT / "skills/pr-checklist/SKILL.md"
AGENT = ROOT / "agents/reviewer.md"
HOOKS = ROOT / "hooks/hooks.json"
GUARD = ROOT / "hooks/guard_push.py"

manifest = load_json(str(MANIFEST))
if not isinstance(manifest, dict):
    fail("plugin.json 의 최상위는 객체여야 합니다")
if manifest.get("name") != "team-standards":
    fail("plugin.json 의 name 은 team-standards 여야 합니다")
if manifest.get("version") != "0.1.0":
    fail("plugin.json 의 version 은 0.1.0 이어야 합니다")
if not re.fullmatch(r"\d+\.\d+\.\d+", str(manifest.get("version", ""))):
    fail("version 은 semver(예: 0.1.0)여야 합니다")
desc = manifest.get("description")
if not isinstance(desc, str) or len(desc.strip()) < 30:
    fail("plugin.json 의 description 을 30자 이상으로 쓰세요")
author = manifest.get("author")
if not isinstance(author, dict) or not str(author.get("name", "")).strip():
    fail('author 는 {"name": "..."} 객체여야 합니다')
keywords = manifest.get("keywords")
if not isinstance(keywords, list) or len([k for k in keywords if str(k).strip()]) < 2:
    fail("keywords 에 문자열을 2개 이상 넣으세요")

market = load_json(str(MARKET))
if not isinstance(market, dict):
    fail("marketplace.json 의 최상위는 객체여야 합니다")
if market.get("name") != "orders-marketplace":
    fail("마켓플레이스 name 은 orders-marketplace 여야 합니다")
mdesc = market.get("description")
if not isinstance(mdesc, str) or len(mdesc.strip()) < 20 or "TODO" in mdesc:
    fail("마켓플레이스 description 을 20자 이상으로 쓰세요. /plugin 목록에서 보입니다")
owner = market.get("owner")
if not isinstance(owner, dict) or not owner.get("name") or not owner.get("email"):
    fail("마켓플레이스 owner 에 name 과 email 이 필요합니다")
plugins = market.get("plugins")
if not isinstance(plugins, list) or len(plugins) != 1:
    fail("marketplace.json 의 plugins 는 team-standards 항목 하나여야 합니다")
entry = plugins[0]
if not isinstance(entry, dict) or entry.get("name") != "team-standards":
    fail("마켓플레이스 항목의 name 은 team-standards 여야 합니다")
if entry.get("source") != "./plugins/team-standards":
    fail('source 는 "./plugins/team-standards" 여야 합니다. 마켓플레이스 루트 기준 상대 경로입니다')
if entry.get("version") != manifest.get("version"):
    fail("마켓플레이스 항목의 version 이 plugin.json 과 다릅니다")
for key in ("description", "category", "tags"):
    if not entry.get(key):
        fail(f"마켓플레이스 항목에 {key} 가 없습니다")
if not (Path("exercise") / entry["source"].removeprefix("./")).is_dir():
    fail("source 가 가리키는 플러그인 폴더가 없습니다")

raw_skill = read(str(SKILL))
if "TODO" in raw_skill:
    fail("pr-checklist/SKILL.md 에 TODO 가 남아 있습니다")
meta, body = frontmatter(str(SKILL))
if meta.get("name") != "pr-checklist":
    fail("스킬 name 은 pr-checklist 여야 합니다")
sdesc = meta.get("description")
if not isinstance(sdesc, str) or len(sdesc.strip()) < 30:
    fail("스킬 description 을 30자 이상으로 쓰세요")
if "PR" not in sdesc:
    fail("스킬 description 에 'PR' 이 없습니다")
if "체크" not in sdesc:
    fail("스킬 description 에 '체크' 가 없습니다")
bullets = [line for line in body.splitlines() if re.match(r"^\s*[-*]\s+\S", line)]
if len(bullets) < 4:
    fail(f"체크리스트 항목이 {len(bullets)}개입니다. 4개 이상으로 쓰세요")
for keyword in ("테스트", "보안", "릴리스 노트"):
    if keyword not in body:
        fail(f"체크리스트에 '{keyword}' 항목이 없습니다")

raw_agent = read(str(AGENT))
if "TODO" in raw_agent:
    fail("reviewer.md 에 TODO 가 남아 있습니다")
ameta, abody = frontmatter(str(AGENT))
if ameta.get("name") != "reviewer":
    fail("에이전트 name 은 reviewer 여야 합니다")
adesc = ameta.get("description")
if not isinstance(adesc, str) or len(adesc.strip()) < 30 or "리뷰" not in adesc:
    fail("에이전트 description 은 30자 이상이며 '리뷰'를 포함해야 합니다")
tools = {part.strip() for part in str(ameta.get("tools", "")).split(",") if part.strip()}
if tools != {"Read", "Grep", "Glob"}:
    fail(f"reviewer 의 tools 는 Read, Grep, Glob 정확히 세 개여야 합니다. 지금은 {sorted(tools)}")
if ameta.get("model") not in {"sonnet", "inherit"}:
    fail("reviewer 의 model 은 sonnet 또는 inherit 이어야 합니다")
if len(abody.strip()) < 100:
    fail("reviewer 본문이 100자 미만입니다")
for keyword in ("파일:줄", "수정하지"):
    if keyword not in abody:
        fail(f"reviewer 본문에 '{keyword}' 지시가 없습니다")

hooks = load_json(str(HOOKS))
if not isinstance(hooks, dict) or not isinstance(hooks.get("hooks"), dict):
    fail("hooks.json 에 hooks 객체가 없습니다")
groups = hooks["hooks"].get("PreToolUse")
if not isinstance(groups, list) or not groups:
    fail("hooks.json 에 PreToolUse 그룹이 없습니다")
commands: list[str] = []
for group in groups:
    if not isinstance(group, dict):
        fail("PreToolUse 그룹은 객체여야 합니다")
    if group.get("matcher") != "Bash":
        fail(f'PreToolUse matcher 는 "Bash" 여야 합니다. 지금은 {group.get("matcher")!r}')
    for hook in group.get("hooks") or []:
        if isinstance(hook, dict) and hook.get("type") == "command":
            commands.append(str(hook.get("command", "")))
if not commands:
    fail("PreToolUse 에 type: command 훅이 없습니다")
command = " ".join(commands)
if "${CLAUDE_PLUGIN_ROOT}/hooks/guard_push.py" not in command:
    fail("훅 명령이 ${CLAUDE_PLUGIN_ROOT}/hooks/guard_push.py 를 참조해야 합니다")
if "python3" not in command:
    fail("훅 명령이 python3 로 스크립트를 실행해야 합니다")
if "CLAUDE_PROJECT_DIR" in command:
    fail("플러그인 훅에서 $CLAUDE_PROJECT_DIR 를 쓰면 설치된 플러그인의 스크립트를 찾지 못합니다")

raw_guard = read(str(GUARD))
if "TODO" in raw_guard:
    fail("guard_push.py 에 TODO 가 남아 있습니다")


def call(cmd: str) -> tuple[int, str]:
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": cmd}}
    result = run([sys.executable, str(GUARD)], input=json.dumps(payload))
    return result.returncode, result.stdout.strip()


DENY = ["git push origin main", "git push", "git push --force origin main"]
ALLOW = ["git push --dry-run origin main", "git status", "npm test", "echo git push"]
for cmd in DENY:
    code, out = call(cmd)
    if code != 0:
        fail(f"guard_push.py 가 {cmd!r} 에서 종료 코드 {code} 로 끝났습니다")
    if not out:
        fail(f"guard_push.py 가 {cmd!r} 를 막지 않았습니다")
    try:
        data = json.loads(out)
        specific = data["hookSpecificOutput"]
        if specific["permissionDecision"] != "deny":
            fail(f"{cmd!r} 의 permissionDecision 은 deny 여야 합니다")
        if not str(specific.get("permissionDecisionReason", "")).strip():
            fail(f"{cmd!r} 의 deny 이유가 비어 있습니다")
    except (json.JSONDecodeError, KeyError, TypeError):
        fail(f"guard_push.py 의 출력이 hookSpecificOutput JSON 이 아닙니다: {out[:300]}")
for cmd in ALLOW:
    code, out = call(cmd)
    if code != 0:
        fail(f"guard_push.py 가 {cmd!r} 에서 종료 코드 {code} 로 끝났습니다")
    if out:
        fail(f"guard_push.py 가 {cmd!r} 를 막았습니다. --dry-run 과 일반 명령은 통과해야 합니다")

ok()
