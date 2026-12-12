"""주문 목록 요약."""
import csv
from pathlib import Path

# TODO 3: 이 import 는 report.py 가 있는 폴더에서 직접 실행할 때만 우연히 동작합니다.
#         패키지 안의 형제 모듈은 상대 import(from .money ...) 또는
#         패키지 이름부터 쓰는 절대 import(from hanbit_tools.money ...)로 가져오세요.
from money import parse_amount


def summarize(csv_path: Path) -> str:
    """주문 CSV 를 읽어 '총 6건 · 금액 2,483,000원 · 예외 2건' 형식의 한 줄 요약을 만든다.
    예외 = FAILED 또는 RETURNED."""
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    total = sum(parse_amount(r["amount"]) for r in rows)
    exceptions = sum(1 for r in rows if r["status"] in {"FAILED", "RETURNED"})
    return f"총 {len(rows)}건 · 금액 {total:,}원 · 예외 {exceptions}건"
