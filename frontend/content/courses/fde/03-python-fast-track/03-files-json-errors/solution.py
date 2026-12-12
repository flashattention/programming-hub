"""정답: 화주 주문 CSV 정리기 — 지저분한 입력을 방어하며 읽고, 정리본과 격리 목록 쓰기

data/orders_raw.csv 는 여러 화주의 주문을 엑셀에서 모은 파일입니다. 날짜 형식이 섞여 있고,
화주 이름 표기가 흔들리고, 금액에 쉼표와 '원' 이 붙어 있고, 중복 행과 깨진 행이 있습니다.
나쁜 행 하나 때문에 전체가 멈추면 안 되고, 나쁜 행이 조용히 사라져도 안 됩니다.

TODO 1  parse_date(text) -> str
        "2026-04-13", "2026/04/13", "2026.04.13", "20260413" 을 모두 "2026-04-13" 으로.
        앞뒤 공백은 무시. 비어 있으면 ValueError("날짜가 비어 있음"),
        달력에 없는 날짜(13월 등)나 읽을 수 없는 형식도 ValueError.
        (힌트: '/' 와 '.' 을 '-' 로 바꾼 뒤 date.fromisoformat(...) 은 잘못된 날짜에 ValueError 를 냅니다.
         date.fromisoformat 은 "20260413" 형식도 읽습니다. 결과는 .isoformat() 으로 문자열로)

TODO 2  normalize_shipper(name) -> str
        "(주)대성상사", "대성 상사", "주식회사 바다수산", "  한결가구 " → "대성상사", "대성상사", "바다수산", "한결가구"
        규칙: "(주)" 와 "주식회사" 를 지우고, 모든 공백을 지운다.

TODO 3  parse_amount(text) -> int
        "290,000", "90000원", " 45000 " → 정수. 비었거나 숫자가 아니면 ValueError.

TODO 4  clean_row(row) -> dict
        csv.DictReader 가 준 한 행(dict)을 정리한 dict 로 바꿉니다. 결과 키:
          order_id, order_date, shipper, region, qty(int), amount(int), status
        - status 는 앞뒤 공백을 없애고 대문자로. VALID_STATUS 에 없으면 ValueError
        - 칸이 모자란 행은 DictReader 가 값 자리에 None 을 넣습니다. 필수 칸
          (order_id, order_date, shipper, region, qty, amount, status) 중 None 이 있으면
          ValueError("칸 수가 모자람") 을 일으키세요. (None.strip() 은 AttributeError 이니 먼저 검사!)

TODO 5  load_orders(path) -> tuple[list[dict], list[dict]]
        path 의 CSV 를 encoding="utf-8-sig", newline="" 로 열어 csv.DictReader 로 읽습니다.
        (utf-8-sig 는 엑셀이 붙이는 BOM 이 있어도 없어도 잘 읽습니다)
        - 각 행을 clean_row 로 정리. ValueError 가 나면 그 행만 rejects 에 넣고 계속 진행
        - 이미 나온 order_id 가 또 나오면 rejects 에 넣습니다 (error 는 "중복")
        - rejects 의 원소: {"line": 파일의 줄 번호(헤더가 1, 첫 데이터 행이 2), "order_id": 원본 값, "error": 메시지}
        - 반환: (정리된 행 list, rejects list)

TODO 6  write_outputs(clean, rejects, out_dir) -> None
        out_dir 폴더를 만들고(이미 있어도 오류 없이, 중간 폴더까지)
        - out_dir/clean_orders.json : clean 을 JSON 으로. 한글이 \\uXXXX 로 깨지지 않게, 들여쓰기 2
        - out_dir/rejects.csv       : 헤더 line,order_id,error 와 rejects 의 각 행
"""
import csv
import json
from datetime import date
from pathlib import Path

VALID_STATUS = {"RECEIVED", "PICKED", "SHIPPED", "OUT_FOR_DELIVERY", "DELIVERED", "FAILED", "RETURNED"}
REQUIRED = ["order_id", "order_date", "shipper", "region", "qty", "amount", "status"]


def parse_date(text: str) -> str:
    cleaned = text.strip().replace("/", "-").replace(".", "-")
    if not cleaned:
        raise ValueError("날짜가 비어 있음")
    return date.fromisoformat(cleaned).isoformat()


def normalize_shipper(name: str) -> str:
    return name.replace("(주)", "").replace("주식회사", "").replace(" ", "")


