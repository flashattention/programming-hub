"""과제: 모듈 로딩 도구를 완성하세요.

1) load_from_path(path, name)
   - importlib.util.spec_from_file_location으로 모듈을 로드해 반환
   - 로드 실패(spec/loader 없음)면 ImportError
2) module_info(module) -> dict
   - {"name": module.__name__, "file": str(module.__file__), "package": module.__package__}
   - __file__이 없으면 None
3) load_twice(path, name)
   - 같은 name으로 두 번 로드했을 때 두 모듈 객체가 같은지 bool 반환
   - importlib 캐시/재실행 동작을 확인하는 용도

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import importlib.util
from pathlib import Path


def load_from_path(path: str | Path, name: str):
    # TODO
    raise NotImplementedError("load_from_path를 구현하세요")


def module_info(module) -> dict:
    # TODO
    return {}


def load_twice(path: str | Path, name: str) -> bool:
    # TODO
    return False


if __name__ == "__main__":
    import tempfile

    try:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo_module.py"
            path.write_text(
                "VALUE = 42\n"
                "def double(x: int) -> int:\n"
                "    return x * 2\n",
                encoding="utf-8",
            )

            module = load_from_path(path, "demo_module")
            assert module.VALUE == 42
            assert module.double(3) == 6

            info = module_info(module)
            assert info["name"] == "demo_module", info
            assert info["file"] == str(path), info
            assert info["package"] is None or info["package"] == "", info

            same = load_twice(path, "demo_module")
            assert isinstance(same, bool)

            missing = Path(tmp) / "missing.py"
            try:
                load_from_path(missing, "missing")
            except (ImportError, FileNotFoundError):
                pass
            else:
                raise AssertionError("없는 파일은 ImportError/FileNotFoundError여야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
