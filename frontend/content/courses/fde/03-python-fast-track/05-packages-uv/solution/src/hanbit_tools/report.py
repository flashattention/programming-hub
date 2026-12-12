"""주문 목록 요약."""
import csv
from pathlib import Path

from .money import parse_amount


def summarize(csv_path: Path) -> str:
    """주문 CSV 를 읽어 '총 6건 · 금액 2,483,000원 · 예외 2건' 형식의 한 줄 요약을 만든다.
    예외 = FAILED 또는 RETURNED."""
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    total = sum(parse_amount(r["amount"]) for r in rows)
    exceptions = sum(1 for r in rows if r["status"] in {"FAILED", "RETURNED"})
    return f"총 {len(rows)}건 · 금액 {total:,}원 · 예외 {exceptions}건"
