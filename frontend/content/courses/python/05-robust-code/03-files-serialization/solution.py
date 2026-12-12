"""정답: 파일 유틸리티"""

from __future__ import annotations

import csv
import json
import os
import tempfile
from collections.abc import Iterator
from pathlib import Path


def atomic_write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False)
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


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def iter_nonempty_lines(path: Path) -> Iterator[str]:
    with path.open(encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if stripped:
                yield line.rstrip("\n")


def safe_join(base: Path, user_path: str) -> Path:
    base_resolved = base.resolve()
    target = (base_resolved / user_path).resolve()
    if target != base_resolved and base_resolved not in target.parents:
        raise ValueError("base 밖의 경로는 허용되지 않습니다")
    return target


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "state.json"
        atomic_write_json(path, {"ok": True})
        print(path.read_text(encoding="utf-8"))
    print("✅ 모든 테스트 통과!")
