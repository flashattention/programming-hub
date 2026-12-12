---
title: "파일·JSON·CSV·예외"
summary: "pathlib 으로 경로와 파일을 다루고, csv·json 모듈로 화주 주문 파일과 배송 앱 이벤트를 읽고 씁니다. 인코딩(CP949·BOM) 문제를 알아보고, try/except 로 나쁜 한 줄 때문에 전체 작업이 멈추거나 나쁜 줄이 조용히 사라지지 않도록 '줄 단위 격리'를 구현합니다."
duration: 60
level: 초급
tags: [python, pathlib, csv, json, 예외, 인코딩, 데이터정제]
requiresKey: false
objectives:
  - pathlib.Path 로 경로를 조합하고, 폴더를 만들고, 파일을 찾고 읽고 쓸 수 있다
  - csv.DictReader/DictWriter 와 json.loads/dumps 로 CSV·JSON·JSON Lines 를 올바르게 읽고 쓸 수 있다
  - UnicodeDecodeError 를 보고 CP949·BOM 같은 인코딩 문제를 진단하고 해결할 수 있다
  - try/except/else/finally 와 raise 로 예외를 구체적으로 잡고, 의미 있는 메시지를 담아 일으킬 수 있다
  - 나쁜 행을 이유와 함께 격리(quarantine)하고 정상 행만 처리하는 견고한 로더를 만들 수 있다
---

## 왜 필요한가요?

한빛물류의 화주들은 매일 아침 주문 파일을 메일로 보냅니다. 운영팀이 그것들을 모아 `orders_raw.csv` 하나로 붙여 두었습니다. 첫 몇 줄을 열어 보면 이렇습니다.

```text
order_id,order_date,shipper,region,item,qty,amount,status,memo
HB-3001,2026-04-13,대성상사,인천,스티로폼 박스,100,"290,000",DELIVERED,
HB-3002,2026/04/13,(주)대성상사,부산,포장박스(소),40,34000,DELIVERED,
HB-3003,2026.04.13,바다수산,부산,아이스팩,200,90000원,FAILED,"수취거부, 재연락 요망"
HB-3004,20260413,한결가구,경기,팔레트 랩,40,440000,DELIVERED,
```

날짜 형식이 네 가지, 같은 회사 이름이 두 가지, 금액에는 쉼표와 '원', 메모 칸에는 쉼표가 든 문장이 있습니다. 더 내려가면 날짜가 빈 줄, 13월, 금액이 "확인중"인 줄, 칸이 모자란 줄, 똑같은 줄이 두 번 들어간 곳도 있습니다.

이것이 FDE 가 현장에서 만나는 **진짜 데이터**입니다. 데모 데이터처럼 깨끗한 파일은 거의 오지 않습니다. 이 파일로 화주별 정산을 하려면 세 가지가 필요합니다.

1. 파일을 찾고 열고 쓰는 법 (pathlib)
2. CSV 와 JSON 을 "쉼표로 자르기"가 아니라 제대로 해석하는 법 (csv, json 모듈)
3. 나쁜 줄을 만났을 때 **전체가 죽지도, 조용히 넘어가지도 않게** 하는 법 (예외 처리)

세 번째가 이 강의의 핵심입니다. 고객 데이터 파이프라인이 실패하는 가장 흔한 이유는 복잡한 알고리즘이 아니라 "예상 못 한 한 줄"이기 때문입니다.

## 핵심 개념 1: pathlib — 경로는 문자열이 아니다

파일 경로를 `"data/" + name + ".csv"` 처럼 문자열로 이어 붙이면 슬래시가 빠지거나 두 번 들어가고, 윈도에서는 구분자가 달라 깨집니다. 표준 라이브러리 `pathlib` 의 `Path` 는 경로를 객체로 다룹니다.

```python
from pathlib import Path

data_dir = Path("data")
csv_path = data_dir / "orders_raw.csv"     # / 로 경로를 잇는다
csv_path.exists(), csv_path.is_file()      # 있나? 파일인가?
csv_path.name, csv_path.stem, csv_path.suffix   # 'orders_raw.csv', 'orders_raw', '.csv'
csv_path.parent                            # Path('data')
```

