"""과제: 수집 → 검증 → 변환 → 리포트 → 발행 파이프라인을 완성하세요.

구현할 것
1) Order 모델
   - order_id: str, Field(pattern=r"^HB-\\d+$")
   - region: str, Field(min_length=1)
   - qty: int, Field(gt=0)
   - unit_price: int, Field(ge=0)
   - discount: float, Field(ge=0, le=0.5)
   - ordered_at: date
2) parse_csv(text) -> list[dict]
   - csv.DictReader로 모든 행을 dict 리스트로 반환
3) validate_rows(rows) -> (list[Order], list[dict])
   - 데이터는 2행부터 시작(line_no = index + 2)
   - 통과한 Order와 거부 사유를 분리
   - 거부 항목: {"line": int, "order_id": str | None,
                "errors": [{"field": "...", "type": "..."}]}
4) transform(orders) -> pd.DataFrame
   - model_dump(mode="json")로 DataFrame 생성
   - ordered_at을 datetime으로 변환
   - net = qty * unit_price * (1 - discount)
   - order_id 중복은 마지막 행 유지
   - order_id 오름차순, 인덱스 초기화
5) build_report(orders, rejected) -> dict
   - schema_version 1
   - rows_in = len(orders) + len(rejected)
   - accepted, rejected, duplicates_removed
   - revenue = round(float(net 합계), 2)
   - by_region: region 오름차순, [{"region","revenue","orders"}]
6) publish(report, path) -> str
   - json.dumps(..., ensure_ascii=False, indent=2, sort_keys=True) + "\n"
   - 같은 디렉터리의 `.tmp` 파일에 쓰고 os.replace로 교체
   - sha256 hexdigest 반환

실행: python exercise.py
정답: solution.py
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
from datetime import date
from pathlib import Path

import pandas as pd
from pydantic import BaseModel, Field


class Order(BaseModel):
    # TODO: 제약을 채우세요.
    order_id: str
    region: str
    qty: int
    unit_price: int
    discount: float
    ordered_at: date


def parse_csv(text: str) -> list[dict]:
    # TODO
    return []


def validate_rows(rows: list[dict]) -> tuple[list[Order], list[dict]]:
    # TODO
    return [], []


def transform(orders: list[Order]) -> pd.DataFrame:
    # TODO
    return pd.DataFrame()


def build_report(orders: list[Order], rejected: list[dict]) -> dict:
    # TODO
    return {}


def publish(report: dict, path: Path) -> str:
    # TODO
    return ""


# ---- 자가 채점 (exercise.py와 solution.py가 동일해야 합니다)
if __name__ == "__main__":
    import tempfile

    from pydantic import ValidationError

    CSV_TEXT = '''order_id,region,qty,unit_price,discount,ordered_at
HB-1,서울,2,1000,0.1,2026-12-01
HB-2,"서울,강남",1,2500,0.0,2026-12-01
BAD,서울,0,1000,0.0,2026-12-02
HB-1,서울,3,1000,0.1,2026-12-02
HB-3,부산,1,800,0.5,2026-12-03
'''

    try:
        rows = parse_csv(CSV_TEXT)
        assert len(rows) == 5, "CSV의 모든 데이터 행을 읽어야 합니다"
        assert rows[1]["region"] == "서울,강남", "따옴표 안 쉼표를 csv 모듈로 처리해야 합니다"

        valid, rejected = validate_rows(rows)
        assert len(valid) == 4, "유효한 행은 4개입니다"
        assert len(rejected) == 1, "잘못된 qty 행 1개를 거부해야 합니다"
        assert rejected[0]["line"] == 4, "거부 행의 원본 줄 번호는 4입니다"
        assert any(err["field"] == "qty" for err in rejected[0]["errors"]), "거부 사유에 필드 이름을 남겨야 합니다"
        assert all(isinstance(order, Order) for order in valid), "통과한 행은 Order 모델이어야 합니다"

        try:
            Order.model_validate(
                {
                    "order_id": "BAD",
                    "region": "서울",
                    "qty": 0,
                    "unit_price": 1000,
                    "discount": 0.0,
                    "ordered_at": "2026-12-01",
                }
            )
        except ValidationError:
            pass
        else:
            raise AssertionError("Order 모델에 pattern·gt·ge 제약이 필요합니다")

        df = transform(valid)
        assert len(df) == 3, "중복 order_id를 제거하면 3행입니다"
        assert df["order_id"].tolist() == ["HB-1", "HB-2", "HB-3"], "order_id 오름차순이어야 합니다"
        assert df["net"].round(2).tolist() == [2700.0, 2500.0, 400.0], "중복은 마지막 행을 유지하고 net을 계산하세요"

        report = build_report(valid, rejected)
        assert report["schema_version"] == 1, "schema_version을 포함하세요"
        assert report["rows_in"] == 5, "rows_in은 입력 행 수입니다"
        assert report["accepted"] == 4 and report["rejected"] == 1, "품질 지표를 확인하세요"
        assert report["duplicates_removed"] == 1, "중복 제거 수를 기록하세요"
        assert report["revenue"] == 5600.0, "총 순매출을 확인하세요"
        assert [item["region"] for item in report["by_region"]] == ["부산", "서울", "서울,강남"], "지역 정렬을 확인하세요"
        assert report["by_region"][1] == {"region": "서울", "revenue": 2700.0, "orders": 1}, "지역별 매출을 확인하세요"

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            first = publish(report, path)
            second = publish(report, path)
            assert len(first) == 64, "sha256 hexdigest를 반환해야 합니다"
            assert first == second, "같은 리포트는 같은 해시여야 합니다"
            assert path.exists(), "리포트 파일이 생성되어야 합니다"
            assert not path.with_suffix(".json.tmp").exists(), "임시 파일이 남으면 안 됩니다"
            assert json.loads(path.read_text(encoding="utf-8")) == report, "저장된 JSON이 리포트와 같아야 합니다"

        print("✅ 모든 테스트 통과!")
    except Exception as e:
        print(f"❌ 아직 통과하지 못했습니다: {e}")
        raise SystemExit(1)
