"""정답: wheel 생성과 검증."""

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
    dist = canonicalize_name(name).replace("-", "_")
    return f"{dist}-{Version(version)}-py3-none-any.whl"


def _hash(data: bytes) -> str:
    return "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()


def _entry_points_text(entry_points: dict[str, dict[str, str]]) -> str:
    lines: list[str] = []
    for group in sorted(entry_points):
        lines.append(f"[{group}]")
        for name, target in sorted(entry_points[group].items()):
            lines.append(f"{name} = {target}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_wheel(
    directory: Path,
    name: str,
    version: str,
    files: dict[str, str],
    entry_points: dict[str, dict[str, str]] | None = None,
) -> Path:
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    dist_name = canonicalize_name(name)
    version = str(Version(version))
    dist_info = f"{dist_name.replace('-', '_')}-{version}.dist-info"

    payload: dict[str, bytes] = {path: text.encode() for path, text in files.items()}
    payload[f"{dist_info}/METADATA"] = (
        "Metadata-Version: 2.4\n"
        f"Name: {dist_name}\n"
        f"Version: {version}\n"
        "Summary: 주문 데이터 검증과 집계 도구\n"
        "Requires-Python: >=3.12\n"
        "Requires-Dist: pydantic>=2.8,<3\n"
    ).encode()
    payload[f"{dist_info}/WHEEL"] = (
        "Wheel-Version: 1.0\n"
        "Generator: hub-example\n"
        "Root-Is-Purelib: true\n"
        "Tag: py3-none-any\n"
    ).encode()
    if entry_points:
        payload[f"{dist_info}/entry_points.txt"] = _entry_points_text(entry_points).encode()

    record_lines = [f"{path},{_hash(data)},{len(data)}\n" for path, data in sorted(payload.items())]
    record_lines.append(f"{dist_info}/RECORD,,\n")
    payload[f"{dist_info}/RECORD"] = "".join(record_lines).encode()

    path = directory / wheel_filename(name, version)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for member in sorted(payload):
            info = zipfile.ZipInfo(member, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, payload[member])
    return path


def read_metadata(wheel_path: Path) -> dict:
    with zipfile.ZipFile(wheel_path) as zf:
        names = zf.namelist()
        metadata = next((n for n in names if n.endswith(".dist-info/METADATA")), None)
        if metadata is None:
            raise ValueError("METADATA가 없습니다")
        message = Parser().parsestr(zf.read(metadata).decode())
    return {
        "name": message["Name"],
        "version": message["Version"],
        "requires_python": message["Requires-Python"],
        "requires_dist": message.get_all("Requires-Dist", []),
    }


def verify_wheel(wheel_path: Path) -> dict:
    with zipfile.ZipFile(wheel_path) as zf:
        names = zf.namelist()
        name_set = set(names)
        metadata = next((n for n in names if n.endswith(".dist-info/METADATA")), None)
        wheel = next((n for n in names if n.endswith(".dist-info/WHEEL")), None)
        record = next((n for n in names if n.endswith(".dist-info/RECORD")), None)
        for label, member in (("METADATA", metadata), ("WHEEL", wheel), ("RECORD", record)):
            if member is None:
                raise ValueError(f"{label}가 없습니다")

        recorded: set[str] = set()
        reader = csv.reader(io.StringIO(zf.read(record).decode()))
        for row in reader:
            if len(row) < 3:
                continue
            member, expected_hash, expected_size = row[0], row[1], row[2]
            if member not in name_set:
                raise ValueError(f"RECORD에만 있는 파일: {member}")
            recorded.add(member)
            if not expected_hash:
                continue
            data = zf.read(member)
            if _hash(data) != expected_hash:
                raise ValueError(f"해시 불일치: {member}")
            if int(expected_size) != len(data):
                raise ValueError(f"크기 불일치: {member}")
        missing = name_set - recorded
        if missing:
            raise ValueError(f"RECORD에 없는 파일: {sorted(missing)}")

        message = Parser().parsestr(zf.read(metadata).decode())
        return {"name": message["Name"], "version": message["Version"], "files": len(names)}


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
