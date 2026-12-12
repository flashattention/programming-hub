"""명령줄 진입점: hanbit-report <주문CSV>"""
import sys
from pathlib import Path

from hanbit_tools.report import summarize


def main() -> None:
    if len(sys.argv) != 2:
        print("사용법: hanbit-report <주문CSV>", file=sys.stderr)
        raise SystemExit(2)
    print(summarize(Path(sys.argv[1])))


# TODO 4: 지금은 이 모듈을 import 만 해도 main() 이 실행됩니다.
#         (다른 코드가 'from hanbit_tools.cli import main' 만 해도 사용법 오류로 프로그램이 끝나 버립니다)
#         직접 실행할 때만 main() 이 돌도록 바꾸세요.
main()
