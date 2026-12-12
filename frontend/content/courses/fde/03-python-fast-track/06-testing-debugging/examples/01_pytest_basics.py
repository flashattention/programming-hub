# hub: pytest
"""예제 1: pytest 기본기 — 이 파일은 python 이 아니라 pytest 로 실행됩니다 (위의 hub: pytest 지시어)

pytest 는 test_ 로 시작하는 함수를 찾아 실행하고, 그 안의 assert 가 실패하면 무엇이 달랐는지 보여 줍니다.
아래 함수들은 앞 강의에서 만든 한빛물류 도구를 흉내 낸 '테스트 대상'입니다.
"""
import csv
from pathlib import Path

import pytest


# ---- 테스트 대상 (실제 프로젝트에서는 hanbit_tools 패키지에서 import 합니다)
def parse_amount(text: str) -> int:
    cleaned = text.replace(",", "").replace("원", "").strip()
    if not cleaned:
        raise ValueError("금액이 비어 있음")
    return int(cleaned)


def shipping_fee(region: str, weight_kg: float) -> int:
    fee = 3000 if weight_kg <= 5 else 5000 if weight_kg <= 20 else 8000
    return fee + (3000 if region == "제주" else 0)


def total_amount(csv_path: Path) -> int:
    with open(csv_path, encoding="utf-8", newline="") as f:
        return sum(parse_amount(r["amount"]) for r in csv.DictReader(f))


# ---- 1) 가장 단순한 테스트: 준비 → 실행 → 확인
def test_parse_amount_with_comma_and_won():
    result = parse_amount("290,000원")
    assert result == 290000


# ---- 2) 예외가 '나야 하는' 경우
def test_parse_amount_rejects_blank():
    with pytest.raises(ValueError, match="비어 있음"):
        parse_amount("   ")


def test_parse_amount_rejects_text():
    with pytest.raises(ValueError):
        parse_amount("확인중")


# ---- 3) 같은 검사를 여러 입력으로: parametrize
@pytest.mark.parametrize(
    ("region", "weight", "expected"),
    [
        ("서울", 5, 3000),       # 경계값: 정확히 5kg
        ("서울", 5.1, 5000),
        ("부산", 20, 5000),      # 경계값: 정확히 20kg
        ("부산", 20.5, 8000),
        ("제주", 1, 6000),
        ("제주", 25, 11000),
    ],
)
def test_shipping_fee(region, weight, expected):
    assert shipping_fee(region, weight) == expected


# ---- 4) fixture: 테스트마다 새로 준비되는 재료. tmp_path 는 pytest 가 주는 임시 폴더
@pytest.fixture
def orders_csv(tmp_path: Path) -> Path:
    p = tmp_path / "orders.csv"
    p.write_text('order_id,amount\nHB-3001,"290,000"\nHB-3002,84000원\n', encoding="utf-8")
    return p


def test_total_amount_reads_messy_amounts(orders_csv: Path):
    assert total_amount(orders_csv) == 374000


def test_fixture_is_fresh_each_time(orders_csv: Path):
    # 앞 테스트와 다른 임시 폴더다 — 테스트끼리 서로 영향을 주지 않는다
    orders_csv.write_text("order_id,amount\n", encoding="utf-8")
    assert total_amount(orders_csv) == 0