| 하는 일 | 코드 |
|---|---|
| 폴더 만들기(중간 폴더까지, 이미 있어도 OK) | `Path("out/2026-04-14").mkdir(parents=True, exist_ok=True)` |
| 파일 전체 읽기 / 쓰기 | `p.read_text(encoding="utf-8")` / `p.write_text(text, encoding="utf-8")` |
| 바이트로 읽기 / 쓰기 | `p.read_bytes()` / `p.write_bytes(data)` |
| 폴더 안 파일 찾기 | `sorted(inbox.glob("*.csv"))`, 하위 폴더까지 `glob("**/*.csv")` |
| 지우기 | `p.unlink(missing_ok=True)` |

`read_text` 는 파일 전체를 한 번에 메모리에 올립니다. 수십 MB 까지는 괜찮지만, 수 GB 로그라면 `with open(...)` 으로 한 줄씩 읽습니다.

```python
with open(csv_path, encoding="utf-8") as f:
    for line in f:              # 한 줄씩 흘려보낸다 — 메모리를 거의 쓰지 않는다
        ...
```

`with` 블록은 끝날 때(예외가 나도) **파일을 자동으로 닫아** 줍니다. 파일을 열었으면 항상 `with` 로 엽니다. 두 번째 인자는 모드입니다. `"r"`(읽기, 기본값), `"w"`(쓰기, **기존 내용을 지운다**), `"a"`(끝에 덧붙이기).

> [!WARNING]
> **상대 경로의 기준은 "스크립트가 있는 곳"이 아니라 "실행한 곳(작업 디렉터리)"입니다.** `python scripts/clean.py` 로 실행하면 `Path("data")` 는 `scripts/data` 가 아니라 실행한 폴더의 `data` 입니다. cron 에서 돌리면 작업 디렉터리가 홈 폴더라 "어제까지 잘 되던 스크립트가 파일을 못 찾는" 일이 생깁니다. 스크립트 기준 경로가 필요하면 `Path(__file__).parent / "data"` 를 씁니다.

### 인코딩: 글자를 바이트로 저장하는 규칙

파일은 결국 바이트의 나열이고, 그 바이트를 글자로 바꾸는 규칙이 **인코딩(encoding)** 입니다. 요즘 표준은 UTF-8 이지만, 한국 현장에서는 두 가지 예외를 자주 만납니다.

| 상황 | 증상 | 해결 |
|---|---|---|
| 오래된 엑셀·레거시 시스템이 내보낸 CSV (CP949, EUC-KR) | `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xc1…` | `encoding="cp949"` |
| 엑셀의 "CSV UTF-8" 저장 (BOM 이 붙음) | 첫 열 이름이 `'﻿order_id'` 가 되어 `row["order_id"]` 가 KeyError | `encoding="utf-8-sig"` |

BOM(Byte Order Mark)은 파일 맨 앞에 붙는 보이지 않는 표시입니다. 화면에서는 보이지 않는데 첫 열 이름에 들러붙어 `KeyError: 'order_id'` 를 일으키므로, 처음 보면 한참 헤맵니다. **`utf-8-sig` 는 BOM 이 있으면 떼고 없으면 그냥 읽으므로**, 엑셀에서 온 CSV 는 기본으로 `utf-8-sig` 로 엽니다.

`encoding=` 은 항상 명시합니다. 생략하면 운영체제 기본값을 쓰는데, 같은 코드가 내 맥북에서는 되고 고객의 윈도 서버에서는 깨지는 원인이 됩니다.

▶ 오른쪽 IDE의 `examples/01_pathlib_files.py` 를 실행해 보세요. 6번 구역에서 CP949 파일을 UTF-8 로 읽으면 어떤 오류가 나는지, BOM 이 붙은 파일의 첫 열 이름이 어떻게 보이는지 확인하세요.

## 핵심 개념 2: csv 와 json — 해석은 해석기에게

### CSV: split(",") 하지 않기

메모 칸에 `"수취거부, 재연락 요망"` 처럼 쉼표가 든 값이 있으면, CSV 는 그 값을 큰따옴표로 감쌉니다. `line.split(",")` 은 이 규칙을 모르므로 칸이 하나 더 생깁니다. 터미널 강의에서 `cut -d,` 의 한계로 봤던 바로 그 문제입니다. 표준 라이브러리 `csv` 모듈은 따옴표, 따옴표 안의 줄바꿈, 이스케이프까지 처리합니다.

