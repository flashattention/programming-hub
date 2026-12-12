---
title: "파일과 직렬화: 경로·인코딩·원자적 쓰기"
summary: "`pathlib`로 경로를 안전하게 다루고, 텍스트·바이너리 파일의 인코딩과 개행, JSON·CSV·TOML·pickle의 선택 기준, 임시 파일과 `os.replace`를 이용한 원자적 쓰기, 대용량 파일 스트리밍을 배웁니다. 실제 데이터 교환에서 자주 깨지는 지점을 점검합니다."
duration: 55
level: 중급
tags: [python, pathlib, file-io, json, csv, toml, pickle, encoding, atomic-write]
requiresKey: false
objectives:
  - pathlib로 경로를 조합·탐색하고 파일 존재·확장자를 안전하게 다룰 수 있다
  - 텍스트와 바이너리 모드, 인코딩·개행 차이를 설명하고 지정할 수 있다
  - JSON·CSV·TOML·pickle을 용도에 맞게 선택할 수 있다
  - 임시 파일과 os.replace로 원자적 쓰기를 구현할 수 있다
  - 대용량 파일을 스트리밍으로 읽고 메모리 사용을 제한할 수 있다
---

## 왜 필요한가요?

파일 처리는 사소해 보이지만 운영 사고가 잦은 영역입니다. 경로를 문자열로 이어 붙이다 구분자를 빠뜨리고, 인코딩을 지정하지 않아 Windows에서 깨지고, JSON을 쓰는 도중 프로세스가 죽어 파일이 반쯤 남습니다. CSV를 `split(",")`으로 파싱하면 따옴표 안의 쉼표에서 무너집니다.

이 강의는 **경로·인코딩·형식·쓰기 방식**을 각각 분리해 다룹니다. `pathlib`로 경로를 객체로 다루고, 텍스트와 바이너리를 구분하며, JSON·CSV·TOML의 용도를 알고, 원자적 쓰기로 반쯤 쓰인 파일을 막는 법을 익힙니다.

## 핵심 개념 1: pathlib

`pathlib.Path`는 경로를 객체로 다룹니다.

```python
from pathlib import Path

base = Path("data")
path = base / "orders" / "2026-12.json"   # 구분자 자동 처리
print(path.name)        # 2026-12.json
print(path.stem)        # 2026-12
print(path.suffix)      # .json
print(path.parent)      # data/orders

path.parent.mkdir(parents=True, exist_ok=True)
path.write_text('{"ok": true}', encoding="utf-8")
print(path.exists(), path.is_file(), path.stat().st_size)
```

- `/` 연산자로 경로를 조합합니다. 문자열 연결보다 플랫폼 독립적입니다.
- `mkdir(parents=True, exist_ok=True)`로 상위 디렉터리까지 만들고 중복 오류를 피합니다.
- `read_text`·`write_text`·`read_bytes`·`write_bytes`는 짧은 파일에 편리합니다.
- `glob("*.json")`·`rglob("*.csv")`로 탐색합니다.
- `resolve()`는 절대 경로로 정규화합니다. 심볼릭 링크를 따라갑니다.
- `relative_to`·`with_suffix`·`with_name`으로 경로를 변형합니다.

### 경로 안전성

```python
def safe_join(base: Path, user_path: str) -> Path:
    target = (base / user_path).resolve()
    if base.resolve() not in target.parents and target != base.resolve():
        raise ValueError("base 밖의 경로는 허용되지 않습니다")
    return target
```

사용자 입력으로 경로를 만들 때 `..`를 이용한 디렉터리 탈출(path traversal)을 막아야 합니다. `resolve()` 후 기준 디렉터리 안인지 확인합니다.

> [!WARNING]
> 문자열 `path.startswith(base)` 검사는 `base_evil/` 같은 접두어 공격에 취약합니다. `Path`로 정규화한 뒤 부모 관계를 비교합니다.

## 핵심 개념 2: 텍스트와 바이너리, 인코딩

파일은 텍스트 모드(`"r"`, `"w"`)와 바이너리 모드(`"rb"`, `"wb"`)로 엽니다.

