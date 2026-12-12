"""명령줄 진입점: hanbit-report <주문CSV>"""
import sys
from pathlib import Path

from hanbit_tools.report import summarize


def main() -> None:
    if len(sys.argv) != 2:
        print("사용법: hanbit-report <주문CSV>", file=sys.stderr)
        raise SystemExit(2)
    print(summarize(Path(sys.argv[1])))


if __name__ == "__main__":
    main()
