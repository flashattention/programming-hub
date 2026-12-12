"""예제 1: pathlib 으로 파일 다루기 — 경로, 읽기·쓰기, 인코딩

화주가 보낸 파일이 들어오는 inbox 폴더를 흉내 내며 Path 의 기본기를 익힙니다.
이 예제는 실행할 때마다 work/ 폴더를 새로 만들고 지웁니다.
"""
import shutil
from pathlib import Path

# ---- 1) Path 객체: 문자열이 아니라 '경로'로 다룬다
print("=== 1) Path 기본 ===")
data_dir = Path("data")
csv_path = data_dir / "orders_raw.csv"          # / 연산자로 경로를 잇는다 (운영체제에 맞는 구분자로)
print("경로        :", csv_path)
print("있나?       :", csv_path.exists(), "/ 파일인가?", csv_path.is_file())
print("이름·확장자 :", csv_path.name, csv_path.stem, csv_path.suffix)
print("부모 폴더   :", csv_path.parent)
print("절대 경로   :", csv_path.resolve().name, "(앞부분 생략)")

# ---- 2) 폴더 만들기, 파일 쓰기·읽기
print("\n=== 2) 쓰기와 읽기 ===")
work = Path("work")
inbox = work / "inbox" / "2026-04-14"
inbox.mkdir(parents=True, exist_ok=True)       # 중간 폴더까지, 이미 있어도 오류 없이
(inbox / "orders_대성상사.csv").write_text("order_id,amount\nHB-3001,290000\n", encoding="utf-8")
(inbox / "orders_바다수산.csv").write_text("order_id,amount\nHB-3003,90000\nHB-3007,174000\n", encoding="utf-8")
(inbox / "readme.txt").write_text("화주 파일은 매일 07시에 들어옵니다\n", encoding="utf-8")
text = (inbox / "orders_바다수산.csv").read_text(encoding="utf-8")
print(repr(text))

# ---- 3) 폴더 안의 파일 찾기: glob
print("\n=== 3) glob 으로 CSV 만 ===")
for p in sorted(inbox.glob("*.csv")):
    lines = p.read_text(encoding="utf-8").splitlines()
    print(f"  {p.name:22} 데이터 {len(lines) - 1}줄")
print("하위 폴더까지 (**):", [p.name for p in sorted(work.glob("**/*.txt"))])

# ---- 4) 큰 파일은 with open 으로 한 줄씩
print("\n=== 4) with open — 한 줄씩 읽기 ===")
with open(csv_path, encoding="utf-8") as f:       # with 블록이 끝나면 파일이 자동으로 닫힌다
    header = f.readline().rstrip("\n")
    first = f.readline().rstrip("\n")
    rest = sum(1 for _ in f)                      # 남은 줄은 메모리에 올리지 않고 세기만
print("헤더 :", header)
print("첫 줄:", first)
print("나머지 줄 수:", rest)

# ---- 5) 덧붙이기 모드 'a' — 처리 기록 남기기
print("\n=== 5) 'a' 모드로 기록 덧붙이기 ===")
log = work / "processed.log"
for name in ["orders_대성상사.csv", "orders_바다수산.csv"]:
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"2026-04-14 처리 완료 {name}\n")
print(log.read_text(encoding="utf-8"), end="")

# ---- 6) 인코딩: 엑셀에서 'CSV 로 저장'한 파일은 CP949 인 경우가 많다
print("\n=== 6) CP949 파일 ===")
legacy = work / "legacy_export.csv"
legacy.write_bytes("주문번호,화주\nHB-2001,대성상사\n".encode("cp949"))   # 레거시 엑셀이 만든 파일 흉내
try:
    legacy.read_text(encoding="utf-8")
except UnicodeDecodeError as e:
    print("utf-8 로 읽기 실패:", type(e).__name__, "-", str(e)[:60], "…")
print("cp949 로 읽기 성공:", legacy.read_text(encoding="cp949").splitlines())

# BOM: 엑셀의 'CSV UTF-8' 저장은 파일 맨 앞에 보이지 않는 표시(﻿)를 붙인다
bom = work / "excel_utf8.csv"
bom.write_text("order_id,amount\nHB-3001,290000\n", encoding="utf-8-sig")
print("utf-8 로 읽은 첫 열 이름    :", repr(bom.read_text(encoding="utf-8").split(",")[0]))
print("utf-8-sig 로 읽은 첫 열 이름:", repr(bom.read_text(encoding="utf-8-sig").split(",")[0]))

shutil.rmtree(work)                                # 예제가 만든 폴더 정리
print("\nwork/ 정리 완료:", not work.exists())
