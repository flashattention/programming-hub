"""예제 3: importlib로 파일에서 동적 로드"""

import importlib.util
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "plugin.py"
    path.write_text(
        "NAME = 'demo'\n"
        "def run(value: int) -> int:\n"
        "    return value * 2\n",
        encoding="utf-8",
    )

    spec = importlib.util.spec_from_file_location("plugin", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    print("name:", module.NAME)
    print("run:", module.run(21))
    print("module file:", module.__file__)
    print("has __name__ guard behavior:", module.__name__)
