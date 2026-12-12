"""예제 1: 모듈과 패키지 — import 는 파일을 어떻게 찾는가

work/ 폴더에 작은 패키지 hanbit_tools 를 직접 만들고, 여러 방식으로 import 해 봅니다.
마지막에는 현장에서 자주 만나는 '표준 라이브러리 가리기' 사고를 재현합니다.
"""
import shutil
import subprocess
import sys
from pathlib import Path

work = Path("work")
shutil.rmtree(work, ignore_errors=True)
pkg = work / "hanbit_tools"
pkg.mkdir(parents=True)

# ---- 패키지 만들기: 폴더 + __init__.py + 모듈 파일들
(pkg / "__init__.py").write_text(
    '"""한빛물류 현장 도구 모음."""\n'
    'from .money import parse_amount\n'           # 상대 import: 같은 패키지 안의 money 모듈
    '__version__ = "0.1.0"\n'
    'print("  [hanbit_tools/__init__.py 실행됨]")\n',
    encoding="utf-8",
)
(pkg / "money.py").write_text(
    'def parse_amount(text: str) -> int:\n'
    '    return int(text.replace(",", "").replace("원", "").strip())\n'
    '\n'
    'if __name__ == "__main__":\n'                 # 직접 실행할 때만
    '    print("  money.py 를 직접 실행했습니다:", parse_amount("290,000원"))\n'
    'else:\n'
    '    print(f"  [money 모듈이 import 됨, __name__={__name__!r}]")\n',
    encoding="utf-8",
)
(pkg / "__main__.py").write_text(
    'import sys\n'
    'from hanbit_tools import parse_amount, __version__\n'
    'print(f"  hanbit_tools {__version__}:", sum(parse_amount(a) for a in sys.argv[1:]))\n',
    encoding="utf-8",
)

# ---- 1) sys.path: import 가 모듈을 찾는 폴더 목록
print("=== 1) sys.path (앞의 몇 개) ===")
for p in sys.path[:4]:
    print("  ", p or "(현재 폴더)")
sys.path.insert(0, str(work.resolve()))          # work/ 를 맨 앞에 추가 → hanbit_tools 를 찾을 수 있다

# ---- 2) import 는 처음 한 번만 실행된다
print("\n=== 2) import 두 번 ===")
import hanbit_tools                               # noqa: E402
import hanbit_tools as again                      # noqa: E402  두 번째는 아무것도 출력되지 않는다
print("  같은 객체인가?", hanbit_tools is again, "/ 버전:", hanbit_tools.__version__)
print("  캐시 sys.modules 에 있나?", "hanbit_tools.money" in sys.modules)

# ---- 3) 여러 가지 import 모양
print("\n=== 3) import 모양 ===")
from hanbit_tools.money import parse_amount       # noqa: E402
from hanbit_tools import money as m               # noqa: E402
print("  ", parse_amount("45,000"), m.parse_amount("9000원"), hanbit_tools.parse_amount("1,250,000"))

# ---- 4) __name__ == "__main__" : 직접 실행 vs import
print("\n=== 4) 직접 실행하면 ===")
r = subprocess.run([sys.executable, str(pkg / "money.py")], capture_output=True, text=True)
print(r.stdout, end="")

# ---- 5) python -m 패키지 : __main__.py 실행
print("\n=== 5) python -m hanbit_tools ===")
r = subprocess.run([sys.executable, "-m", "hanbit_tools", "290,000", "45,000원"], capture_output=True, text=True, cwd=work)
print(r.stdout, end="")

# ---- 6) 사고 재현: 내 파일 이름이 표준 라이브러리를 가린다
print("\n=== 6) csv.py 라는 파일을 만들면 ===")
(work / "csv.py").write_text("# 실습용으로 만든 내 파일\nrows = []\n", encoding="utf-8")
(work / "load.py").write_text("import csv\nprint(csv.DictReader)\n", encoding="utf-8")
r = subprocess.run([sys.executable, "load.py"], capture_output=True, text=True, cwd=work)
print("  ", r.stderr.strip().splitlines()[-1])
print("   → 스크립트 폴더의 csv.py 가 표준 라이브러리 csv 보다 먼저 찾아졌다")

shutil.rmtree(work)