```python
with open("notes.txt", "w", encoding="utf-8", newline="\n") as f:
    f.write("첫 줄\n둘째 줄\n")

with open("logo.png", "rb") as f:
    header = f.read(8)
```

- 텍스트 모드는 바이트를 문자열로 디코딩합니다. `encoding`을 **항상 명시**합니다. 생략하면 플랫폼 기본값(Windows cp949 등)에 의존합니다.
- `newline="\n"`은 플랫폼별 개행 변환을 막습니다. CSV·로그에서 중요합니다.
- 바이너리 모드는 디코딩하지 않습니다. 이미지·압축·암호화 데이터에 씁니다.
- `errors="replace"`·`"ignore"`는 데이터를 조용히 손상시킬 수 있습니다. 기본 `strict`를 유지하고, 필요하면 명시적으로 처리합니다.

### 인코딩 사고 예방

- UTF-8을 기본으로 쓰고, 외부 시스템이 다른 인코딩을 요구하면 경계에서 변환합니다.
- BOM이 있는 파일은 `encoding="utf-8-sig"`로 읽습니다.
- 읽은 텍스트의 첫 문자가 `\ufeff`면 BOM이 남은 것입니다.
- 인코딩을 모르면 `charset-normalizer` 같은 도구로 추정하되, 추정은 검증이 아님을 기억합니다.

## 핵심 개념 3: JSON

```python
import json

data = {"id": "HB-1", "amount": 1000, "tags": ["급행"]}
text = json.dumps(data, ensure_ascii=False, indent=2)
loaded = json.loads(text)
print(loaded["tags"])
```

- `ensure_ascii=False`로 한글을 그대로 저장합니다. 기본값은 `\uXXXX` 이스케이프입니다.
- `indent`는 사람이 읽기 좋게, `separators=(",", ":")`는 작게 만듭니다.
- `json.dump`·`json.load`는 파일 객체와 함께 씁니다.
- JSON은 `null`·숫자·문자열·배열·객체만 표현합니다. 날짜·튜플·집합은 직접 변환해야 합니다.
- 큰 정수·부동소수점 정밀도, `NaN`/`Infinity` 허용 여부를 확인합니다.
- 신뢰할 수 없는 JSON을 `eval`로 파싱하지 않습니다.

```python
from datetime import date

def default(obj):
    if isinstance(obj, date):
        return obj.isoformat()
    raise TypeError(f"직렬화할 수 없음: {type(obj).__name__}")

print(json.dumps({"date": date(2026, 12, 13)}, default=default))
```

## 핵심 개념 4: CSV

CSV는 쉼표·따옴표·개행이 얽혀 직접 파싱하면 깨집니다. `csv` 모듈을 씁니다.

```python
import csv

rows = [{"id": "HB-1", "amount": "1000"}, {"id": "HB-2", "amount": "2500"}]
with open("orders.csv", "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["id", "amount"])
    writer.writeheader()
    writer.writerows(rows)

with open("orders.csv", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        print(row["id"], int(row["amount"]))
```

- `newline=""`는 `csv` 모듈이 개행을 직접 처리하게 합니다.
- `DictReader`·`DictWriter`는 헤더 기반 접근을 제공합니다.
- CSV는 모든 값이 문자열입니다. 숫자·날짜 변환을 직접 합니다.
- 구분자·인용 규칙이 다르면 `delimiter`·`quotechar`를 지정합니다.
- 엑셀 호환을 위해 `utf-8-sig`를 쓰기도 합니다.

> [!TIP]
> CSV는 스키마가 없고 타입도 없습니다. 복잡한 중첩 구조·타입 보존이 필요하면 JSON·Parquet을 검토합니다.

## 핵심 개념 5: TOML과 pickle

### TOML

설정 파일에 적합합니다. 읽기는 표준 라이브러리 `tomllib`(3.11+)을 씁니다.

```python
import tomllib

with open("pyproject.toml", "rb") as f:
    config = tomllib.load(f)
print(config["project"]["name"])
```

- `tomllib`은 읽기 전용입니다. 쓰기는 `tomli-w` 같은 라이브러리가 필요합니다.
- 바이너리 모드로 열어야 합니다.
- 주석·중첩 테이블·배열을 지원해 사람이 읽기 좋습니다.

