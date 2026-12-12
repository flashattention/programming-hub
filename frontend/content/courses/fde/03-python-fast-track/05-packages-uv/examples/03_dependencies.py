"""예제 3: 의존성 선언과 고정 — pyproject.toml 의 범위, uv.lock 의 정확한 버전

1) pyproject.toml 을 tomllib 로 읽어 '어떤 범위를 허용하는가' 를 보고
2) 버전 지정자(specifier)가 실제로 어떤 버전을 통과시키는지 packaging 라이브러리로 확인하고
3) 지금 환경에 설치된 정확한 버전과, 락파일이 고정하는 것을 비교합니다.
"""
import tomllib
from importlib.metadata import PackageNotFoundError, version

from packaging.specifiers import SpecifierSet
from packaging.version import Version

PYPROJECT = """
[project]
name = "hanbit-tools"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "httpx>=0.28,<1",
    "pydantic~=2.10",
    "openpyxl",
]

[dependency-groups]
dev = ["pytest>=8"]

[project.scripts]
hanbit-report = "hanbit_tools.cli:main"
"""

# ---- 1) pyproject.toml 읽기
print("=== 1) pyproject.toml ===")
cfg = tomllib.loads(PYPROJECT)
print("  이름/버전     :", cfg["project"]["name"], cfg["project"]["version"])
print("  파이썬 요구   :", cfg["project"]["requires-python"])
print("  실행 의존성   :", cfg["project"]["dependencies"])
print("  개발 의존성   :", cfg["dependency-groups"]["dev"])
print("  명령어        :", cfg["project"]["scripts"])

# ---- 2) 버전 지정자가 허용하는 범위
print("\n=== 2) 버전 지정자 ===")
candidates = ["0.27.2", "0.28.0", "0.29.0", "1.0.0", "2.9.2", "2.10.0", "2.14.4", "3.0.0"]
specs = {">=0.28,<1": "httpx", "~=2.10": "pydantic", "==2.14.4": "pydantic(고정)", "": "openpyxl(범위 없음)"}
for spec, who in specs.items():
    allowed = [v for v in candidates if Version(v) in SpecifierSet(spec)]
    print(f"  {who:18} {spec or '(없음)':12} → {allowed}")
print("  ~=2.10 은 '>=2.10, <3' 과 같다 (호환 릴리스)")

# ---- 3) 지금 환경에 실제로 설치된 버전
print("\n=== 3) 설치된 정확한 버전 (importlib.metadata) ===")
for name in ["httpx", "pydantic", "pydantic-core", "anyio", "openpyxl", "없는패키지"]:
    try:
        print(f"  {name:14} {version(name)}")
    except PackageNotFoundError:
        print(f"  {name:14} (설치 안 됨)")
print("  pyproject 에 적지 않은 anyio·pydantic-core 도 설치되어 있다 — httpx·pydantic 이 끌고 온 간접 의존성")

# ---- 4) 락파일이 하는 일: 간접 의존성까지 정확한 버전 + 해시로 고정
print("\n=== 4) uv.lock 발췌 ===")
LOCK_EXCERPT = """
[[package]]
name = "httpx"
version = "0.29.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [{ name = "anyio" }, { name = "certifi" }, { name = "httpcore" }, { name = "idna" }]

[[package]]
name = "anyio"
version = "4.16.0"
source = { registry = "https://pypi.org/simple" }
"""
for pkg in tomllib.loads(LOCK_EXCERPT)["package"]:
    deps = [d["name"] for d in pkg.get("dependencies", [])]
    print(f"  {pkg['name']:6} == {pkg['version']:8} 의존: {deps}")
print("  → 범위(pyproject)는 '무엇이 괜찮은가', 락(uv.lock)은 '정확히 무엇을 설치했는가'")
