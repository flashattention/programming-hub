---
title: "미니 프로젝트: 수집·검증·변환·리포트 파이프라인"
summary: "CSV 원본을 읽어 Pydantic으로 행 단위 검증을 수행하고, 거부된 행을 이유와 함께 분리하며, pandas로 중복 제거·파생 열·지역 집계를 만들고, 원자적 쓰기로 재현 가능한 JSON 리포트를 발행하는 작은 데이터 파이프라인을 완성합니다."
duration: 70
level: 중급
tags: [python, data-pipeline, pydantic, pandas, csv, validation, atomic-write, reporting]
requiresKey: false
objectives:
  - 수집·검증·변환·리포트·발행 단계를 분리한 파이프라인을 설계할 수 있다
  - CSV 원본을 보존하며 Pydantic으로 행 단위 검증과 거부 사유 수집을 수행할 수 있다
  - pandas로 중복 제거·파생 열·그룹 집계를 결정적으로 구성할 수 있다
  - 품질 지표가 포함된 리포트 스키마를 만들고 검증할 수 있다
  - 임시 파일과 os.replace로 원자적이고 멱등적인 발행을 구현할 수 있다
---

## 왜 필요한가요?

앞선 강의에서 NumPy·pandas·Polars·Arrow·Pydantic을 각각 배웠습니다. 현업에서는 이 도구들이 **하나의 흐름**으로 연결됩니다. 원본 파일을 읽고, 잘못된 행을 걸러내고, 표준화하고, 지표를 계산하고, 다른 시스템이 읽을 리포트를 발행합니다.

파이프라인이 무너지는 지점은 대개 계산이 아니라 **경계**입니다. 인코딩이 다른 CSV, 쉼표가 든 따옴표 필드, 갑자기 등장한 빈 값, 중복 주문, 중간에 죽어 반쯤 쓰인 JSON 파일. 이런 문제를 한 번에 처리하려고 하면 코드가 거대해지고, 어디서 데이터가 손실됐는지 알 수 없습니다.

이 프로젝트는 **작지만 끝까지 동작하는 파이프라인**을 만듭니다. 핵심 원칙은 다음과 같습니다.

- 원본은 보존하고, 변환은 단계별로 분리합니다.
- 검증 실패는 버리지 않고 이유와 함께 격리합니다.
- 결과는 결정적으로 만들고, 발행은 원자적으로 합니다.
- 품질 지표를 결과에 포함해 스스로 상태를 설명합니다.

## 핵심 개념 1: 파이프라인 단계와 계약

파이프라인은 다음 단계로 나뉩니다.

```mermaid
flowchart LR
    A["수집<br/>CSV/JSON"] --> B["검증<br/>Pydantic"]
    B -->|"통과"| C["변환<br/>pandas"]
    B -->|"거부"| D["격리<br/>rejected.json"]
    C --> E["리포트<br/>집계·지표"]
    E --> F["발행<br/>원자적 쓰기"]
    F --> G["소비자<br/>API·BI"]
```

| 단계 | 입력 | 출력 | 실패 시 |
|---|---|---|---|
| 수집 | 파일·문자열 | 원본 행 | 읽기 오류 로그 |
| 검증 | 원본 행 | 모델·거부 목록 | 행 단위 격리 |
| 변환 | 모델 | 정규화 표 | 파이프라인 중단 |
| 리포트 | 표·거부 목록 | JSON dict | 스키마 검증 |
| 발행 | 리포트 | 파일·해시 | 이전 결과 유지 |

각 단계는 **명시적인 계약**을 가집니다. 검증 단계는 "이 모델을 만족하는 행만 통과시킨다"는 계약이고, 리포트 단계는 "이 키와 타입을 가진 JSON을 만든다"는 계약입니다. 계약을 테스트로 고정하면 도구를 바꿔도 동작이 유지됩니다.

> [!IMPORTANT]
> 원본을 덮어쓰지 않습니다. 원본 파일은 그대로 두고, 정제 결과는 별도 경로에 씁니다. 그래야 문제가 생겼을 때 같은 입력으로 다시 실행할 수 있습니다.

## 핵심 개념 2: 수집과 원본 보존

CSV는 단순해 보이지만 따옴표·개행·인코딩 때문에 직접 `split(",")`하면 깨집니다. `csv.DictReader`를 씁니다.