def parse_amount(text: str) -> int:
    cleaned = text.replace(",", "").replace("원", "").strip()
    if not cleaned:
        raise ValueError("금액이 비어 있음")
    return int(cleaned)


def clean_row(row: dict) -> dict:
    if any(row.get(key) is None for key in REQUIRED):
        raise ValueError("칸 수가 모자람")
    status = row["status"].strip().upper()
    if status not in VALID_STATUS:
        raise ValueError(f"알 수 없는 상태: {row['status']!r}")
    return {
        "order_id": row["order_id"].strip(),
        "order_date": parse_date(row["order_date"]),
        "shipper": normalize_shipper(row["shipper"]),
        "region": row["region"].strip(),
        "qty": int(row["qty"]),
        "amount": parse_amount(row["amount"]),
        "status": status,
    }


def load_orders(path: Path) -> tuple[list[dict], list[dict]]:
    clean: list[dict] = []
    rejects: list[dict] = []
    seen: set[str] = set()
    with open(path, encoding="utf-8-sig", newline="") as f:
        for line_no, row in enumerate(csv.DictReader(f), start=2):
            try:
                order = clean_row(row)
            except ValueError as e:
                rejects.append({"line": line_no, "order_id": row.get("order_id"), "error": str(e)})
                continue
            if order["order_id"] in seen:
                rejects.append({"line": line_no, "order_id": row.get("order_id"), "error": "중복"})
                continue
            seen.add(order["order_id"])
            clean.append(order)
    return clean, rejects