```python
import csv

with open("data/orders_raw.csv", encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):       # 첫 줄(헤더)을 키로 하는 dict 가 한 줄씩
        print(row["order_id"], row["amount"])
```

- `DictReader` 는 각 행을 `{"order_id": "HB-3001", "amount": "290,000", ...}` dict 로 줍니다. **값은 전부 문자열**입니다. 숫자 변환은 우리 몫입니다.
- 칸이 모자란 행은 없는 칸의 값이 `None` 입니다. 칸이 남는 행은 남는 값이 `None` 키 아래 리스트로 들어갑니다. 둘 다 "이 행은 형식이 이상하다"는 신호입니다.
- `newline=""` 은 csv 모듈이 줄바꿈을 직접 처리하게 하라는 공식 권장 설정입니다. 쓰기에서 빠뜨리면 윈도에서 줄 사이에 빈 줄이 생깁니다.

쓰기는 `DictWriter` 입니다.

```python
with open("out/failed.csv", "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["order_id", "shipper", "memo"])
    writer.writeheader()
    writer.writerow({"order_id": "HB-3003", "shipper": "바다수산", "memo": "수취거부, 재연락 요망"})
```

쉼표가 든 메모는 알아서 따옴표로 감싸 줍니다. 엑셀 사용자에게 줄 파일이라면 `encoding="utf-8-sig"` 로 써야 엑셀에서 한글이 깨지지 않습니다.

### JSON 과 JSON Lines

JSON 은 API 응답과 설정 파일, 배송 앱 로그의 형식입니다. `json` 모듈은 JSON 텍스트와 Python 값을 서로 바꿉니다.

| JSON | Python |
|---|---|
| `{"a": 1}` 객체 | `dict` |
| `[1, 2]` 배열 | `list` |
| `"문자열"` | `str` |
| `123`, `1.5` | `int`, `float` |
| `true` / `false` | `True` / `False` |
| `null` | `None` |

```python
import json

event = json.loads('{"order_id": "HB-3017", "proof": {"signed_by": "경비실", "photo": true}}')
event["proof"]["signed_by"]                                   # '경비실'
json.dumps(event, ensure_ascii=False, indent=2)               # dict → 보기 좋은 JSON 텍스트
```

`json.dumps` 는 기본적으로 한글을 `대성` 처럼 바꿔 씁니다. 틀린 것은 아니지만 사람이 읽을 수 없으므로 `ensure_ascii=False` 를 붙입니다. 파일에서 바로 읽고 쓰려면 `json.load(f)` / `json.dump(obj, f)` 를 씁니다(s 가 없는 쪽이 파일용).

배송 앱 로그처럼 **한 줄에 JSON 객체 하나**씩 적는 형식이 JSON Lines(`.jsonl`) 입니다. 파일 전체를 `json.loads` 하면 안 되고, 한 줄씩 `json.loads` 합니다. 그리고 로그 파일에는 쓰다 만 줄, 빈 줄, 필드가 빠진 줄이 섞여 있습니다.

```python
with open("data/events.jsonl", encoding="utf-8") as f:
    for no, line in enumerate(f, start=1):
        if not line.strip():
            continue
        event = json.loads(line)      # ← 깨진 줄에서 JSONDecodeError
```

이 마지막 줄을 어떻게 방어하는지가 다음 개념입니다.

▶ 오른쪽 IDE의 `examples/02_csv_json.py` 를 실행해 보세요. 1번 구역에서 `split` 은 10칸, csv 모듈은 9칸으로 나누는 것을, 3번 구역에서 같은 회사가 이름 표기 때문에 여러 줄로 쪼개진 집계를, 6번 구역에서 5번째 줄이 깨진 이벤트 파일을 확인하세요. 파일 형식을 더 깊게 보려면 [파일과 직렬화](/courses/python/05-robust-code/03-files-serialization) 를 참고하세요.

## 핵심 개념 3: 예외 — 오류를 다루는 정식 통로

Python 은 실행 중 문제가 생기면 **예외(exception)** 를 일으킵니다. 아무도 잡지 않으면 프로그램이 멈추고 트레이스백(traceback)을 출력합니다. 현장에서 자주 보는 예외는 정해져 있습니다.