```python
import csv
import io

RAW = """order_id,region,qty,unit_price,discount,ordered_at
HB-1,서울,2,1000,0.1,2026-12-01
HB-2,"서울,강남",1,2500,0.0,2026-12-01
"""

rows = list(csv.DictReader(io.StringIO(RAW)))
print(rows[1]["region"])   # 서울,강남
```

- `DictReader`는 첫 줄을 헤더로 사용합니다.
- 값은 모두 문자열입니다. 숫자 변환은 검증 단계에서 합니다.
- 빈 파일·헤더 불일치·인코딩 오류를 확인합니다.
- 파일을 읽을 때는 `encoding="utf-8-sig"`로 BOM을 처리할 수 있습니다.

원본 행에는 **행 번호**를 붙여 두면 거부 사유를 추적하기 좋습니다. 헤더가 1행이므로 데이터는 2행부터 시작합니다.

```python
def parse_csv(text: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(text))
    return [dict(row) for row in reader]
```

배치 ID·수집 시각·파일 해시를 메타데이터로 남기면 재실행과 감사에 도움이 됩니다. 다만 리포트 내용에 현재 시각을 넣으면 실행마다 결과가 달라지므로, 테스트에서는 고정하거나 메타데이터를 분리합니다.

## 핵심 개념 3: 검증과 격리

행 단위 검증은 Pydantic 모델로 수행합니다.

```python
from datetime import date
from pydantic import BaseModel, Field

class Order(BaseModel):
    order_id: str = Field(pattern=r"^HB-\d+$")
    region: str = Field(min_length=1)
    qty: int = Field(gt=0)
    unit_price: int = Field(ge=0)
    discount: float = Field(ge=0, le=0.5)
    ordered_at: date
```

검증 결과는 통과한 모델과 거부된 행으로 나눕니다.

```python
from pydantic import ValidationError

def validate_rows(rows: list[dict]) -> tuple[list[Order], list[dict]]:
    valid, rejected = [], []
    for line_no, row in enumerate(rows, start=2):
        try:
            valid.append(Order.model_validate(row))
        except ValidationError as exc:
            rejected.append(
                {
                    "line": line_no,
                    "order_id": row.get("order_id"),
                    "errors": [
                        {"field": ".".join(str(p) for p in err["loc"]), "type": err["type"]}
                        for err in exc.errors()
                    ],
                }
            )
    return valid, rejected
```

중요한 설계 결정은 다음과 같습니다.

- **한 행의 실패가 전체를 멈추지 않게** 합니다. 거부는 격리하고 나머지는 계속 처리합니다.
- 거부 사유에는 행 번호와 필드를 남깁니다. 원본 값을 그대로 로그에 남기면 개인정보가 노출될 수 있으므로 주의합니다.
- 거부율이 임계치를 넘으면 파이프라인을 실패시킬지 결정합니다. 예를 들어 10%를 넘으면 사람이 확인하게 합니다.
- 스키마가 바뀌면 모든 행이 거부될 수 있습니다. 헤더 검증을 먼저 합니다.

> [!WARNING]
> 검증 실패를 조용히 `None`으로 바꾸거나 기본값으로 채우면 데이터 왜곡이 됩니다. 채우기 정책은 명시적으로 정하고, 원본과 다른 값을 만들었다면 리포트에 기록합니다.

## 핵심 개념 4: 변환과 중복 제거

검증된 모델을 pandas DataFrame으로 바꿉니다.

```python
import pandas as pd

def transform(orders: list[Order]) -> pd.DataFrame:
    if not orders:
        return pd.DataFrame(columns=["order_id", "region", "net", "ordered_at"])
    df = pd.DataFrame([order.model_dump(mode="json") for order in orders])
    df["ordered_at"] = pd.to_datetime(df["ordered_at"])
    df["net"] = df["qty"] * df["unit_price"] * (1 - df["discount"])
    df = df.drop_duplicates(subset="order_id", keep="last")
    return df.sort_values("order_id").reset_index(drop=True)
```

