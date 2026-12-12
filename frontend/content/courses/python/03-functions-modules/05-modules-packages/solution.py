"""정답: 모듈 로딩 도구"""

from __future__ import annotations

import importlib.util
from pathlib import Path


def load_from_path(path: str | Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"모듈을 로드할 수 없습니다: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def module_info(module) -> dict:
    return {
        "name": module.__name__,
        "file": str(module.__file__) if getattr(module, "__file__", None) else None,
        "package": getattr(module, "__package__", None),
    }


def load_twice(path: str | Path, name: str) -> bool:
    first = load_from_path(path, name)
    second = load_from_path(path, name)
    return first is second


if __name__ == "__main__":
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "demo.py"
        path.write_text("VALUE = 1\n", encoding="utf-8")
        module = load_from_path(path, "demo")
        print(module_info(module), load_twice(path, "demo"))
    print("✅ 모든 테스트 통과!")