| 예외 | 언제 | 예 |
|---|---|---|
| `ValueError` | 타입은 맞는데 값이 이상하다 | `int("확인중")`, `date(2026, 13, 14)` |
| `KeyError` | dict 에 그 키가 없다 | `row["order_id"]` (BOM 때문에!) |
| `TypeError` | 타입이 맞지 않는다 | `"100" + 20` |
| `AttributeError` | 그 값에 그런 속성·메서드가 없다 | `None.strip()` (칸이 모자란 CSV 행) |
| `FileNotFoundError` | 파일이 없다 | `open("없는파일.csv")` |
| `UnicodeDecodeError` | 인코딩이 맞지 않는다 | CP949 파일을 UTF-8 로 |
| `json.JSONDecodeError` | JSON 문법이 깨졌다 | 쓰다 만 로그 줄 (`ValueError` 의 한 종류) |

### try / except / else / finally

```python
try:
    amount = parse_amount(text)        # 실패할 수 있는 일
except ValueError as e:                # 이 종류의 예외만 잡는다. e 에 예외 객체가 담긴다
    rejects.append({"raw": text, "error": str(e)})
else:
    total += amount                    # 예외가 없었을 때만
finally:
    processed += 1                     # 성공하든 실패하든 항상
```

`try` 블록에는 **실패할 수 있는 최소한의 코드만** 넣습니다. 열 줄을 통째로 감싸면 어느 줄에서 난 예외인지 구분할 수 없고, 예상하지 못한 버그까지 함께 삼킵니다.

### 우리가 직접 예외를 일으키기: raise

규칙을 어긴 입력을 만나면 우리가 직접 예외를 일으킵니다. 메시지는 **나중에 이 메시지만 보고도 무엇이 잘못됐는지 알 수 있게** 씁니다.

```python
def parse_amount(text: str) -> int:
    cleaned = text.replace(",", "").replace("원", "").strip()
    if not cleaned:
        raise ValueError("금액이 비어 있음")
    return int(cleaned)
```

여러 단계를 거치는 코드라면 아래쪽에서 난 예외에 맥락(몇 번째 줄, 어떤 주문)을 덧붙여 다시 던질 수 있습니다. `raise 새예외 from 원래예외` 는 원래 원인을 함께 보존합니다.

```python
except ValueError as e:
    raise ValueError(f"{line_no}번째 줄 {order_id}: {e}") from e
```

> [!CAUTION]
> **`except: pass` 와 `except Exception: pass` 는 쓰지 마세요.** 프로그램은 멈추지 않지만, 무엇이 왜 빠졌는지에 대한 정보가 영원히 사라집니다. 정산 금액이 맞지 않는데 로그에는 아무것도 없는 상황이 이렇게 만들어집니다. 잡은 예외는 반드시 **기록하거나, 따로 모으거나, 맥락을 붙여 다시 던지거나** 셋 중 하나를 합니다. 그리고 잡을 예외의 종류를 좁힙니다. `except ValueError` 는 데이터 문제만 잡고, 오타로 생긴 `NameError` 같은 버그는 그대로 드러나게 둡니다.

## 핵심 개념 4: 지저분한 입력 방어 — 줄 단위 격리

나쁜 줄을 만났을 때의 선택지는 세 가지입니다.

```mermaid
flowchart LR
    R["CSV 한 행"] --> P{"정리·검증<br/>clean_row"}
    P -->|성공| D{"이미 본<br/>order_id?"}
    D -->|아니오| C[("정상 목록<br/>clean_orders.json")]
    D -->|예| Q[("격리 목록<br/>rejects.csv<br/>줄 번호 + 이유")]
    P -->|ValueError| Q
    Q --> H["사람이 확인 →<br/>화주에게 재요청"]
```

| 방식 | 결과 | 언제 |
|---|---|---|
| 방어 없음 | 첫 나쁜 줄에서 전체 중단 | 한 줄이라도 틀리면 안 되는 경우(정산 확정) — 단, 메시지는 명확하게 |
| 조용히 건너뛰기 | 결과는 나오지만 누락을 아무도 모름 | **쓰지 않는다** |
| **줄 단위 격리** | 정상 줄은 처리, 나쁜 줄은 이유와 함께 따로 | 대부분의 현장 데이터 수집 |