### pickle

파이썬 객체를 그대로 직렬화합니다.

```python
import pickle

blob = pickle.dumps({"id": "HB-1"})
print(pickle.loads(blob))
```

- 편리하지만 **신뢰할 수 없는 데이터에는 절대 쓰지 않습니다.** 역직렬화가 임의 코드를 실행할 수 있습니다.
- 파이썬 버전·클래스 정의에 의존해 장기 보관에 부적합합니다.
- 같은 프로세스·같은 버전의 임시 캐시 정도로 제한합니다.
- 외부 교환에는 JSON·Parquet·Protocol Buffers를 씁니다.

## 핵심 개념 6: 원자적 쓰기

파일을 직접 덮어쓰다 중간에 죽으면 반쯤 쓰인 파일이 남습니다. 임시 파일에 쓰고 `os.replace`로 교체합니다.

```python
import os
import tempfile
from pathlib import Path

def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-", text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)   # 같은 파일시스템 내 원자적 교체
    except BaseException:
        os.unlink(tmp)
        raise
```

- 임시 파일은 대상과 **같은 디렉터리(파일시스템)** 에 만들어야 `os.replace`가 원자적입니다.
- `fsync`는 디스크 반영을 보장합니다. 성능 비용이 있으므로 중요한 파일에만 씁니다.
- 예외 시 임시 파일을 삭제합니다.
- 권한·소유자는 `os.chmod`·`shutil.copystat`로 맞춥니다.
- 여러 파일을 함께 갱신해야 하면 디렉터리 교체·저널·DB를 검토합니다.

```mermaid
flowchart LR
    A["대상 파일"] --> B["임시 파일 생성"]
    B --> C["데이터 쓰기 + flush/fsync"]
    C --> D{"성공?"}
    D -->|"예"| E["os.replace로 교체"]
    D -->|"아니오"| F["임시 파일 삭제"]
    E --> G["완전한 새 파일"]
```

## 핵심 개념 7: 스트리밍과 메모리

큰 파일을 `read()`로 통째로 올리면 메모리가 터집니다. 줄·청크 단위로 처리합니다.

```python
def process_large(path: Path) -> int:
    count = 0
    with path.open("r", encoding="utf-8") as f:
        for line in f:          # 한 줄씩
            if line.strip():
                count += 1
    return count
```

- 텍스트 파일은 줄 단위 순회가 메모리를 일정하게 유지합니다.
- 바이너리는 `read(chunk_size)`로 나눠 읽습니다.
- JSON Lines(NDJSON)는 한 줄에 한 객체를 담아 스트리밍에 적합합니다.
- CSV는 `csv.reader`가 파일 객체를 순회합니다.
- 쓰기도 누적 리스트를 한 번에 `writelines`하기보다 청크로 flush합니다.

### JSON Lines와 스트리밍

JSON Lines(NDJSON)는 한 줄에 하나의 JSON 객체를 담습니다. 전체 배열을 메모리에 올리지 않고 순차 처리할 수 있습니다.

```python
def iter_jsonl(path: Path):
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)

def write_jsonl(path: Path, records: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
```

- 로그·이벤트 스트림·대량 내보내기에 적합합니다.
- 한 줄이 깨지면 해당 줄만 실패하고 나머지를 계속 처리할 수 있습니다.
- 파일 전체가 유효한 JSON 배열이어야 하는 API에는 맞지 않습니다.

### 임시 디렉터리와 정리

```python
from tempfile import TemporaryDirectory

with TemporaryDirectory() as tmp:
    work = Path(tmp) / "work"
    work.mkdir()
    ...
# 블록을 벗어나면 디렉터리 전체가 삭제된다
```

- 테스트·배치 중간 산출물은 임시 디렉터리에 둡니다.
- 예외가 나도 정리됩니다.
- 운영에서 오래 보관할 파일은 임시 디렉터리에 두지 않습니다.
- `NamedTemporaryFile`은 Windows에서 닫기 전 재접근이 제한될 수 있어 `mkstemp` 패턴이 이식성이 좋습니다.

### 동시성과 파일 잠금

여러 프로세스가 같은 파일을 갱신하면 마지막 쓰기가 이깁니다.

