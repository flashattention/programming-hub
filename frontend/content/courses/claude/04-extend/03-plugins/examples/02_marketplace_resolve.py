"""마켓플레이스 항목과 플러그인 매니페스트가 맞는지 확인합니다.

이름·버전·source 경로가 일치하는지, 설치 스코프가 어디에 기록되는지 보여 줍니다.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

MARKETPLACE = {
    "name": "orders-marketplace",
    "description": "orders-api 팀의 스킬·에이전트·훅을 배포하는 내부 마켓플레이스",
    "owner": {"name": "orders-api platform team", "email": "platform@example.com"},
    "plugins": [
        {
            "name": "team-standards",
            "source": "./plugins/team-standards",
            "version": "0.1.0",
            "description": "PR 체크리스트, 리뷰어, push 가드",
        }
    ],
}

PLUGIN = {"name": "team-standards", "version": "0.1.0", "description": "팀 표준"}


def resolve(marketplace: dict, plugin_dir: Path) -> list[str]:
    problems: list[str] = []
    for entry in marketplace.get("plugins", []):
        source = entry.get("source", "")
        target = plugin_dir / source.removeprefix("./")
        if not target.is_dir():
            problems.append(f"{entry.get('name')}: source 경로가 없습니다 ({source})")
            continue
        manifest_path = target / ".claude-plugin/plugin.json"
        if not manifest_path.is_file():
            problems.append(f"{entry.get('name')}: plugin.json 이 없습니다")
            continue
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("name") != entry.get("name"):
            problems.append(f"이름 불일치: marketplace={entry.get('name')} plugin={manifest.get('name')}")
        if manifest.get("version") != entry.get("version"):
            problems.append(
                f"버전 불일치: marketplace={entry.get('version')} plugin={manifest.get('version')}"
            )
    return problems


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root / "plugins/team-standards/.claude-plugin").mkdir(parents=True)
    (root / "plugins/team-standards/.claude-plugin/plugin.json").write_text(
        json.dumps(PLUGIN, ensure_ascii=False), encoding="utf-8"
    )

    print("정상 마켓플레이스:", resolve(MARKETPLACE, root) or "문제 없음")

    broken = json.loads(json.dumps(MARKETPLACE))
    broken["plugins"][0]["version"] = "0.2.0"
    print("버전이 다른 경우:", resolve(broken, root))

    missing = json.loads(json.dumps(MARKETPLACE))
    missing["plugins"][0]["source"] = "./plugins/other"
    print("source 가 없는 경우:", resolve(missing, root))

print("\n설치 스코프:")
for scope, where, shared in (
    ("user", "~/.claude 설정", "나만"),
    ("project", ".claude/settings.json", "팀과 공유"),
    ("local", ".claude/settings.local.json", "이 저장소의 나만"),
):
    print(f"- {scope:<8} {where:<34} {shared}")

print("\n버전이 다르면 설치된 클라이언트가 업데이트를 인식하지 못할 수 있습니다.")
print("marketplace.json 과 plugin.json 의 version 을 함께 올리고 태그를 남기세요.")