격리(quarantine) 방식의 핵심은 **나쁜 줄이 사라지지 않는다**는 것입니다. 줄 번호, 원래 값, 실패 이유를 함께 남기면 운영팀이 "14번째 줄 HB-3012: 금액이 '확인중'"을 보고 화주에게 바로 다시 물어볼 수 있습니다.

```python
clean, rejects, seen = [], [], set()
with open(path, encoding="utf-8-sig", newline="") as f:
    for line_no, row in enumerate(csv.DictReader(f), start=2):   # 헤더가 1번째 줄
        try:
            order = clean_row(row)
        except ValueError as e:
            rejects.append({"line": line_no, "order_id": row.get("order_id"), "error": str(e)})
            continue
        ...
```

`clean_row` 하나에 "이 행이 올바른가"의 규칙을 모읍니다. 날짜 정규화, 화주 이름 정규화, 금액 변환, 상태값 검사, 필수 칸 검사. 각 규칙은 실패하면 `ValueError` 를 일으키도록 통일해 두면, 바깥 루프는 `except ValueError` 하나로 모든 데이터 문제를 격리할 수 있습니다.

몇 가지 정규화 기법을 정리합니다.

- **날짜**: 구분자(`/`, `.`)를 `-` 로 바꾼 뒤 `date.fromisoformat()` 으로 읽습니다. 이 함수는 13월이나 2월 30일 같은 달력에 없는 날짜에 `ValueError` 를 내므로, 형식 검사와 값 검사를 한 번에 해 줍니다. Python 3.11 부터는 `20260413` 같은 붙여 쓴 형식도 읽습니다. 다시 문자열로 만들 때는 `.isoformat()` 입니다. 시각과 시간대까지 다루는 `datetime` 은 이후 강의에서 다시 만납니다.
- **이름**: `(주)`, `주식회사`, 공백을 지워 같은 회사를 하나로 모읍니다. 다만 이것은 규칙 기반의 시작일 뿐이고, 표기가 크게 다른 경우(약칭, 오타)는 화주 마스터 표와 대조해야 합니다. 이 주제는 [엔티티 해석과 온톨로지](/courses/fde/06-data-pipelines-ontology/04-entity-resolution-ontology) 에서 깊게 다룹니다.
- **상태값**: `strip().upper()` 로 맞춘 뒤 **허용 목록(set)** 에 있는지 검사합니다. 목록에 없는 값을 그냥 통과시키면 `DELIVERD` 같은 오타가 새 상태로 집계됩니다.
- **필수 칸**: 칸이 모자란 행은 값이 `None` 이므로 `.strip()` 을 부르기 **전에** 검사합니다. 그렇지 않으면 `AttributeError` 가 나서 `except ValueError` 를 빠져나가 프로그램이 멈춥니다.

▶ 오른쪽 IDE의 `examples/03_exceptions.py` 를 실행해 보세요. A·B·C 세 방식이 같은 데이터에서 각각 어떤 결과를 내는지 비교하고, D 구역에서 현장에서 자주 보는 예외 여섯 가지의 실제 메시지를 눈에 익혀 두세요. 예외 계층과 `ExceptionGroup` 같은 심화 주제는 [예외와 컨텍스트 매니저](/courses/python/05-robust-code/01-exceptions-context) 에서 다룹니다.

## 실무에서는

**원본은 절대 고치지 않습니다.** 고객이 보낸 파일은 읽기만 하고, 정리한 결과는 다른 폴더(`out/`, `clean/`)에 씁니다. 정리 규칙이 틀렸다는 것을 나중에 알았을 때 원본이 있어야 다시 돌릴 수 있습니다.

**격리 비율을 지켜봅니다.** 평소 1~2% 이던 격리 비율이 어느 날 40% 가 되었다면, 데이터가 나빠진 것이 아니라 **형식이 바뀐 것**입니다(화주가 엑셀 양식을 바꿨거나 열 순서가 바뀜). 이럴 때는 계속 처리하지 말고 멈추고 알리는 것이 맞습니다. 격리 건수에 상한을 두고, 넘으면 예외를 일으키도록 만드는 것이 흔한 방법입니다.

