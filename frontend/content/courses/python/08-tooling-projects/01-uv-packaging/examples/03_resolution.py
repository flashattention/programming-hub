"""예제 3: 작은 가상 인덱스로 의존성 해석의 원리를 확인합니다.

네트워크를 쓰지 않고, 후보 버전 중 제약을 모두 만족하는 가장 높은 버전을 고릅니다.
실제 해석기는 전이 의존성과 플랫폼 마커까지 고려하며, 충돌 시 백트래킹합니다.
"""

from __future__ import annotations

from packaging.specifiers import SpecifierSet
from packaging.version import Version

INDEX = {
    "pydantic": ["2.7.4", "2.8.2", "2.9.1", "3.0.0"],
    "fastapi": ["0.110.0", "0.115.0", "0.116.2"],
}

# fastapi 버전별로 요구하는 pydantic 범위 (가상의 메타데이터)
REQUIRES = {
    "fastapi": {
        "0.110.0": {"pydantic": "<2.9"},
        "0.115.0": {"pydantic": ">=2.8"},
        "0.116.2": {"pydantic": ">=2.9,<3"},
    }
}


def pick(name: str, constraints: list[str], index: dict[str, list[str]]) -> str:
    """모든 제약을 만족하는 가장 높은 버전을 반환합니다."""
    allowed = SpecifierSet(",".join(constraints))
    candidates = [Version(v) for v in index[name]]
    for version in sorted(candidates, reverse=True):
        if version in allowed:
            return str(version)
    raise ValueError(f"{name}: {allowed} 를 만족하는 버전이 없습니다")


print("fastapi 후보:", INDEX["fastapi"])
for wanted in ("0.110.0", "0.115.0", "0.116.2"):
    constraints = REQUIRES["fastapi"][wanted].get("pydantic", "")
    if not constraints:
        print(f"fastapi {wanted}: pydantic 제약 없음")
        continue
    chosen = pick("pydantic", [constraints], INDEX)
    print(f"fastapi {wanted} -> pydantic {constraints} -> 선택 {chosen}")

print("\n직접 제약이 추가되면:")
try:
    pick("pydantic", [">=2.8,<3", ">=2.9"], INDEX)
except ValueError as exc:
    print("실패:", exc)
else:
    print("두 제약을 함께 만족하는 버전을 찾았습니다")

try:
    pick("pydantic", [">=4"], INDEX)
except ValueError as exc:
    print("실패:", exc)
