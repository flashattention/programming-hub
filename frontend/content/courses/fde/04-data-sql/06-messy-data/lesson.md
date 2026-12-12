---
title: "지저분한 데이터 다루기: pandas·Polars·DuckDB로 CSV·엑셀 정리"
summary: "고객이 보낸 CSV·엑셀에는 인코딩·날짜 형식·쉼표 금액·단위·중복·결측이 섞여 있습니다. 프로파일링으로 문제를 먼저 세고, pandas로 타입·문자열·날짜·단위·중복을 정리하며, Polars와 DuckDB로 큰 파일을 빠르게 훑는 절차를 한빛물류 주문 데이터로 익힙니다."
duration: 70
level: 중급
tags: [python, pandas, polars, duckdb, data-cleaning, csv, encoding, data-quality]
requiresKey: false
objectives:
  - 인코딩·구분자·날짜·숫자 형식이 섞인 파일을 읽고 프로파일링할 수 있다
  - 결측·중복·단위 불일치를 정의하고 pandas로 정규화된 표를 만들 수 있다
  - 검증 규칙과 격리(quarantine)로 잘못된 행을 안전하게 분리할 수 있다
  - Polars와 DuckDB를 상황에 맞게 골라 큰 파일을 빠르게 집계할 수 있다
  - 원본을 보존하고 재현 가능한 정리 파이프라인을 설계할 수 있다
---

## 왜 필요한가요?

한빛물류 고객사가 주문 데이터를 보냈습니다. 파일 이름은 `주문내역_최종_진짜최종.csv`입니다. 열어 보니 이런 값이 섞여 있습니다.

- 날짜가 `2026-04-01`, `2026/04/01`, `04/02/2026`, `2026.04.04`로 제각각입니다.
- 금액이 `17000`, `"17,000"`, `₩17,000`처럼 다릅니다.
- 단위가 `kg`, `g`, `EA`, `ea`, `boxes`로 섞여 있고, 무게는 어떤 행은 그램, 어떤 행은 킬로그램입니다.
- 같은 주문이 두 번 들어 있고, 수량이 `-1`인 행과 지역이 빈 행이 있습니다.
- 파일을 UTF-8로 읽으면 한글이 깨지고, 엑셀에서는 날짜가 숫자로 보입니다.

이 상태로 매출을 집계하면 숫자는 그럴듯하지만 틀립니다. 중복 주문이 두 번 더해지고, 그램 단위 무게가 킬로그램으로 계산되고, 취소 주문이 매출에 포함됩니다. **정리의 첫 단계는 고치는 것이 아니라 세는 것입니다.** 무엇이 얼마나 잘못됐는지 프로파일링한 뒤, 하나씩 정규화합니다.

## 핵심 개념 1: 읽기 전에 프로파일링

데이터를 읽자마자 `dropna()`나 `replace()`를 적용하면, 나중에 "왜 숫자가 달라졌지"를 설명할 수 없습니다. 먼저 다음을 봅니다.

```python
import pandas as pd

df = pd.read_csv("data/messy_orders.csv", encoding="utf-8")
print(df.shape)
print(df.dtypes)
print(df.isna().sum())
print(df.nunique())
print(df[df.duplicated("order_id", keep=False)])
```

- **모양**: 행·열 수. 원본 시스템의 건수와 맞는지 확인합니다.
- **타입**: 숫자가 문자열로 읽혔는지, 날짜가 문자열인지 봅니다. 쉼표나 통화 기호가 있으면 숫자 열도 문자열이 됩니다.
- **결측**: `NaN`, 빈 문자열, `-`, `N/A`가 모두 결측은 아닙니다. 업무에서 "모름"인지 "0"인지 먼저 정의합니다.
- **중복**: 완전히 같은 행인지, 주문 ID 같은 **업무 키**가 중복인지 구분합니다.
- **값의 종류**: `unit`, `status`, `region`의 고유값을 보고 표기 불일치를 찾습니다.
- **범위**: 수량이 0 이하인지, 금액이 음수인지, 날짜가 미래인지 확인합니다.

