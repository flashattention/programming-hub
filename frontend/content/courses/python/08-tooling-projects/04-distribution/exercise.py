"""과제: wheel을 만들고 메타데이터와 RECORD를 검증하세요.

구현할 함수
1) wheel_filename(name, version) -> str
   - canonicalize_name 후 하이픈을 밑줄로 바꾼 배포 이름
   - Version으로 정규화한 버전
   - "{dist}_{version}-py3-none-any.whl" 형식
2) build_wheel(directory, name, version, files, entry_points=None) -> Path
   - files: {wheel 안의 경로: 텍스트} (예: "order_tools/__init__.py")
   - dist-info에 METADATA, WHEEL, (entry_points가 있으면) entry_points.txt, RECORD 생성
   - METADATA에는 Metadata-Version 2.4, Name, Version, Requires-Python >=3.12,
     Requires-Dist: pydantic>=2.8,<3 포함
   - WHEEL에는 Wheel-Version 1.0, Root-Is-Purelib true, Tag py3-none-any 포함
   - RECORD: 모든 파일의 sha256(URL-safe base64, 패딩 제거)과 크기, RECORD 자신은 ",,"
   - zip은 이름순 정렬, 고정 타임스탬프 (2026,1,1,0,0,0), 권한 0o644
3) read_metadata(wheel_path) -> dict
   - dist-info/METADATA를 email.parser로 읽기
   - {"name","version","requires_python","requires_dist"} 반환
4) verify_wheel(wheel_path) -> dict
   - METADATA·WHEEL·RECORD 존재 확인, 없으면 ValueError
   - RECORD의 모든 항목이 zip에 있고 해시·크기가 맞는지 확인
   - {"name","version","files"} 반환 (files는 zip 전체 항목 수)

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import base64
import csv
import hashlib
import io
import zipfile
from email.parser import Parser
from pathlib import Path

from packaging.utils import canonicalize_name
from packaging.version import Version

FIXED_TIME = (2026, 1, 1, 0, 0, 0)


def wheel_filename(name: str, version: str) -> str:
    # TODO
    return ""


def build_wheel(
    directory: Path,
    name: str,
    version: str,
    files: dict[str, str],
    entry_points: dict[str, dict[str, str]] | None = None,
) -> Path:
    # TODO
    return Path(directory) / "missing.whl"


def read_metadata(wheel_path: Path) -> dict:
    # TODO
    return {"name": "", "version": "", "requires_python": "", "requires_dist": []}


def verify_wheel(wheel_path: Path) -> dict:
    # TODO
    return {"name": "", "version": "", "files": 0}


# ---- 자가 채점 (exercise.py와 solution.py가 동일해야 합니다)
if __name__ == "__main__":
    import tempfile

    try:
        assert wheel_filename("Order.Tools", "0.3.1") == "order_tools-0.3.1-py3-none-any.whl", "wheel 파일 이름 규칙을 확인하세요"
        assert wheel_filename("my-pkg", "1.0") == "my_pkg-1.0-py3-none-any.whl", "하이픈은 밑줄로 바꿔야 합니다"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = {
                "order_tools/__init__.py": '__version__ = "0.3.1"\n',
                "order_tools/cli.py": "def main():\n    return 0\n",
            }
            points = {"console_scripts": {"order-tools": "order_tools.cli:main"}}
            wheel = build_wheel(root, "Order.Tools", "0.3.1", files, points)
            assert wheel.exists(), "wheel 파일이 생성되어야 합니다"
            assert wheel.name == "order_tools-0.3.1-py3-none-any.whl", "wheel 이름이 규칙과 같아야 합니다"

            with zipfile.ZipFile(wheel) as zf:
                names = zf.namelist()
                assert names == sorted(names), "zip 항목은 이름순으로 정렬되어야 합니다"
                assert "order_tools/__init__.py" in names, "패키지 파일이 포함되어야 합니다"
                assert "order_tools-0.3.1.dist-info/RECORD" in names, "RECORD가 필요합니다"

            meta = read_metadata(wheel)
            assert meta["name"] == "order-tools", "METADATA의 Name을 읽어야 합니다"
            assert meta["version"] == "0.3.1", "METADATA의 Version을 읽어야 합니다"
            assert meta["requires_python"] == ">=3.12", "Requires-Python을 읽어야 합니다"
            assert meta["requires_dist"] == ["pydantic>=2.8,<3"], "Requires-Dist를 모두 읽어야 합니다"

            info = verify_wheel(wheel)
            assert info["name"] == "order-tools" and info["version"] == "0.3.1", "verify_wheel이 메타데이터를 반환해야 합니다"
            assert info["files"] == 6, "패키지 2개 + METADATA + WHEEL + entry_points + RECORD = 6개입니다"

            wheel2 = build_wheel(root / "second", "Order.Tools", "0.3.1", files, points)
            assert wheel.read_bytes() == wheel2.read_bytes(), "같은 입력이면 같은 바이트의 wheel이어야 합니다"

            no_record = root / "broken.whl"
            with zipfile.ZipFile(wheel) as src, zipfile.ZipFile(no_record, "w") as dst:
                for name in src.namelist():
                    if not name.endswith("RECORD"):
                        dst.writestr(name, src.read(name))
            try:
                verify_wheel(no_record)
            except ValueError:
                pass
            else:
                raise AssertionError("RECORD가 없으면 ValueError여야 합니다")

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
