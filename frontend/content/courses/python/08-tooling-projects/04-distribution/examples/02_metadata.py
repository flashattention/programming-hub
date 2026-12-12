"""예제 2: wheel 메타데이터와 파일 이름을 해석합니다."""

from __future__ import annotations

import configparser
from email.parser import Parser

from packaging.requirements import Requirement
from packaging.utils import parse_wheel_filename

METADATA = """Metadata-Version: 2.4
Name: order-tools
Version: 0.3.1
Summary: 주문 데이터 검증과 집계 도구
Requires-Python: >=3.12
Requires-Dist: pydantic>=2.8,<3
Requires-Dist: polars>=1.0,<3
"""

ENTRY_POINTS = """[console_scripts]
order-tools = order_tools.cli:main
"""

message = Parser().parsestr(METADATA)
print("이름:", message["Name"])
print("버전:", message["Version"])
print("파이썬:", message["Requires-Python"])
print("요약:", message["Summary"])

print("\n의존성:")
for raw in message.get_all("Requires-Dist", []):
    req = Requirement(raw)
    print(f"  {req.name:10} {req.specifier}")

print("\n엔트리 포인트:")
config = configparser.ConfigParser()
config.read_string(ENTRY_POINTS)
for group in config.sections():
    for name, target in config[group].items():
        module, _, func = target.partition(":")
        print(f"  [{group}] {name} -> {module}.{func}")

filename = "order_tools-0.3.1-py3-none-any.whl"
name, version, build, tags = parse_wheel_filename(filename)
print("\n파일 이름 해석:")
print("  이름:", name, "버전:", version, "빌드:", build or "없음")
print("  태그:", ", ".join(sorted(str(tag) for tag in tags)))