> [!TIP]
> 프로파일링 결과를 `profile.md`나 노트북에 남깁니다. "원본 12행, 주문 ID 11개, 중복 1쌍, 수량 0 이하 1행, 지역 결측 2행"처럼 **숫자로 기록**해야 정리 후 검증할 수 있습니다.

## 핵심 개념 2: 인코딩과 파일 형식

한국어 CSV에서 자주 만나는 인코딩은 UTF-8, UTF-8 BOM, CP949(EUC-KR 계열)입니다.

```python
pd.read_csv(path, encoding="utf-8-sig")   # BOM 이 있는 UTF-8
pd.read_csv(path, encoding="cp949")       # 엑셀에서 저장한 CP949
```

- UTF-8 BOM이 있으면 첫 열 이름에 `\ufeff`가 붙을 수 있습니다. `utf-8-sig`로 읽으면 제거됩니다.
- CP949 파일을 UTF-8로 읽으면 `UnicodeDecodeError`가 나거나 글자가 깨집니다. 먼저 바이트를 확인하고, 가능하면 원본 시스템에 UTF-8로 내보내 달라고 요청합니다.
- 구분자가 쉼표가 아닐 수 있습니다. 유럽식 `;`, 탭, 파이프도 있습니다. `sep=";"`, `sep="\t"`로 지정합니다.
- 엑셀 `.xlsx`는 `pd.read_excel(path, sheet_name=...)`로 읽습니다. 샌드박스에서는 `openpyxl`이 설치되어 있습니다. 날짜 셀은 엑셀 내부 숫자로 저장될 수 있으므로 `dtype`과 날짜 변환을 확인합니다.

엑셀은 CSV보다 함정이 많습니다. 시트가 여러 개면 `sheet_name=None`으로 모두 읽어 어느 시트가 진짜 데이터인지 확인하고, 병합 셀·소계 행·숨은 열·수식이 섞여 있을 수 있습니다. 화면에 보이는 표시 형식(`2026-04-01`)과 실제 셀 값(44927 같은 날짜 일련번호)이 다를 수 있으므로, 읽은 뒤 타입과 첫 행을 반드시 출력해 봅니다. `openpyxl`로 셀을 직접 순회하면 병합 셀과 수식 위치를 더 세밀하게 다룰 수 있지만, 먼저 `pandas`로 읽어 구조를 파악하는 편이 빠릅니다.

> [!WARNING]
> `errors="ignore"`나 `errors="replace"`로 대충 읽으면 깨진 글자가 조용히 섞입니다. 인코딩을 먼저 맞추고, 정말 필요한 경우에만 대체 문자를 쓰며 **깨진 행 수를 기록**합니다.

## 핵심 개념 3: 타입과 문자열 정리

### 날짜

```python
df["order_date"] = pd.to_datetime(df["order_date"], format="mixed", errors="coerce")
```

- `format="mixed"`는 행마다 다른 형식을 시도합니다. 실패한 값은 `NaT`가 됩니다.
- `errors="coerce"`는 파싱 실패를 예외 대신 결측으로 바꿉니다. 실패 건수를 반드시 확인합니다.
- `04/02/2026`은 지역에 따라 4월 2일 또는 2월 4일입니다. `dayfirst=True/False`를 명시하고, 원본 규칙을 문서화합니다.
- 시간대가 있으면 `utc=True`로 통일하거나, 업무 시간대를 명시합니다.

### 숫자와 금액

```python
df["amount"] = (
    df["amount"].astype("string")
    .str.replace(",", "", regex=False)
    .str.replace("₩", "", regex=False)
    .astype("Int64")
)
```

금액은 부동소수점(`float`)보다 정수 최소 단위나 `Decimal`이 안전합니다. `NaN`이 섞이면 `Int64`(nullable integer)를 씁니다. 통화가 여러 개면 통화 열을 따로 두고 환율 적용 시점을 기록합니다.

