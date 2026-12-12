"""예제 3: zip 타임스탬프·순서가 산출물 해시에 미치는 영향을 확인합니다."""

from __future__ import annotations

import hashlib
import tempfile
import zipfile
from pathlib import Path

PAYLOAD = {
    "order_tools/__init__.py": b'__version__ = "0.3.1"\n',
    "order_tools/cli.py": b"def main():\n    return 0\n",
    "order_tools-0.3.1.dist-info/METADATA": b"Name: order-tools\nVersion: 0.3.1\n",
}


def build(path: Path, timestamp: tuple[int, int, int, int, int, int], sort_names: bool = True) -> None:
    names = sorted(PAYLOAD) if sort_names else list(PAYLOAD)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in names:
            info = zipfile.ZipInfo(name, date_time=timestamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, PAYLOAD[name])


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    fixed = (2026, 1, 1, 0, 0, 0)
    later = (2026, 1, 2, 0, 0, 0)

    build(root / "a.whl", fixed, sort_names=True)
    build(root / "b.whl", fixed, sort_names=True)
    build(root / "c.whl", fixed, sort_names=False)
    build(root / "d.whl", later, sort_names=True)

    for name in ("a.whl", "b.whl", "c.whl", "d.whl"):
        path = root / name
        print(f"{name}: {path.stat().st_size:4d} bytes  sha256={sha256(path)[:16]}...")

    print("\n같은 타임스탬프·같은 순서:", sha256(root / "a.whl") == sha256(root / "b.whl"))
    print("같은 타임스탬프·다른 순서:", sha256(root / "a.whl") == sha256(root / "c.whl"))
    print("다른 타임스탬프:", sha256(root / "a.whl") == sha256(root / "d.whl"))
    print("\n재현 가능한 빌드는 정렬된 순서와 고정 타임스탬프를 사용합니다.")