- `model_dump(mode="json")`는 `date`를 ISO 문자열로 바꿔 DataFrame에 넣기 쉽게 합니다.
- `drop_duplicates(keep="last")`는 재전송·수정 주문에서 마지막 값을 남깁니다. 정책은 도메인에 따라 다릅니다.
- `sort_values`로 결과 순서를 고정하면 테스트와 해시가 안정됩니다.
- `reset_index(drop=True)`로 인덱스를 초기화합니다.

파생 열은 **한 곳에서** 계산합니다. 리포트와 원본 표에서 같은 공식을 반복하면 불일치가 생깁니다. `net` 계산을 함수로 두거나, 변환 단계에서만 만듭니다.

```python
def add_net(df: pd.DataFrame) -> pd.DataFrame:
    result = df.copy()
    result["net"] = result["qty"] * result["unit_price"] * (1 - result["discount"])
    return result
```

중복 제거 후 행 수가 줄었다면 품질 지표에 기록합니다. "몇 건이 중복이었는지"는 데이터 상태를 설명하는 중요한 정보입니다.

## 핵심 개념 5: 리포트와 품질 지표

리포트는 소비자가 바로 읽을 수 있는 JSON이어야 합니다.

```python
def build_report(orders: list[Order], rejected: list[dict]) -> dict:
    df = transform(orders)
    by_region = (
        df.groupby("region", as_index=False)
        .agg(revenue=("net", "sum"), orders=("order_id", "count"))
        .sort_values("region")
    )
    return {
        "schema_version": 1,
        "rows_in": len(orders) + len(rejected),
        "accepted": len(orders),
        "rejected": len(rejected),
        "duplicates_removed": len(orders) - len(df),
        "revenue": round(float(df["net"].sum()), 2),
        "by_region": [
            {"region": row.region, "revenue": round(float(row.revenue), 2), "orders": int(row.orders)}
            for row in by_region.itertuples()
        ],
        "rejections": rejected,
    }
```

리포트에 포함할 지표는 다음과 같습니다.

| 지표 | 의미 |
|---|---|
| `rows_in` | 입력 행 수 |
| `accepted` | 검증 통과 행 수 |
| `rejected` | 거부 행 수 |
| `duplicates_removed` | 중복 제거로 줄어든 행 수 |
| `revenue` | 순매출 합계 |
| `by_region` | 지역별 매출·주문 수 |
| `rejections` | 거부 사유 목록 |

`schema_version`을 넣으면 소비자가 호환성을 판단할 수 있습니다. 필드 추가는 대개 호환되지만, 이름 변경·타입 변경은 버전을 올립니다.

리포트 자체를 Pydantic 모델로 검증할 수도 있습니다.

```python
class RegionReport(BaseModel):
    region: str
    revenue: float
    orders: int

class Report(BaseModel):
    schema_version: int
    rows_in: int
    accepted: int
    rejected: int
    duplicates_removed: int
    revenue: float
    by_region: list[RegionReport]
    rejections: list[dict]
```

발행 전에 `Report.model_validate(report)`로 자기 검증을 하면 소비자에게 잘못된 스키마가 나가는 것을 막습니다.

## 핵심 개념 6: 원자적 발행과 멱등성

파일을 직접 열어 쓰다가 프로세스가 죽으면 반쯤 쓰인 JSON이 남습니다. 임시 파일에 쓰고 `os.replace`로 교체합니다.

```python
import hashlib
import json
import os
from pathlib import Path

def publish(report: dict, path: Path) -> str:
    payload = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(payload, encoding="utf-8")
    os.replace(tmp, path)
    return hashlib.sha256(payload.encode()).hexdigest()
```

- 같은 디렉터리에 임시 파일을 만들어야 `os.replace`가 원자적입니다.
- `sort_keys=True`와 고정 구분자로 바이트를 결정적으로 만듭니다.
- 반환한 SHA-256을 릴리스 노트·메타데이터에 기록합니다.
- 실패하면 이전 파일이 그대로 남습니다.

**멱등성**은 같은 입력으로 여러 번 실행해도 같은 결과를 만드는 성질입니다. 현재 시각·랜덤 값·딕셔너리 순서가 결과에 들어가면 멱등성이 깨집니다. 실행 시각은 리포트 본문이 아니라 별도 메타데이터 파일에 두거나, 인자로 받아 테스트에서 고정합니다.

