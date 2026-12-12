"""스킬 폴더들을 읽어 '/ 메뉴'와 'Claude 가 보는 스킬 목록'을 나눠 만듭니다.

공식 문서(skills#control-who-invokes-a-skill, #frontmatter-reference)의 규칙
- 명령 이름: 프런트매터 name, 없으면 폴더 이름
- description 이 없으면 본문의 첫 줄을 쓴다
- description + when_to_use 합계는 목록에서 1,536자로 잘린다
- disable-model-invocation: true → Claude 목록에서 빠짐 (사람은 / 로 호출 가능)
- user-invocable: false        → / 메뉴에서 빠짐 (Claude 는 호출 가능)
- 여는 --- 가 첫 줄이 아니면 프런트매터가 아니라 본문으로 취급
"""

import tempfile
from pathlib import Path

import yaml

LIMIT = 1536
SKILLS = {
    "release-notes": "---\nname: release-notes\ndescription: 마지막 태그 이후 커밋으로 CHANGELOG 초안을 만든다. 릴리스 노트를 요청할 때 사용.\ndisable-model-invocation: true\nargument-hint: \"[version]\"\n---\n...\n",
    "legacy-billing": "---\ndescription: 2019년 결제 모듈(src/legacy/billing)의 동작 방식. 옛 결제 코드나 정산 오류를 다룰 때 참고.\nuser-invocable: false\n---\n...\n",
    "api-conventions": "---\ndescription: API 엔드포인트 작성 규칙\nwhen_to_use: \"" + "새 엔드포인트, 요청 검증, 에러 응답 형식을 다룰 때. " * 60 + "\"\n---\n...\n",
    "broken": "\n---\ndescription: 첫 줄이 비어 있어 프런트매터로 읽히지 않는다\n---\n본문\n",
}


def load(folder: Path) -> dict:
    text = (folder / "SKILL.md").read_text(encoding="utf-8")
    meta, body = {}, text
    if text.startswith("---"):  # 여는 --- 가 반드시 첫 줄
        _, fm, body = text.split("---", 2)
        meta = yaml.safe_load(fm) or {}
    first_line = next((ln.strip() for ln in body.splitlines() if ln.strip()), "")
    desc = meta.get("description") or first_line
    combined = (desc + (" " + meta["when_to_use"] if meta.get("when_to_use") else ""))
    return {
        "command": "/" + str(meta.get("name") or folder.name),
        "listing": combined[:LIMIT],
        "truncated": len(combined) > LIMIT,
        "model": not meta.get("disable-model-invocation", False),
        "user": meta.get("user-invocable", True),
        "hint": meta.get("argument-hint", ""),
    }


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / ".claude/skills"
    for name, text in SKILLS.items():
        (root / name).mkdir(parents=True)
        (root / name / "SKILL.md").write_text(text, encoding="utf-8")
    skills = [load(p) for p in sorted(root.iterdir())]

print("== / 메뉴 (사람이 호출) ==")
for s in skills:
    if s["user"]:
        print(f"  {s['command']} {s['hint']}")

print("\n== Claude 의 스킬 목록 (자동 호출 판단 근거) ==")
for s in skills:
    if s["model"]:
        cut = " …(1,536자에서 잘림)" if s["truncated"] else ""
        print(f"  {s['command']}: {s['listing'][:70]}{'…' if len(s['listing']) > 70 else ''}{cut}")

print("\n관찰 포인트")
print("- release-notes 는 / 메뉴에만 있습니다. Claude 가 스스로 릴리스를 시작하지 못합니다.")
print("- legacy-billing 은 Claude 목록에만 있습니다. 사람이 명령으로 실행할 일이 없는 배경 지식입니다.")
print("- api-conventions 는 when_to_use 가 너무 길어 잘렸습니다. 핵심 용도를 앞에 두세요.")
print("- broken 은 첫 줄이 비어 프런트매터가 무시되고, 비어 있지 않은 첫 줄('---')이 설명이 되어 버렸습니다.")
