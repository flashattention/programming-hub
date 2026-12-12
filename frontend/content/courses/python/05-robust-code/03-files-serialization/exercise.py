"""과제: 파일 유틸리티를 완성하세요.

1) atomic_write_json(path, data)
   - 부모 디렉터리 생성
   - 같은 디렉터리에 임시 파일을 만들고 UTF-8 JSON 저장
   - flush + fsync 후 os.replace로 교체
   - 예외 시 임시 파일 삭제
   - ensure_ascii=False

2) read_csv_rows(path) -> list[dict[str, str]]
   - csv.DictReader 사용, newline=""

3) iter_nonempty_lines(path) -> Iterator[str]
   - UTF-8로 열어 줄 단위로 순회
   - 공백만 있는 줄은 건너뛰고, 나머지는 개행을 제거해 yield

4) safe_join(base, user_path) -> Path
   - base 밖으로 나가는 경로("..", 절대 경로)는 ValueError

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import csv
import json
import os
import tempfile
from collections.abc import Iterator
from pathlib import Path


def atomic_write_json(path: Path, data: object) -> None:
    # TODO
    raise NotImplementedError("atomic_write_json을 구현하세요")


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    # TODO
    return []


def iter_nonempty_lines(path: Path) -> Iterator[str]:
    # TODO
    return iter(())


def safe_join(base: Path, user_path: str) -> Path:
    # TODO
    return base / user_path


if __name__ == "__main__":
    try:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            state = root / "nested" / "state.json"
            atomic_write_json(state, {"id": "HB-1", "이름": "한빛"})
            assert state.exists()
            loaded = json.loads(state.read_text(encoding="utf-8"))
            assert loaded == {"id": "HB-1", "이름": "한빛"}, loaded
            assert "한빛" in state.read_text(encoding="utf-8"), "ensure_ascii=False"
            leftovers = [p.name for p in state.parent.iterdir() if p.name.startswith(".tmp-")]
            assert leftovers == [], leftovers

            atomic_write_json(state, {"id": "HB-2"})
            assert json.loads(state.read_text(encoding="utf-8"))["id"] == "HB-2"

            csv_path = root / "orders.csv"
            csv_path.write_text("id,amount\nHB-1,1000\nHB-2,2500\n", encoding="utf-8")
            rows = read_csv_rows(csv_path)
            assert rows == [
                {"id": "HB-1", "amount": "1000"},
                {"id": "HB-2", "amount": "2500"},
            ], rows

            lines_path = root / "lines.txt"
            lines_path.write_text("a\n\n  \nb\nc\n", encoding="utf-8")
            assert list(iter_nonempty_lines(lines_path)) == ["a", "b", "c"]

            assert safe_join(root, "sub/file.txt") == (root / "sub" / "file.txt").resolve()
            for bad in ("../escape.txt", "/etc/passwd"):
                try:
                    safe_join(root, bad)
                except ValueError:
                    pass
                else:
                    raise AssertionError(f"{bad} 는 ValueError여야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