- 원자적 쓰기는 "반쯤 쓰인 파일"을 막지만, "동시 갱신 손실"은 막지 못합니다.
- 단일 파일 상태는 DB·SQLite·Redis 같은 저장소로 옮깁니다.
- 꼭 파일을 써야 하면 `fcntl.flock`(유닉스)·`msvcrt.locking`(윈도우)로 잠급니다.
- 잠금은 짧게 유지하고, 잠금 순서를 정해 교착을 피합니다.
- 읽기-수정-쓰기 전체를 잠금 안에서 수행합니다.

### 대용량 CSV 집계

```python
import csv
from collections import Counter

def count_by_status(path: Path) -> Counter:
    counts: Counter = Counter()
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            counts[row["status"]] += 1
    return counts
```

- 한 번에 한 행만 메모리에 둡니다.
- 집계 결과만 유지하므로 파일 크기와 무관하게 메모리가 일정합니다.
- 정렬·조인처럼 전체가 필요한 작업은 외부 정렬·DB·DuckDB·Polars를 검토합니다.

### 파일 권한과 보안

- 비밀 키·토큰 파일은 `0o600`처럼 소유자만 읽게 만듭니다.
- 로그에 파일 내용 전체를 남기지 않습니다.
- 사용자가 올린 파일은 확장자·MIME·크기·내용을 검증하고, 실행 권한을 주지 않습니다.
- 압축 해제 시 경로 탈출(zip slip)을 검사합니다.
- 임시 파일 이름에 민감 정보를 넣지 않습니다.

## 실무에서는

**경로는 Path로.** 문자열 연결·`os.path.join`보다 `pathlib`이 읽기 쉽고 플랫폼 독립적입니다.

**인코딩을 명시합니다.** `encoding="utf-8"`을 습관화합니다. 외부 시스템 경계에서만 다른 인코딩을 변환합니다.

**형식은 용도로 고릅니다.** 설정은 TOML, 교환은 JSON, 표는 CSV/Parquet, 임시 캐시는 pickle(신뢰된 내부만).

**쓰기는 원자적으로.** 설정·상태 파일은 임시 파일 + `os.replace`로 갱신합니다. 반쯤 쓰인 파일은 재시작을 깨뜨립니다.

**대용량은 스트리밍.** 전체 읽기 대신 줄·청크 단위로 처리하고, 메모리 사용을 측정합니다.

**흔한 실수**를 정리합니다.

- 인코딩을 생략해 플랫폼 기본값에 의존합니다.
- CSV를 `split(",")`으로 파싱합니다.
- `newline=""` 없이 CSV를 써 개행이 중복됩니다.
- 신뢰할 수 없는 pickle을 로드합니다.
- 대상과 다른 파일시스템에 임시 파일을 만들어 `os.replace`가 실패합니다.
- 큰 파일을 통째로 읽습니다.
- 경로 탈출 검사를 문자열 접두어로 합니다.

## 정리

- `pathlib`로 경로를 조합·탐색하고, 사용자 입력은 정규화 후 기준 디렉터리 안인지 확인합니다.
- 텍스트 모드에서는 인코딩과 개행을 명시하고, 바이너리는 디코딩하지 않습니다.
- JSON은 교환, CSV는 표, TOML은 설정, pickle은 신뢰된 내부 캐시에 제한합니다.
- 원자적 쓰기는 같은 파일시스템의 임시 파일 + `os.replace`로 구현합니다.
- 큰 파일은 줄·청크 단위로 스트리밍해 메모리를 제한합니다.

## 다음 강의 예고

다음 강의 [pytest 테스트](/courses/python/05-robust-code/04-testing-pytest)에서는 fixture·parametrize·monkeypatch·mock으로 테스트를 설계하고, 커버리지와 테스트 피라미드를 다룹니다.

## 더 읽을거리

- [Python — pathlib](https://docs.python.org/3/library/pathlib.html)
- [Python — json](https://docs.python.org/3/library/json.html)
- [Python — csv](https://docs.python.org/3/library/csv.html)
- [Python — tomllib](https://docs.python.org/3/library/tomllib.html)
- [Python — pickle 보안 경고](https://docs.python.org/3/library/pickle.html#warning)
