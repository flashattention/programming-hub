"""예제 1: 최소 wheel을 직접 만들어 구조를 확인합니다."""

from __future__ import annotations

import base64
import hashlib
import tempfile
import zipfile
from pathlib import Path

from packaging.utils import canonicalize_name
from packaging.version import Version

NAME = canonicalize_name("Order.Tools")
VERSION = str(Version("0.3.1"))
DIST = NAME.replace("-", "_")
DIST_INFO = f"{DIST}-{VERSION}.dist-info"
FIXED_TIME = (2026, 1, 1, 0, 0, 0)

FILES = {
    "order_tools/__init__.py": '__version__ = "0.3.1"\n',
    "order_tools/cli.py": "def main():\n    print('order-tools')\n    return 0\n",
}

METADATA = f"""Metadata-Version: 2.4
Name: {NAME}
Version: {VERSION}
Summary: 주문 데이터 검증과 집계 도구
Requires-Python: >=3.12
Requires-Dist: pydantic>=2.8,<3
"""

WHEEL = """Wheel-Version: 1.0
Generator: hub-example
Root-Is-Purelib: true
Tag: py3-none-any
"""

ENTRY_POINTS = """[console_scripts]
order-tools = order_tools.cli:main
"""


def record_hash(data: bytes) -> str:
    digest = hashlib.sha256(data).digest()
    return "sha256=" + base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def build(target: Path) -> Path:
    payload = {
        **{name: content.encode() for name, content in FILES.items()},
        f"{DIST_INFO}/METADATA": METADATA.encode(),
        f"{DIST_INFO}/WHEEL": WHEEL.encode(),
        f"{DIST_INFO}/entry_points.txt": ENTRY_POINTS.encode(),
    }
    record = "".join(f"{name},{record_hash(data)},{len(data)}\n" for name, data in sorted(payload.items()))
    record += f"{DIST_INFO}/RECORD,,\n"
    payload[f"{DIST_INFO}/RECORD"] = record.encode()

    path = target / f"{DIST}-{VERSION}-py3-none-any.whl"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in sorted(payload):
            info = zipfile.ZipInfo(name, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, payload[name])
    return path


with tempfile.TemporaryDirectory() as tmp:
    wheel = build(Path(tmp))
    print("wheel:", wheel.name)
    print("zip 무결성:", zipfile.ZipFile(wheel).testzip())
    print("\n포함 파일:")
    for name in zipfile.ZipFile(wheel).namelist():
        print(" ", name)

    with zipfile.ZipFile(wheel) as zf:
        print("\nMETADATA:")
        print(zf.read(f"{DIST_INFO}/METADATA").decode())
        print("entry_points.txt:")
        print(zf.read(f"{DIST_INFO}/entry_points.txt").decode())
        print("RECORD 마지막 줄:")
        print(zf.read(f"{DIST_INFO}/RECORD").decode().splitlines()[-1])
