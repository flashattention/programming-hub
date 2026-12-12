"""채점: exercise/ 의 pyproject.toml 과 src/hanbit_tools 패키지를 검사한다.

패키지는 '설치된 것처럼' 다른 폴더에서 import 해 본다 (PYTHONPATH=exercise/src, 작업 폴더는 임시 폴더).
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from packaging.requirements import Requirement

from hublab.check import fail, load_toml, ok

ROOT = Path.cwd()
SRC = ROOT / "exercise" / "src"
TMP = Path(tempfile.mkdtemp())


def py(*args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONPATH": str(SRC)}
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, cwd=TMP, env=env, timeout=20)


def last_error(r: subprocess.CompletedProcess) -> str:
    lines = r.stderr.strip().splitlines()
    return lines[-1] if lines else "(오류 메시지 없음)"


# ---- TODO 1: pyproject.toml
cfg = load_toml("exercise/pyproject.toml")
proj = cfg.get("project", {})
if proj.get("name") != "hanbit-tools" or proj.get("version") != "0.1.0":
    fail(f"TODO 1: [project] name 은 'hanbit-tools', version 은 '0.1.0' 이어야 합니다 (지금 {proj.get('name')!r}, {proj.get('version')!r})")
if proj.get("requires-python") != ">=3.12":
    fail(f"TODO 1: requires-python 은 '>=3.12' 여야 합니다 (지금 {proj.get('requires-python')!r})")

deps = {}
for d in proj.get("dependencies", []):
    r = Requirement(d)
    deps[r.name.lower()] = r
if "pytest" in deps:
    fail("TODO 1: pytest 는 실행 의존성(dependencies)이 아니라 [dependency-groups] dev 에 넣으세요")
if set(deps) != {"pydantic", "httpx"}:
    fail(f"TODO 1: dependencies 에는 pydantic 과 httpx 만 있어야 합니다 (지금 {sorted(deps)})")
for name, good, bad in [("pydantic", ["2.10.0", "2.14.4"], ["2.9.2", "3.0.0"]), ("httpx", ["0.28.0", "0.29.0"], ["0.27.2", "1.0.0"])]:
    spec = deps[name].specifier
    if not all(spec.contains(v) for v in good) or any(spec.contains(v) for v in bad):
        fail(f"TODO 1: {name} 의 버전 범위가 틀렸습니다 (지금 '{spec or '범위 없음'}'). 허용: {good}, 거부: {bad}")

dev = cfg.get("dependency-groups", {}).get("dev", [])
dev_req = [Requirement(d) for d in dev if isinstance(d, str)]
if not any(r.name == "pytest" and r.specifier.contains("8.0.0") and not r.specifier.contains("7.4.0") for r in dev_req):
    fail("TODO 1: [dependency-groups] 에 dev = [\"pytest>=8\"] 를 넣으세요")
if proj.get("scripts", {}).get("hanbit-report") != "hanbit_tools.cli:main":
    fail("TODO 1: [project.scripts] 에 hanbit-report = \"hanbit_tools.cli:main\" 을 넣으세요")
if cfg.get("build-system", {}).get("build-backend") != "uv_build":
    fail("TODO 1: [build-system] 은 그대로 두세요")

# ---- TODO 3: 형제 모듈 import (다른 폴더에서 import 해도 동작해야 한다)
r = py("-c", "import hanbit_tools.report")
if r.returncode != 0:
    fail(f"TODO 3: 다른 폴더에서 hanbit_tools.report 를 import 하면 실패합니다 — {last_error(r)}. "
         "report.py 의 import 를 'from .money import parse_amount' 로 바꾸세요")

# ---- TODO 2: 패키지 공개 이름과 버전
r = py("-c", "from hanbit_tools import summarize, parse_amount, __version__; print(__version__); print(parse_amount('1,000원'))")
if r.returncode != 0:
    fail(f"TODO 2: 'from hanbit_tools import summarize, parse_amount' 가 실패합니다 — {last_error(r)}. __init__.py 에서 가져오세요")
out = r.stdout.split()
if out[:1] != [proj["version"]]:
    fail(f"TODO 2: hanbit_tools.__version__ ({out[:1]}) 이 pyproject.toml 의 version ({proj['version']}) 과 달라야 할 이유가 없습니다. 맞추세요")

# ---- TODO 4: import 만으로 main 이 실행되면 안 된다
r = py("-c", "from hanbit_tools.cli import main; print('import-ok')")
if r.returncode != 0 or r.stdout.strip() != "import-ok":
    fail("TODO 4: cli 모듈을 import 만 했는데 main() 이 실행되었습니다. 맨 아래 main() 을 if __name__ == \"__main__\": 안으로 옮기세요")

# ---- TODO 5: python -m hanbit_tools
r = py("-m", "hanbit_tools", str(ROOT / "data" / "orders.csv"))
want = "총 6건 · 금액 2,483,000원 · 예외 2건"
if r.stdout.strip() != want:
    detail = last_error(r) if r.returncode else f"출력 {r.stdout.strip()!r}"
    fail(f"TODO 5: python -m hanbit_tools data/orders.csv 의 출력이 '{want}' 여야 합니다 ({detail}). __main__.py 에서 main() 을 부르세요")
other = TMP / "other.csv"
other.write_text("order_id,shipper,amount,status\nHB-5001,오름전자,\"1,000\",FAILED\nHB-5002,오름전자,2000원,DELIVERED\n", encoding="utf-8")
r = py("-m", "hanbit_tools", str(other))
if r.stdout.strip() != "총 2건 · 금액 3,000원 · 예외 1건":
    fail(f"TODO 5: 다른 CSV 로도 동작해야 합니다 (출력 {r.stdout.strip()!r})")
r = py("-m", "hanbit_tools")
if r.returncode != 2 or "사용법" not in r.stderr:
    fail("TODO 5: 인자 없이 실행하면 cli.main 이 사용법을 알리고 종료 코드 2 로 끝나야 합니다 (main 을 그대로 부르면 됩니다)")

ok()
