"""예제 3: 처음 보는 고객 스키마 정찰하기 (Python + sqlite3)

고객 DB 에 처음 붙었을 때 FDE 가 돌리는 "정찰 스크립트"의 축소판입니다.
1) 테이블·열·키·인덱스 목록  2) 테이블별 행 수  3) 문서에 없는 관계(조인 키) 추정
4) 제약이 실제로 무엇을 막는지  5) 인덱스가 있을 때와 없을 때의 시간 차이
"""

import sqlite3
import time
from pathlib import Path

con = sqlite3.connect(":memory:")
con.executescript(Path("setup.sql").read_text(encoding="utf-8"))
con.execute("PRAGMA foreign_keys = ON")


def rows(sql: str, *args) -> list[tuple]:
    return con.execute(sql, args).fetchall()


print("=== 1) 테이블과 열 ===")
tables = [r[0] for r in rows("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]
for t in tables:
    cols = rows(f"PRAGMA table_info({t})")  # (cid, name, type, notnull, default, pk)
    desc = []
    for _, name, typ, notnull, _, pk in cols:
        mark = " PK" if pk else (" NOT NULL" if notnull else "")
        desc.append(f"{name}:{typ or '?'}{mark}")
    fks = rows(f"PRAGMA foreign_key_list({t})")  # (id, seq, table, from, to, ...)
    fk_desc = [f"{fk[3]}→{fk[2]}.{fk[4]}" for fk in fks]
    print(f"- {t}: {', '.join(desc)}")
    if fk_desc:
        print(f"    외래 키: {', '.join(fk_desc)}")

print("\n=== 2) 테이블별 행 수 (큰 테이블부터) ===")
counts = sorted(((t, rows(f"SELECT COUNT(*) FROM {t}")[0][0]) for t in tables), key=lambda x: -x[1])
for t, n in counts:
    print(f"{t:<16}{n:>6}")

print("\n=== 3) 문서에 없는 관계 추정: 이름이 같은 열을 찾아 값이 얼마나 겹치는지 ===")
# wms_dump 는 외래 키가 없다. 그래도 order_id 가 orders 와 이어질 수 있는지 값으로 확인한다
total, matched = rows(
    "SELECT COUNT(DISTINCT d.order_id), COUNT(DISTINCT o.order_id) FROM wms_dump d LEFT JOIN orders o ON o.order_id = d.order_id"
)[0]
print(f"wms_dump.order_id {total}개 중 orders 에 있는 것 {matched}개 → {matched / total:.0%} 일치")
dup = rows("SELECT order_id, COUNT(*) FROM shipments GROUP BY order_id HAVING COUNT(*) > 1")
print(f"shipments.order_id 가 2번 이상 나오는 주문: {[d[0] for d in dup]} → orders : shipments 는 1:N")

print("\n=== 4) 제약이 막아 주는 것 ===")
attempts = [
    ("같은 주문 ID 다시 넣기 (PRIMARY KEY)", "INSERT INTO orders VALUES ('HB-5001', 1, '2026-04-20', '서울', 1000, 'CONFIRMED', NULL, NULL)"),
    ("없는 화주 번호로 주문 넣기 (FOREIGN KEY)", "INSERT INTO orders VALUES ('HB-9999', 99, '2026-04-20', '서울', 1000, 'CONFIRMED', NULL, NULL)"),
    ("필수 값 비우기 (NOT NULL)", "INSERT INTO orders VALUES ('HB-9998', 1, NULL, '서울', 1000, 'CONFIRMED', NULL, NULL)"),
    ("화주 이름 중복 (UNIQUE)", "INSERT INTO shippers VALUES (99, '대성상사', 'BASIC', '부산', '2026-04-20')"),
]
for label, sql in attempts:
    try:
        con.execute(sql)
        print(f"- {label}: 들어갔습니다 (막히지 않음)")
    except sqlite3.IntegrityError as e:
        print(f"- {label}: 거부됨 → {e}")
print("- 정규화 전 wms_dump 에는 제약이 없어서 위와 같은 행이 모두 들어갑니다:")
con.execute("INSERT INTO wms_dump (order_id, shipper_name) VALUES ('HB-5001', NULL)")
print("  wms_dump 에 화주 없는 HB-5001 중복 행 추가 성공 →", rows("SELECT COUNT(*) FROM wms_dump WHERE order_id = 'HB-5001'")[0][0], "행")

print("\n=== 5) 인덱스의 효과: 이벤트 20만 건에서 한 배송 건의 최신 이벤트 1000번 찾기 ===")
con.execute("CREATE TABLE big_events (event_id INTEGER PRIMARY KEY, shipment_id INTEGER, status TEXT, event_at TEXT)")
con.executemany(
    "INSERT INTO big_events (shipment_id, status, event_at) VALUES (?, ?, ?)",
    ((i % 40000, "SHIPPED", f"2026-04-{13 + i % 7:02d}T{i % 24:02d}:00:00+09:00") for i in range(200_000)),
)
query = "SELECT status, event_at FROM big_events WHERE shipment_id = ? ORDER BY event_at DESC LIMIT 1"


def bench() -> float:
    start = time.perf_counter()
    for sid in range(0, 40000, 40):
        con.execute(query, (sid,)).fetchone()
    return time.perf_counter() - start


plan = rows("EXPLAIN QUERY PLAN " + query, 1)
no_idx = bench()
print(f"인덱스 없음: {no_idx:.3f}초  계획: {[p[3] for p in plan]}")
con.execute("CREATE INDEX idx_big ON big_events (shipment_id, event_at)")
plan = rows("EXPLAIN QUERY PLAN " + query, 1)
with_idx = bench()
print(f"인덱스 있음: {with_idx:.3f}초  계획: {[p[3] for p in plan]}")
print(f"→ 약 {no_idx / max(with_idx, 1e-9):.0f}배 빨라졌습니다 (기계마다 다름)")
