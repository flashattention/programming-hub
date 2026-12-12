"""플러그인 폴더에서 어떤 구성 요소가 자동 발견되는지 확인합니다.

임시 디렉터리에 좋은 구조와 나쁜 구조를 만들고, 발견 규칙을 작은 스캐너로 적용합니다.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

AUTO_DIRS = {
    "skills": "스킬",
    "agents": "서브에이전트",
    "commands": "명령",
    "hooks": "훅",
    "output-styles": "출력 스타일",
    "themes": "테마",
    "workflows": "워크플로",
    "monitors": "모니터",
}
AUTO_FILES = {".mcp.json": "MCP 서버", ".lsp.json": "LSP 서버"}


def write(path: Path, text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def scan(root: Path) -> list[str]:
    found: list[str] = []
    if not (root / ".claude-plugin/plugin.json").exists():
        return ["❌ .claude-plugin/plugin.json 이 없습니다"]
    for name, label in AUTO_DIRS.items():
        folder = root / name
        if folder.is_dir():
            found.append(f"✅ {label}: {name}/")
    for name, label in AUTO_FILES.items():
        if (root / name).is_file():
            found.append(f"✅ {label}: {name}")
    return found


with tempfile.TemporaryDirectory() as tmp:
    good = Path(tmp) / "good"
    write(good / ".claude-plugin/plugin.json", '{"name": "team-standards", "version": "0.1.0"}')
    write(good / "skills/pr-checklist/SKILL.md", "---\nname: pr-checklist\n---\n")
    write(good / "agents/reviewer.md", "---\nname: reviewer\n---\n")
    write(good / "hooks/hooks.json", '{"hooks": {}}')
    write(good / ".mcp.json", '{"mcpServers": {}}')

    bad = Path(tmp) / "bad"
    write(bad / ".claude-plugin/plugin.json", '{"name": "bad", "version": "0.1.0"}')
    write(bad / ".claude-plugin/skills/inside/SKILL.md", "---\nname: inside\n---\n")
    write(bad / ".claude-plugin/hooks.json", '{"hooks": {}}')

    print("== 좋은 구조 ==")
    for line in scan(good):
        print(" ", line)
    print("\n== 나쁜 구조 ==")
    for line in scan(bad):
        print(" ", line)
    print("\n나쁜 구조는 스킬과 훅을 .claude-plugin/ 안에 넣었습니다.")
    print("매니페스트 폴더 안의 구성 요소는 자동 발견되지 않습니다.")
    print("스킬은 skills/, 훅은 hooks/hooks.json 으로 옮겨야 합니다.")
