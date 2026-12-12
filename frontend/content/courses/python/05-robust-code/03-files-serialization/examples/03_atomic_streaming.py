"""예제 3: 원자적 쓰기와 스트리밍 읽기"""

import json
import os
import tempfile
from pathlib import Path


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-", text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "state.json"
    atomic_write(path, json.dumps({"version": 1}, ensure_ascii=False))
    print("after first:", path.read_text(encoding="utf-8"))

    atomic_write(path, json.dumps({"version": 2}, ensure_ascii=False))
    print("after replace:", path.read_text(encoding="utf-8"))
    print("임시 파일 남음:", sorted(p.name for p in path.parent.iterdir()))

    lines = path.parent / "lines.txt"
    lines.write_text("a\n\nb\nc\n", encoding="utf-8")
    count = 0
    with lines.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                count += 1
    print("non-empty lines:", count)

    try:
        nested = Path(tmp) / "x" / "y.json"
        atomic_write(nested, "{not json")
        json.loads(nested.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print("검증 실패:", type(e).__name__)
    print("파일 존재:", (Path(tmp) / "x" / "y.json").exists())