### 문자열

```python
for col in ["order_id", "customer", "region", "unit", "status"]:
    df[col] = df[col].astype("string").str.strip()

df["status"] = df["status"].str.upper().replace({"CANCELED": "CANCELLED"})
df["unit"] = df["unit"].str.upper().replace({"BOXES": "BOX"})
```

- 앞뒤 공백, 전각 공백, 대소문자를 통일합니다.
- 코드값은 가능하면 **허용 목록**으로 검증합니다. `PAID`, `SHIPPED`, `CANCELLED`, `PENDING` 외의 값은 격리합니다.
- 고객 이름은 표기 차이(`(주)대성`, `대성상사`)가 많습니다. ID가 있으면 ID를 키로 쓰고, 이름은 표시용으로 둡니다.

## 핵심 개념 4: 결측·중복·단위

### 결측

결측은 세 가지로 나눠 다룹니다.

1. **버릴 수 있는 결측**: 필수 키(주문 ID)가 없는 행. 원본 시스템에 다시 요청합니다.
2. **채울 수 있는 결측**: 지역이 없으면 `"미확인"`으로 표시하고, 나중에 보완 대상으로 집계합니다.
3. **의미 있는 결측**: 무게가 없는 행은 0kg이 아니라 "무게 미상"입니다. `weight_missing` 같은 플래그를 둡니다.

```python
df["weight_missing"] = df["weight"].isna()
df["weight_kg"] = pd.to_numeric(df["weight"], errors="coerce")
df.loc[df["unit"] == "G", "weight_kg"] /= 1000
df.loc[df["unit"] == "G", "unit"] = "KG"
df["weight_kg"] = df["weight_kg"].fillna(0.0)
df["region"] = df["region"].fillna("미확인")
```

### 중복

```python
df = df.drop_duplicates("order_id", keep="first")
```

- 완전 중복은 `drop_duplicates()`로 제거합니다.
- 업무 키 중복은 **어느 행을 남길지** 규칙이 필요합니다. 최신 수정본, 상태가 더 진행된 행, 금액이 맞는 행 등입니다.
- 중복을 지우기 전에 `groupby("order_id").size()`로 몇 쌍인지, 값이 정말 같은지 확인합니다.
- 중복 제거 후 행 수가 원본 시스템의 주문 수와 맞는지 검증합니다.

### 단위

단위 변환은 **기준 단위를 하나 정하고** 그 단위로 모읍니다.

| 원본 | 기준 | 변환 |
|---|---|---|
| g | kg | ÷ 1000 |
| kg | kg | 그대로 |
| ea, EA | EA | 대문자 |
| boxes | BOX | 대문자 |

무게와 수량을 혼동하지 않습니다. `qty`는 개수, `weight`는 무게입니다. 단위가 `EA`인데 무게가 500g이면 "개당 무게"인지 "총 무게"인지 업무에 확인해야 합니다.

## 핵심 개념 5: 검증과 격리

정리한 표가 정말 맞는지 검증합니다.

- **스키마 검증**: 열 이름·타입·NULL 허용 여부. `pandera`나 `pydantic`으로 코드화할 수 있습니다.
- **값 검증**: 수량 > 0, 금액 ≥ 0, 상태가 허용 목록 안, 날짜가 업무 기간 안.
- **참조 검증**: 고객 ID가 고객 테이블에 존재하는지, 상품 코드가 상품 테이블에 있는지.
- **총량 검증**: 정리 전후 행 수, 주문 수, 금액 합계를 비교합니다. 중복 제거로 줄어든 건수와 사유를 기록합니다.
- **격리(quarantine)**: 잘못된 행을 버리지 않고 별도 파일·테이블에 사유와 함께 남깁니다. 나중에 고객에게 "이 3건은 날짜가 없어 제외했습니다"라고 말할 수 있어야 합니다.

```python
bad = df[(df["qty"] <= 0) | (df["amount"] < 0) | (~df["status"].isin(["PAID", "SHIPPED", "CANCELLED", "PENDING"]))]
good = df.drop(bad.index)
```

