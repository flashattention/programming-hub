"""개인화 과제를 검사한다.

1) settings.local.json: outputStyle, statusLine 명령
2) output-styles/concise.md: 프런트매터와 규칙
3) statusline.py: 실제 git 저장소와 누락 필드에서 한 줄 출력
"""

import json
import re
import sys
import tempfile
from pathlib import Path

from hublab.check import fail, frontmatter, load_json, ok, read, run

SETTINGS = "exercise/.claude/settings.local.json"
STYLE = "exercise/.claude/output-styles/concise.md"
SCRIPT = "exercise/.claude/statusline.py"

settings = load_json(SETTINGS)
if not isinstance(settings, dict):
    fail("settings.local.json 의 최상위는 객체여야 합니다")
if settings.get("$schema") != "https://json.schemastore.org/claude-code-settings.json":
    fail('"$schema": "https://json.schemastore.org/claude-code-settings.json" 을 두세요')

if settings.get("outputStyle") != "concise":
    fail(f'outputStyle 을 "concise" 로 두세요. 지금은 {settings.get("outputStyle")!r} 입니다')

status = settings.get("statusLine")
if not isinstance(status, dict):
    fail("statusLine 객체가 없습니다")
if status.get("type") != "command":
    fail('statusLine.type 은 "command" 여야 합니다')
command = status.get("command")
if not isinstance(command, str) or not command.strip():
    fail("statusLine.command 가 비어 있습니다")
if "$CLAUDE_PROJECT_DIR" not in command:
    fail("statusLine.command 가 $CLAUDE_PROJECT_DIR 를 쓰지 않습니다")
if ".claude/statusline.py" not in command:
    fail("statusLine.command 가 .claude/statusline.py 를 실행하지 않습니다")
if "/repo/" in command:
    fail("statusLine.command 에 절대 경로 /repo/ 가 있습니다")
if "python3" not in command:
    fail("statusLine.command 가 python3 로 스크립트를 실행하지 않습니다")

raw_style = read(STYLE)
if "TODO" in raw_style:
    fail("concise.md 에 아직 TODO 가 남아 있습니다")
meta, body = frontmatter(STYLE)
if meta.get("name") != "concise":
    fail("출력 스타일의 name 을 concise 로 두세요")
if not isinstance(meta.get("description"), str) or len(meta["description"].strip()) < 20:
    fail("description 을 20자 이상으로 쓰세요. 무엇을 하는 스타일인지 알려야 합니다")
if "간결" not in meta["description"]:
    fail("description 에 '간결'이라는 단어를 넣어 스타일의 성격을 드러내세요")
keep = meta.get("keep-coding-instructions")
if keep is not True and str(keep).lower() not in {"true", "yes", "on", "1"}:
    fail("keep-coding-instructions: true 로 두세요. 기본 코딩 지침을 유지해야 합니다")

bullets = [line for line in body.splitlines() if re.match(r"^\s*[-*]\s+\S", line)]
if len(bullets) < 3:
    fail(f"스타일 본문의 목록 항목이 {len(bullets)}개입니다. 3개 이상으로 규칙을 적으세요")
for keyword, message in (
    ("결론", "첫 문장에 결론을 쓰라는 규칙이 없습니다"),
    ("표", "표를 언제 쓸지에 대한 규칙이 없습니다"),
    ("추측", "사실과 추측을 구분하라는 규칙이 없습니다"),
):
    if keyword not in body:
        fail(message)

# ---------------------------------------------------------------- statusline

script = Path(SCRIPT)
if "TODO" in read(SCRIPT):
    fail("statusline.py 에 아직 TODO 가 남아 있습니다")

git_dir = Path(".hub/status/repo-x")
git_dir.mkdir(parents=True, exist_ok=True)
run(["git", "init", "-q", str(git_dir)])
run(["git", "-C", str(git_dir), "checkout", "-q", "-b", "feat/status"])

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def line_for(payload: dict) -> str:
    result = run([sys.executable, str(script)], input=json.dumps(payload))
    if result.returncode != 0:
        fail(f"statusline.py 가 종료 코드 {result.returncode} 로 끝났습니다: {result.stderr.strip()[:400]}")
    text = ANSI.sub("", result.stdout)
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) != 1:
        fail(f"statusline.py 는 정확히 한 줄을 출력해야 합니다. 지금은 {len(lines)}줄입니다: {text!r}")
    return lines[0].rstrip()


full = {
    "model": {"display_name": "Claude Sonnet 4.5"},
    "workspace": {"current_dir": str(git_dir.resolve()), "project_dir": str(git_dir.resolve())},
    "context_window": {"used_percentage": 41.6},
    "cost": {"total_cost_usd": 0.126},
    "output_style": {"name": "concise"},
}
expected = "Claude Sonnet 4.5 · repo-x · feat/status · ctx 42% · $0.13"
actual = line_for(full)
if actual != expected:
    fail(f"상태줄 형식이 다릅니다.\n기대: {expected}\n실제: {actual}")

with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
    outside = Path(tmp) / "plain"
    outside.mkdir()
    sparse = {"workspace": {"current_dir": str(outside.resolve())}}
    expected = "Claude · plain · - · ctx 0% · $0.00"
    actual = line_for(sparse)
    if actual != expected:
        fail(f"필드가 빠졌을 때의 fallback 이 다릅니다.\n기대: {expected}\n실제: {actual}")

result = run([sys.executable, str(script)], input="{not json")
if result.returncode != 0:
    fail("깨진 JSON 에서 statusline.py 가 예외로 죽었습니다. 기본값으로 한 줄을 출력하세요")
broken_lines = [line for line in ANSI.sub("", result.stdout).splitlines() if line.strip()]
if len(broken_lines) != 1 or " · " not in broken_lines[0]:
    fail(f"깨진 JSON 에서도 한 줄 상태줄을 출력해야 합니다: {result.stdout!r}")

ok()