def write_outputs(clean: list[dict], rejects: list[dict], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "clean_orders.json").write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(out_dir / "rejects.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["line", "order_id", "error"])
        writer.writeheader()
        writer.writerows(rejects)


if __name__ == "__main__":
    clean, rejects = load_orders(Path("data/orders_raw.csv"))
    write_outputs(clean, rejects, Path("out"))
    print(f"정상 {len(clean)}건, 격리 {len(rejects)}건")
    for r in rejects:
        print(f"  {r['line']:>3}번째 줄 {r['order_id']}: {r['error']}")

# ---- 자가 채점 (고치지 마세요)
import shutil  # noqa: E402

assert parse_date("2026-04-13") == "2026-04-13", "TODO 1: 이미 올바른 형식은 그대로 돌려주세요"
for raw in ["2026/04/13", "2026.04.13", "20260413", " 2026-04-13 "]:
    assert parse_date(raw) == "2026-04-13", f"TODO 1: {raw!r} → '2026-04-13' 이어야 합니다 (지금 {parse_date(raw)!r})"
for bad in ["", "   ", "2026-13-14", "2026-02-30", "어제"]:
    try:
        parse_date(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f"TODO 1: {bad!r} 는 ValueError 를 일으켜야 합니다")

for raw, want in [("(주)대성상사", "대성상사"), ("대성 상사", "대성상사"), ("주식회사 바다수산", "바다수산"),
                  ("  한결가구 ", "한결가구"), ("오름전자(주)", "오름전자"), ("대성상사", "대성상사")]:
    assert normalize_shipper(raw) == want, f"TODO 2: {raw!r} → {want!r} 이어야 합니다 (지금 {normalize_shipper(raw)!r})"

for raw, want in [("290,000", 290000), ("90000원", 90000), (" 45000 ", 45000), ("1,250,000원", 1250000)]:
    assert parse_amount(raw) == want, f"TODO 3: {raw!r} → {want} 이어야 합니다"
for bad in ["", "확인중", "  "]:
    try:
        parse_amount(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f"TODO 3: {bad!r} 는 ValueError 를 일으켜야 합니다")

good = {"order_id": "HB-3005", "order_date": "2026/04/13", "shipper": "대성 상사", "region": "서울", "item": "테이프",
        "qty": "10", "amount": "9,000", "status": " delivered ", "memo": ""}
assert clean_row(good) == {"order_id": "HB-3005", "order_date": "2026-04-13", "shipper": "대성상사", "region": "서울",
                           "qty": 10, "amount": 9000, "status": "DELIVERED"}, f"TODO 4: 정리 결과가 다릅니다 — 지금 {clean_row(good)}"
for broken, why in [({**good, "status": "LOST"}, "VALID_STATUS 에 없는 상태"),
                    ({**good, "status": None, "memo": None}, "칸이 모자란 행(None)"),
                    ({**good, "qty": "열개"}, "숫자가 아닌 수량")]:
    try:
        clean_row(broken)
    except ValueError:
        pass
    except Exception as e:
        raise AssertionError(f"TODO 4: {why} 은(는) ValueError 여야 합니다 — 지금 {type(e).__name__}")
    else:
        raise AssertionError(f"TODO 4: {why} 은(는) ValueError 를 일으켜야 합니다")

clean, rejects = load_orders(Path("data/orders_raw.csv"))
assert len(clean) == 16, f"TODO 5: 정상 행은 16건이어야 합니다 (지금 {len(clean)}건)"
assert {r["line"]: r["order_id"] for r in rejects} == {8: "HB-3006", 10: "HB-3008", 13: "HB-3011", 14: "HB-3012", 16: "HB-3014"}, (
    f"TODO 5: 격리된 줄 번호·주문이 다릅니다 — 지금 {[(r['line'], r['order_id']) for r in rejects]} (헤더가 1번째 줄)"
)
assert next(r for r in rejects if r["line"] == 8)["error"] == "중복", "TODO 5: 두 번째로 나온 HB-3006 의 error 는 '중복' 이어야 합니다"
assert all(isinstance(r["error"], str) and r["error"] for r in rejects), "TODO 5: error 에는 예외 메시지(str(e))를 넣으세요"
assert sorted({o["shipper"] for o in clean}) == ["대성상사", "바다수산", "오름전자", "한결가구"], "TODO 5: 화주 이름이 정규화되지 않았습니다"

tmp = Path("tmp_check")
shutil.rmtree(tmp, ignore_errors=True)
tmp.mkdir()
(tmp / "bom.csv").write_text(
    "order_id,order_date,shipper,region,item,qty,amount,status,memo\n"
    "HB-5001,2026.05.01,(주)오름전자,서울,박스,1,\"1,000\",SHIPPED,\n"
    "HB-5002,2026-05-01,오름전자,서울,박스,x,1000,SHIPPED,\n"
    "HB-5001,2026-05-01,오름전자,서울,박스,1,1000,SHIPPED,\n",
    encoding="utf-8-sig",
)
c2, r2 = load_orders(tmp / "bom.csv")
assert [o["order_id"] for o in c2] == ["HB-5001"], "TODO 5: 엑셀 BOM 이 붙은 파일도 읽어야 합니다 (encoding='utf-8-sig')"
assert [(r["line"], r["order_id"]) for r in r2] == [(3, "HB-5002"), (4, "HB-5001")], f"TODO 5: 다른 파일에서도 격리가 맞아야 합니다 — {r2}"
(tmp / "empty.csv").write_text("order_id,order_date,shipper,region,item,qty,amount,status,memo\n", encoding="utf-8")
assert load_orders(tmp / "empty.csv") == ([], []), "TODO 5: 헤더만 있는 파일이면 ([], []) 입니다"

write_outputs(clean, rejects, tmp / "a" / "b")
saved = (tmp / "a" / "b" / "clean_orders.json").read_text(encoding="utf-8") if (tmp / "a" / "b" / "clean_orders.json").exists() else ""
assert saved, "TODO 6: out_dir/clean_orders.json 을 만드세요 (mkdir(parents=True, exist_ok=True))"
assert json.loads(saved) == clean, "TODO 6: clean_orders.json 을 다시 읽으면 clean 과 같아야 합니다"
assert "대성상사" in saved and "\\u" not in saved, "TODO 6: 한글이 그대로 보이게 ensure_ascii=False 로 쓰세요"
assert '\n  {' in saved, "TODO 6: indent=2 로 들여쓰기 하세요"
with open(tmp / "a" / "b" / "rejects.csv", encoding="utf-8", newline="") as f:
    back = list(csv.DictReader(f))
assert [(int(r["line"]), r["order_id"], r["error"]) for r in back] == [(r["line"], r["order_id"], r["error"]) for r in rejects], (
    "TODO 6: rejects.csv 는 헤더 line,order_id,error 와 rejects 의 각 행이어야 합니다 (csv.DictWriter)"
)
write_outputs(clean, rejects, tmp / "a" / "b")    # 두 번 실행해도 오류가 없어야 한다
shutil.rmtree(tmp)
print("✅ 모든 테스트 통과!")