검증 규칙은 코드로 남기면 재사용할 수 있습니다. `pandera`로 스키마를 선언하면 타입·범위·허용값을 한곳에서 검사할 수 있습니다.

```python
import pandera.pandas as pa

schema = pa.DataFrameSchema({
    "order_id": pa.Column(str, unique=True),
    "qty": pa.Column(int, pa.Check.gt(0)),
    "amount": pa.Column(int, pa.Check.ge(0)),
    "status": pa.Column(str, pa.Check.isin(["PAID", "SHIPPED", "CANCELLED", "PENDING"])),
    "order_date": pa.Column(pa.DateTime),
})
schema.validate(good)
```

검증 실패는 예외로 끝내기보다, **어느 행이 어느 규칙을 위반했는지** 수집해 격리 파일과 리포트로 남깁니다. 그래야 고객에게 "이 3건은 수량이 0 이하라 제외했습니다"라고 근거를 제시할 수 있습니다.

검증은 비용이 싼 규칙부터 실행합니다. 먼저 행 수·열 이름·타입 같은 구조 검사를 하고, 그다음 값 범위·허용 목록·참조 무결성을 봅니다. 구조가 깨진 표에 복잡한 업무 규칙을 적용하면 오류 메시지가 엉뚱한 곳에서 터집니다. 실패한 행은 원본과 함께 `quarantine/`에 남기고, 재처리할 때 같은 규칙을 다시 적용할 수 있게 합니다.

> [!IMPORTANT]
> 정리 결과를 원본 파일에 덮어쓰지 않습니다. 원본은 읽기 전용으로 보관하고, 정리된 결과는 새 파일·새 테이블에 씁니다. 그래야 규칙이 바뀌었을 때 다시 처리할 수 있고, 감사도 가능합니다.

## 핵심 개념 6: Polars와 DuckDB

pandas는 유연하지만 큰 파일에서는 메모리와 속도가 아쉬울 수 있습니다.

- **Polars**: 컬럼 지향, Rust 기반, 지연 평가(`scan_csv().filter().collect()`)로 큰 파일을 스트리밍 처리합니다. 문법이 pandas와 다르므로 팀의 익숙도와 생태계를 봅니다.
- **DuckDB**: 로컬 파일을 SQL로 직접 질의합니다. `read_csv_auto('file.csv')`로 스키마를 추론하고, `GROUP BY`·조인·윈도를 SQL로 씁니다. 분석가가 SQL에 익숙하면 빠르게 검증할 수 있습니다.

```python
import polars as pl
df = pl.read_csv("data/messy_orders.csv")
print(df.group_by("status").len().sort("status"))
```

```python
import duckdb
print(duckdb.sql("""
    SELECT status, COUNT(*) AS n
    FROM read_csv_auto('data/messy_orders.csv')
    GROUP BY status
    ORDER BY status
""").fetchall())
```

> [!NOTE]
> 이 샌드박스에서는 DuckDB 연결이 주소 공간 제한에 걸려 실행 예제에서 제외했습니다. 위 코드는 실제 로컬 환경에서 사용하는 예시로 읽고, 실행 예제는 `examples/03_polars.py`에서 Polars를 확인합니다.

도구를 바꾸는 것이 목적이 아닙니다. **같은 정리 규칙을 더 빠르게, 더 재현 가능하게** 적용하는 것이 목적입니다. 작은 파일은 pandas로 충분하고, 큰 파일이나 SQL 검증이 필요할 때 Polars/DuckDB를 고려합니다.

▶ 오른쪽 IDE의 `examples/03_polars.py`를 실행해 보세요. 같은 CSV를 Polars로 읽어 상태별 건수를 세고, 대소문자를 통일한 뒤 다시 묶는 차이를 볼 수 있습니다.

## 실무에서는