**격리 목록은 사람이 읽을 수 있게 남깁니다.** `rejects.csv` 를 운영팀이 엑셀로 열어 볼 수 있게 줄 번호·주문 ID·이유를 남기면, 데이터 품질 문제가 엔지니어의 일이 아니라 운영팀이 스스로 처리하는 일이 됩니다. FDE 가 떠난 뒤에도 돌아가는 시스템은 이렇게 만들어집니다.

**처음 받은 파일은 먼저 프로파일링합니다.** 정리 코드를 쓰기 전에 열별로 어떤 값들이 있는지(`Counter(row["status"] for row in rows)`), 빈 값이 몇 개인지, 칸 수가 다른 줄이 있는지를 먼저 봅니다. 예상하지 못한 값의 목록이 곧 고객에게 물어볼 질문 목록입니다. 대용량 프로파일링은 [지저분한 데이터 다루기](/courses/fde/04-data-sql/06-messy-data) 에서 pandas·DuckDB 로 다룹니다.

**고객 데이터 파일을 아무 데나 두지 않습니다.** 실습용으로 받은 주문 파일에도 수취인 이름과 주소가 들어 있습니다. 개인 노트북의 다운로드 폴더, 공개 Git 리포, AI 도구 대화창에 그대로 올리지 않습니다. 테스트에는 이번 강의처럼 가짜 데이터를 만들어 씁니다.

## 실습 과제

`exercise.py` 에서 화주 주문 CSV 정리기를 완성합니다.

1. `parse_date` — 네 가지 날짜 형식을 `YYYY-MM-DD` 로, 잘못된 날짜는 `ValueError`
2. `normalize_shipper` — `(주)`, `주식회사`, 공백 제거
3. `parse_amount` — 쉼표·'원' 제거, 숫자가 아니면 `ValueError`
4. `clean_row` — 한 행을 정리하고 검증 (필수 칸 `None` 검사를 먼저!)
5. `load_orders` — `utf-8-sig` 로 읽고, 나쁜 행과 중복 행을 줄 번호·이유와 함께 격리
6. `write_outputs` — `clean_orders.json`(한글 그대로, 들여쓰기 2)과 `rejects.csv` 쓰기

완성하면 `정상 16건, 격리 5건` 과 격리된 줄 목록이 출력됩니다. 자가 채점은 BOM 이 붙은 다른 파일, 헤더만 있는 파일로도 검사합니다.

## 정리

- 경로는 `Path` 와 `/` 로 조합하고, `mkdir(parents=True, exist_ok=True)`, `glob`, `read_text`/`write_text` 로 다룹니다. 파일은 `with open(...)` 으로 열고, `encoding=` 은 항상 명시합니다.
- 엑셀에서 온 CSV 는 `utf-8-sig`(BOM), 레거시 시스템은 `cp949` 를 의심합니다.
- CSV 는 `csv.DictReader`/`DictWriter`(`newline=""`)로, JSON 은 `json.loads`/`dumps(ensure_ascii=False)` 로, JSON Lines 는 한 줄씩 읽습니다.
- `try` 에는 실패할 수 있는 최소한의 코드만 넣고, `except` 는 구체적인 예외만 잡습니다. `except: pass` 는 쓰지 않습니다.
- 규칙 위반은 `raise ValueError("읽을 수 있는 이유")` 로 알리고, 바깥에서 줄 번호와 함께 격리합니다.
- 원본은 고치지 않고, 격리 목록은 사람이 읽을 수 있게 남기며, 격리 비율이 튀면 멈추고 알립니다.

## 다음 강의 예고

지금까지 주문 한 건은 `{"order_id": ..., "amount": ...}` dict 였습니다. 편하지만 `order["ammount"]` 같은 오타를 실행해 보기 전까지 아무도 잡아 주지 않고, "이 dict 에 어떤 키가 있어야 하는지"는 코드 어디에도 적혀 있지 않습니다. 다음 강의 [클래스·dataclass·타입 힌트](/courses/fde/03-python-fast-track/04-classes-types) 에서는 주문과 배송을 클래스로 모델링하고, 타입 힌트로 의도를 드러내고, pydantic 으로 외부 입력 검증을 자동화하는 법을 배웁니다.
