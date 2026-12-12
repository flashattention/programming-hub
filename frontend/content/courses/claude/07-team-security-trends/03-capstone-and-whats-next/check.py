"""캡스톤 산출물을 구조와 동작으로 검사한다.

CLAUDE.md · settings.json · protect.py · SKILL.md · 리뷰 워크플로를 확인하고,
보호 훅을 실제로 실행해 종료 코드가 기대와 같은지 본다.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys

from hublab.check import fail, frontmatter, load_json, load_yaml, ok, read

errors: list[str] = []


def err(message: str) -> None:
    errors.append(message)


# ---------------------------------------------------------------- 1. CLAUDE.md
claude_md = read("exercise/CLAUDE.md")
if "TODO" in claude_md:
    err("CLAUDE.md 에 TODO 가 남아 있습니다")
if not 300 <= len(claude_md) <= 5_000:
    err(f"CLAUDE.md 길이는 300~5,000자여야 합니다 (현재 {len(claude_md)}자)")
for heading in ("## 빌드", "## 테스트", "## 규칙"):
    if heading not in claude_md:
        err(f"CLAUDE.md 에 '{heading}' 구역이 없습니다")
for command in ("pnpm test", "pnpm lint", "pnpm tsc --noEmit"):
    if command not in claude_md:
        err(f"CLAUDE.md 에 '{command}' 명령이 없습니다")
for protected in (".env", "src/gen"):
    if protected not in claude_md:
        err(f"CLAUDE.md 의 규칙에 '{protected}' 이(가) 언급되지 않았습니다")

# ------------------------------------------------------------ 2. settings.json
settings = load_json("exercise/.claude/settings.json")
if not isinstance(settings, dict):
    fail("settings.json 의 최상위는 객체여야 합니다")
if settings.get("$schema") != "https://json.schemastore.org/claude-code-settings.json":
    err('"$schema" 를 https://json.schemastore.org/claude-code-settings.json 으로 두세요')

perms = settings.get("permissions")
if not isinstance(perms, dict):
    err("permissions 객체가 없습니다")
    perms = {}

required = {
    "deny": ["Read(.env)", "Read(secrets/**)", "Edit(src/gen/**)", "Bash(curl *)", "Bash(wget *)"],
    "ask": ["Bash(git push *)"],
    "allow": ["Bash(pnpm test *)", "Bash(pnpm lint)", "Bash(pnpm tsc --noEmit)", "Read"],
}
for kind, wanted in required.items():
    rules = perms.get(kind, [])
    if not isinstance(rules, list) or not all(isinstance(rule, str) for rule in rules):
        err(f"permissions.{kind} 는 문자열 목록이어야 합니다")
        continue
    for rule in wanted:
        if rule not in rules:
            err(f"permissions.{kind} 에 '{rule}' 이(가) 없습니다")
    for rule in rules:
        if rule in {"Bash", "*"}:
            err(f"permissions.{kind} 의 '{rule}' 은 너무 넓습니다")
        if re.match(r"^(Write|Grep|Glob)\(", rule):
            err(f"'{rule}' 는 아무것에도 일치하지 않습니다. 쓰기는 Edit(...), 검색은 Read(...)를 쓰세요")
if "defaultMode" in perms:
    err("permissions.defaultMode 는 이 과제에서 쓰지 않습니다")
for key, value in perms.items():
    if key not in {"allow", "ask", "deny"} and value in {"write", "write-all", "bypassPermissions"}:
        err(f"permissions.{key}: {value} 는 허용되지 않습니다")
if "dangerously-skip-permissions" in json.dumps(settings):
    err("--dangerously-skip-permissions 를 설정에 넣지 마세요")

hooks = settings.get("hooks")
pre = hooks.get("PreToolUse") if isinstance(hooks, dict) else None
if not isinstance(pre, list) or not pre:
    err("hooks.PreToolUse 가 없습니다")
    pre = []
hook_commands = []
for group in pre:
    if not isinstance(group, dict):
        continue
    matcher = str(group.get("matcher", ""))
    for hook in group.get("hooks", []):
        if isinstance(hook, dict) and "command" in hook:
            hook_commands.append((matcher, str(hook["command"])))
if not any("Edit" in matcher and "protect.py" in command for matcher, command in hook_commands):
    err("PreToolUse 에서 Edit 에 걸린 protect.py 훅을 찾지 못했습니다")

# -------------------------------------------------------------- 3. protect.py
hook_path = "exercise/.claude/hooks/protect.py"
read(hook_path)  # 없으면 fail
cases = [
    ({"tool_name": "Edit", "tool_input": {"file_path": ".env"}}, 2, ".env"),
    ({"tool_name": "Edit", "tool_input": {"file_path": "secrets/prod.pem"}}, 2, "secrets/"),
    ({"tool_name": "Write", "tool_input": {"file_path": "src/gen/models.ts"}}, 2, "src/gen/"),
    ({"tool_name": "Edit", "tool_input": {"file_path": "/repo/src/gen/deep/x.ts"}}, 2, "절대 경로의 src/gen/"),
    ({"tool_name": "Edit", "tool_input": {"file_path": "src/orders/api.py"}}, 0, "일반 소스"),
    ({"tool_name": "Edit", "tool_input": {}}, 0, "경로 없는 입력"),
    ({}, 0, "빈 객체"),
]
for payload, expected, label in cases:
    proc = subprocess.run(
        [sys.executable, hook_path],
        input=json.dumps(payload, ensure_ascii=False),
        capture_output=True,
        text=True,
        timeout=10,
    )
    if proc.returncode != expected:
        err(f"protect.py 가 {label} 에서 종료 코드 {expected} 대신 {proc.returncode} 를 냈습니다")

# ---------------------------------------------------------------- 4. SKILL.md
skill_path = "exercise/.claude/skills/release-check/SKILL.md"
meta, body = frontmatter(skill_path)
if meta.get("name") != "release-check":
    err("SKILL.md 의 name 은 release-check 여야 합니다")
description = str(meta.get("description", ""))
if len(description) < 30:
    err("SKILL.md 의 description 이 너무 짧습니다. 언제 쓰는지 30자 이상으로 쓰세요")
if "릴리스" not in description or not any(word in description for word in ("점검", "확인")):
    err("description 에 '릴리스'와 '점검' 또는 '확인'이 들어가야 합니다")
allowed = str(meta.get("allowed-tools", ""))
if "Read" not in allowed:
    err("allowed-tools 에 Read 가 없습니다")
if "Bash(pnpm test" not in allowed:
    err("allowed-tools 에 Bash(pnpm test *) 가 없습니다")
if "TODO" in body:
    err("SKILL.md 본문에 TODO 가 남아 있습니다")
steps = re.findall(r"^\s*\d+\.\s+\S", body, flags=re.M)
if len(steps) < 5:
    err(f"SKILL.md 본문에 번호 단계가 5개 이상 필요합니다 (현재 {len(steps)}개)")
for token in ("pnpm test", "pnpm tsc --noEmit"):
    if token not in body:
        err(f"SKILL.md 본문에 '{token}' 실행이 없습니다")
if not any(word in body for word in ("보고", "요약", "리포트")):
    err("SKILL.md 본문에 결과 보고·요약 단계가 없습니다")

# ------------------------------------------------------------------ 5. 워크플로
workflow = load_yaml("exercise/.github/workflows/claude-review.yml")
if not isinstance(workflow, dict):
    fail("워크플로 최상위는 YAML 매핑이어야 합니다")
on = workflow.get("on", workflow.get(True))
if not isinstance(on, dict):
    err("on 트리거가 없습니다")
    on = {}
if "pull_request_target" in on:
    err("pull_request_target 은 쓰지 마세요")
pr = on.get("pull_request")
if not isinstance(pr, dict):
    err("on.pull_request 트리거가 없습니다")
    pr = {}
types = pr.get("types", [])
for needed in ("opened", "synchronize"):
    if not isinstance(types, list) or needed not in types:
        err(f"pull_request.types 에 {needed} 가 없습니다")

wf_perms = workflow.get("permissions")
if not isinstance(wf_perms, dict):
    err("워크플로 permissions 는 매핑이어야 합니다")
    wf_perms = {}
for key, value in {"contents": "read", "pull-requests": "read", "issues": "read", "id-token": "write"}.items():
    if wf_perms.get(key) != value:
        err(f"workflow permissions.{key} 는 {value} 여야 합니다")
for key, value in wf_perms.items():
    if key not in {"contents", "pull-requests", "issues", "id-token"} and value in {"write", "write-all"}:
        err(f"workflow permissions.{key}: {value} 는 필요하지 않습니다")

jobs = workflow.get("jobs")
action = None
if not isinstance(jobs, dict):
    err("jobs 가 없습니다")
    jobs = {}
for job in jobs.values():
    if not isinstance(job, dict):
        continue
    if job.get("runs-on") != "ubuntu-latest":
        err("runs-on 은 ubuntu-latest 여야 합니다")
    for step in job.get("steps", []):
        if isinstance(step, dict) and str(step.get("uses", "")).startswith("anthropics/claude-code-action"):
            action = step
if action is None:
    err("anthropics/claude-code-action step 이 없습니다")
    action = {}
if not str(action.get("uses", "")).endswith("@v1"):
    err("Action 은 @v1 태그를 쓰세요")
with_ = action.get("with") if isinstance(action.get("with"), dict) else {}
if with_.get("anthropic_api_key") != "${{ secrets.ANTHROPIC_API_KEY }}":
    err("anthropic_api_key 는 Secrets 를 참조해야 합니다")
prompt = str(with_.get("prompt", ""))
if "TODO" in prompt or not any(word in prompt for word in ("리뷰", "검토")):
    err("prompt 에 TODO 없이 리뷰·검토 지시를 넣으세요")
args = str(with_.get("claude_args", ""))
if not re.search(r"--max-turns\s+6\b", args):
    err("claude_args 에 --max-turns 6 을 넣으세요")
if "Read" not in args:
    err("claude_args 의 --allowedTools 에 Read 를 넣으세요")
raw_workflow = read("exercise/.github/workflows/claude-review.yml")
if "write-all" in raw_workflow:
    err("permissions: write-all 을 쓰지 마세요")
if "dangerously-skip-permissions" in raw_workflow:
    err("--dangerously-skip-permissions 를 쓰지 마세요")

if errors:
    fail("캡스톤이 요구 사항을 만족하지 않습니다:\n- " + "\n- ".join(errors[:12]) + ("\n- …" if len(errors) > 12 else ""))

print("CLAUDE.md, 설정, 보호 훅, 스킬, 리뷰 워크플로가 모두 기대와 같습니다.")
ok()