**데이터 계약(data contract)을 먼저 합의합니다.** 고객에게 "주문 ID는 필수, 날짜는 ISO 8601, 금액은 원 단위 정수, 단위는 EA/KG/BOX"처럼 형식을 문서로 정합니다. 가능하면 원본 시스템에서 바로 정규화된 형식으로 받는 것이 가장 좋습니다.

**정리 파이프라인을 코드로 만듭니다.** 노트북에서 한 번 정리하고 끝내지 말고, 읽기 → 프로파일링 → 정리 → 검증 → 게시/격리를 스크립트로 만듭니다. 입력 파일 해시와 실행 시각, 행 수, 격리 건수를 로그로 남깁니다.

**멱등하게 만듭니다.** 같은 파일을 두 번 처리해도 결과가 같아야 합니다. 중복 제거 키와 업서트 규칙을 정하고, 재처리 시 이전 결과를 덮어쓸지 새 버전으로 남길지 결정합니다.

**작은 표본으로 먼저 검증합니다.** 전체를 돌리기 전에 100행 표본으로 규칙을 확인하고, 경계값(빈 값, 음수, 매우 큰 값, 이상한 날짜)을 테스트합니다.

**고객과 숫자로 확인합니다.** "정리했습니다"가 아니라 "원본 12행 중 중복 1건, 수량 오류 1건을 제외해 10건으로 만들었고, 금액 합계는 X원입니다"처럼 건수와 합계를 제시합니다. 고객이 기대한 숫자와 다르면 정리 규칙을 고치기 전에 원본 정의를 다시 확인합니다.

**흔한 실수**를 정리합니다.

- `dropna()`로 모든 결측 행을 지워 중요한 데이터를 잃습니다.
- `inplace=True`를 남발해 원본을 추적할 수 없게 만듭니다.
- 중복을 지우기 전에 왜 중복인지 확인하지 않습니다.
- 단위를 확인하지 않고 숫자만 더합니다.
- 금액을 float로 계산해 반올림 오차를 만듭니다.
- 정리 결과를 원본에 덮어씁니다.
- 인코딩 오류를 `errors="ignore"`로 숨깁니다.

```mermaid
flowchart LR
    A["원본 파일"] --> B["읽기·인코딩 확인"]
    B --> C["프로파일링"]
    C --> D["정리·정규화"]
    D --> E{"검증 통과?"}
    E -->|"예"| F["게시"]
    E -->|"아니오"| G["격리·사유 기록"]
    G --> H["고객 확인·재처리"]
```

## 정리

- 정리는 고치기 전에 세는 것에서 시작합니다. 모양·타입·결측·중복·값의 종류·범위를 프로파일링합니다.
- 인코딩(UTF-8/BOM/CP949), 구분자, 날짜 형식, 쉼표·통화 금액을 먼저 확인하고 타입을 정규화합니다.
- 결측은 버릴 것·채울 것·의미 있는 결측으로 나누고, 중복은 업무 키와 보존 규칙을 정해 제거합니다.
- 단위는 기준 단위로 통일하고, 검증 규칙과 격리로 잘못된 행을 안전하게 분리합니다.
- pandas로 정교하게, Polars/DuckDB로 빠르게 처리하되, 원본 보존·재현성·멱등성·검증 로그를 함께 설계합니다. 정리 결과는 원본과 분리해 새 파일·새 테이블로 남깁니다.

## 다음 강의 예고

다음 모듈 [웹·API·시스템 통합](/courses/fde/05-web-api-integration/01-http-rest)에서는 고객 시스템과 데이터를 주고받는 HTTP·REST, 인증, FastAPI 서비스, 외부 API 통합, 레거시 연동을 다룹니다. 이번 강의에서 정리한 데이터가 API 응답과 파이프라인의 입력으로 이어집니다.

## 더 읽을거리

- [pandas — IO tools (CSV, Excel, 인코딩)](https://pandas.pydata.org/docs/user_guide/io.html)
- [Polars — Getting started](https://docs.pola.rs/)
- [DuckDB — CSV import](https://duckdb.org/docs/data/csv/overview.html)
