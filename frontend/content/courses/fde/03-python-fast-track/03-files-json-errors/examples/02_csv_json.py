"""예제 2: csv 와 json 모듈 — 쉼표로 자르지 말고 해석기에 맡기기

화주 주문 CSV(data/orders_raw.csv)와 배송 앱 이벤트(data/events.jsonl)를 읽고,
정리한 결과를 다시 CSV·JSON 으로 써 봅니다.
"""
import csv
import json
from pathlib import Path

CSV_PATH = Path("data/orders_raw.csv")

# ---- 1) split(",") 의 한계
print("=== 1) split(',') 로 자르면 ===")
line = CSV_PATH.read_text(encoding="utf-8").splitlines()[3]      # HB-3003 줄 (memo 에 쉼표가 있다)
print("원본     :", line)
print("split    :", len(line.split(",")), "칸 →", line.split(",")[-2:])
print("csv 모듈 :", len(next(csv.reader([line]))), "칸 →", next(csv.reader([line]))[-2:])

# ---- 2) DictReader: 헤더를 키로 하는 dict 가 한 줄씩
print("\n=== 2) csv.DictReader ===")
with open(CSV_PATH, encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
print("행 수:", len(rows))
print("첫 행:", rows[0])
print("값은 전부 문자열:", repr(rows[0]["qty"]), repr(rows[0]["amount"]))
short = next(r for r in rows if r["order_id"] == "HB-3014")
print("칸이 모자란 행:", {k: short[k] for k in ("amount", "status", "memo")}, "← 없는 칸은 None")

# ---- 3) 금액을 정리해 화주별 합계 (정리는 다음 예제·과제에서 제대로)
print("\n=== 3) 간단 집계 ===")
total: dict[str, int] = {}
for r in rows:
    amount_text = (r["amount"] or "").replace(",", "").replace("원", "")
    if amount_text.isdigit():
        total[r["shipper"]] = total.get(r["shipper"], 0) + int(amount_text)
for shipper, amount in sorted(total.items()):
    print(f"  {shipper!r:22} {amount:>10,}")
print("  ↑ 같은 회사가 이름 표기 때문에 여러 줄로 나뉘었다 (과제에서 정규화)")

# ---- 4) DictWriter 로 CSV 쓰기
print("\n=== 4) csv.DictWriter ===")
out = Path("out")
out.mkdir(exist_ok=True)
with open(out / "failed.csv", "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["order_id", "shipper", "memo"])
    writer.writeheader()
    for r in rows:
        if (r["status"] or "").upper() == "FAILED":
            writer.writerow({"order_id": r["order_id"], "shipper": r["shipper"], "memo": r["memo"]})
print((out / "failed.csv").read_text(encoding="utf-8"))

# ---- 5) JSON: 문자열 ↔ 파이썬 객체
print("=== 5) json.loads / json.dumps ===")
raw = '{"order_id": "HB-3017", "proof": {"signed_by": "경비실", "photo": true}, "delay_min": null}'
event = json.loads(raw)                         # JSON 텍스트 → dict
print("파이썬 값:", event, "| true→", event["proof"]["photo"], "| null→", event["delay_min"])
print("ensure_ascii 기본값:", json.dumps({"화주": "대성상사"}))
print("ensure_ascii=False :", json.dumps({"화주": "대성상사"}, ensure_ascii=False))

# ---- 6) JSON Lines: 한 줄에 JSON 하나. 깨진 줄이 섞여 있다
print("\n=== 6) events.jsonl 읽기 ===")
ok, bad = [], []
with open("data/events.jsonl", encoding="utf-8") as f:
    for no, line in enumerate(f, start=1):
        if not line.strip():
            continue
        try:
            ok.append(json.loads(line))
        except json.JSONDecodeError as e:
            bad.append((no, e.msg))
print(f"읽은 이벤트 {len(ok)}개, 깨진 줄 {len(bad)}개 → {bad}")
print("order_id 없는 이벤트:", [e.get("driver") for e in ok if "order_id" not in e])

# ---- 7) 결과를 JSON 파일로 저장
summary = {"events": len(ok), "broken_lines": [n for n, _ in bad], "failed": [e["order_id"] for e in ok if e["type"] == "FAILED"]}
(out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print("\n=== 7) out/summary.json ===")
print((out / "summary.json").read_text(encoding="utf-8"))
