"""예제 2: 가상환경(venv) — 프로젝트마다 따로 쓰는 파이썬 설치 공간

새 가상환경을 만들고, 그 안의 파이썬은 '지금 이 파이썬'에 설치된 패키지를 보지 못한다는 것을 확인합니다.
(uv 는 이 샌드박스에 없으므로 표준 라이브러리 venv 로 원리를 봅니다. uv venv 가 만드는 것도 같은 구조입니다.)
"""
import shutil
import subprocess
import sys
from pathlib import Path

env_dir = Path("work/.venv")
shutil.rmtree("work", ignore_errors=True)

# ---- 1) 지금 파이썬
print("=== 1) 지금 실행 중인 파이썬 ===")
print("  실행 파일 :", Path(sys.executable).name)
print("  sys.prefix 가 base_prefix 와 다른가? (가상환경 안인가)", sys.prefix != sys.base_prefix)
import httpx  # noqa: E402

print("  httpx 위치:", Path(httpx.__file__).parent.parent.name, "← site-packages")

# ---- 2) 새 가상환경 만들기 (pip 없이: 원리만 보기 위해 빠르게)
print("\n=== 2) python -m venv work/.venv ===")
subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(env_dir)], check=True)
for p in sorted(env_dir.iterdir()):
    print("  ", p.name + ("/" if p.is_dir() else ""))
print("  pyvenv.cfg:")
for line in (env_dir / "pyvenv.cfg").read_text().splitlines():
    if line.startswith(("include-system", "version")):
        print("     ", line)

# ---- 3) 새 환경의 파이썬으로 실행해 보기
print("\n=== 3) 새 환경의 파이썬 ===")
new_python = env_dir / "bin" / "python"
code = (
    "import sys\n"
    "print('  prefix 가 .venv 인가?', sys.prefix.endswith('.venv'))\n"
    "try:\n"
    "    import httpx\n"
    "    print('  httpx 있음')\n"
    "except ModuleNotFoundError as e:\n"
    "    print('  ', type(e).__name__ + ':', e)\n"
)
r = subprocess.run([str(new_python), "-c", code], capture_output=True, text=True)
print(r.stdout, end="")
print("  → 같은 파이썬 버전이지만 패키지 설치 공간은 완전히 분리되어 있다")

# ---- 4) 활성화(activate)는 PATH 를 바꾸는 것뿐
print("\n=== 4) activate 스크립트가 하는 일 ===")
activate = (env_dir / "bin" / "activate").read_text()
for line in activate.splitlines():
    if "PATH=" in line and "VIRTUAL_ENV" in line:
        print("  ", line.strip())
print("  → .venv/bin 을 PATH 맨 앞에 넣어, 'python' 이 이 환경의 파이썬을 가리키게 할 뿐이다")

shutil.rmtree("work")