```mermaid
flowchart TB
    A["입력"] --> B["검증"]
    B --> C["변환"]
    C --> D["리포트"]
    D --> E["임시 파일"]
    E --> F{"쓰기 성공?"}
    F -->|"예"| G["os.replace"]
    F -->|"아니오"| H["이전 파일 유지"]
    G --> I["해시 기록"]
```

재실행 시 이전 결과를 덮어쓸지, 버전별로 보관할지 정합니다. 감사가 필요하면 `reports/2026-12-13T00-00-00Z.json`처럼 실행 ID를 경로에 넣고, 최신본은 심볼릭 링크나 별도 포인터로 관리합니다. 다만 플랫폼에 따라 심볼릭 링크가 보존되지 않을 수 있으므로 배포 환경을 확인합니다.

## 실무에서는

**단계별 테스트를 만듭니다.** 파서는 따옴표·빈 값·BOM을, 검증은 경계값을, 변환은 중복·정렬을, 발행은 원자성·해시를 테스트합니다. 전체 파이프라인 테스트는 소수의 시나리오로 둡니다.

**품질 임계치를 정합니다.** 거부율·중복률·필수 필드 null 비율이 일정 수준을 넘으면 알립니다. 임계치는 데이터 특성에 따라 다르므로 하드코딩하지 않습니다.

**로깅과 관측성을 갖춥니다.** 실행 ID, 입력 파일 해시, 처리 행 수, 거부 수, 소요 시간을 구조화 로그로 남깁니다. 개인정보는 마스킹합니다.

**백필을 고려합니다.** 과거 데이터를 다시 처리할 때 같은 코드로 같은 결과가 나와야 합니다. 코드 버전과 입력 해시를 기록합니다.

**스키마 진화를 관리합니다.** 새 필드는 기본값과 함께 추가하고, 소비자가 무시할 수 있는지 확인합니다. 삭제·타입 변경은 버전을 올립니다.

**경계에서 보안을 지킵니다.** CSV 수식 주입(`=`, `+`, `-`, `@`로 시작하는 셀), 경로 탈출, 압축 폭탄을 고려합니다. 외부에서 받은 파일은 크기·행 수를 제한합니다.

흔한 실수는 다음과 같습니다.

- 검증 실패 행을 조용히 버립니다.
- 원본 파일을 덮어씁니다.
- 현재 시각을 리포트에 넣어 해시를 불안정하게 만듭니다.
- 중복 제거 정책을 정하지 않습니다.
- 발행 중 실패해 반쯤 쓰인 파일을 남깁니다.
- 거부 사유에 원본 개인정보를 그대로 기록합니다.

## 정리

- 파이프라인은 수집·검증·변환·리포트·발행 단계로 나누고 각 단계의 계약을 정합니다.
- 원본은 보존하고, CSV는 `csv` 모듈로 파싱합니다.
- Pydantic으로 행 단위 검증을 수행하고, 실패는 이유와 함께 격리합니다.
- pandas로 파생 열·중복 제거·그룹 집계를 결정적으로 구성합니다.
- 리포트에는 품질 지표와 스키마 버전을 포함합니다.
- 임시 파일과 `os.replace`로 원자적으로 발행하고, 해시로 결과를 식별합니다.

▶ 오른쪽 IDE의 `examples/01_validate.py`를 실행해 보세요. `examples/02_transform.py`는 중복 제거와 지역 집계를, `examples/03_publish.py`는 원자적 발행과 해시를 보여 줍니다.

## 다음 강의 예고

다음 모듈 [핵심 라이브러리: 웹·백엔드](/courses/python/10-web-backend-libraries/01-http-clients)에서는 HTTP 클라이언트, FastAPI, SQLAlchemy, 비동기 백엔드, 스크래핑, 서비스 설계로 넘어갑니다. 이번 프로젝트에서 만든 검증·리포트 패턴은 API 응답과 배치 작업에 그대로 재사용됩니다.

## 더 읽을거리

- [Pydantic — Models](https://docs.pydantic.dev/latest/concepts/models/)
- [pandas — Group by](https://pandas.pydata.org/docs/user_guide/groupby.html)
- [Python — csv](https://docs.python.org/3/library/csv.html)
- [Python — os.replace](https://docs.python.org/3/library/os.html#os.replace)
- [Data Engineering — Idempotency](https://en.wikipedia.org/wiki/Idempotence)
