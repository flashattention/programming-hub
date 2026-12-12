"""예제 1: pathlib로 경로 다루기"""

from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as tmp:
    base = Path(tmp)
    path = base / "orders" / "2026-12.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('{"ok": true}', encoding="utf-8")

    print("name:", path.name)
    print("stem:", path.stem, "suffix:", path.suffix)
    print("parent:", path.parent.name)
    print("exists:", path.exists(), "size:", path.stat().st_size)
    print("relative:", path.relative_to(base))
    print("with_suffix:", path.with_suffix(".csv").name)

    (base / "orders" / "2026-11.json").write_text("{}", encoding="utf-8")
    print("glob:", sorted(p.name for p in (base / "orders").glob("*.json")))
    print("rglob:", sorted(p.name for p in base.rglob("*.json")))

    target = (base / ".." / "escape.txt").resolve()
    print("정규화:", target.name)
