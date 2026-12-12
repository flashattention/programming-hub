"""채점: wms_dump 정규화 검증, 복합 인덱스, 스타 스키마 집계를 확인한다."""
import sqlite3
from pathlib import Path

from hublab.check import fail, ok, sql_results

db = sqlite3.connect(":memory:")
db.executescript(Path("setup.sql").read_text(encoding="utf-8"))
results = sql_results()


def q(sql: str) -> list[list]:
    return [list(r) for r in db.execute(sql).fetchall()]


def answer(cols: list[str], todo: str) -> list[list]:
    found = [r for r in results if [c.lower() for c in r["columns"]] == cols]
    if not found:
        if any(r["columns"] == ["todo"] and r["rows"] == [[todo]] for r in results):
            fail(f"{todo}: 아직 'SELECT '{todo}' AS todo;' 자리 그대로입니다. 답 쿼리로 바꿔 주세요.")
        fail(f"{todo}: 열 이름이 ({', '.join(cols)}) 인 결과 표가 없습니다. SELECT 의 열 이름·순서·AS 별칭을 확인하세요.")
    return found[-1]["rows"]


# ---- TODO 1: 화주별 등급 종류
want = q("""
    SELECT shipper_name, COUNT(DISTINCT shipper_tier)
    FROM wms_dump
    GROUP BY shipper_name
    ORDER BY shipper_name
""")
got = answer(["shipper_name", "tier_count"], "TODO 1")
if got != want:
    if len(got) != len(want):
        fail(f"TODO 1: 화주는 {len(want)}곳인데 {len(got)}행입니다. GROUP BY shipper_name 으로 묶으세요.")
    if any(r[1] != 1 for r in got):
        fail("TODO 1: 등급 종류가 2 이상인 화주가 있습니다. wms_dump 의 중복을 확인하세요.")
    fail("TODO 1: 값이나 정렬이 맞지 않습니다. ORDER BY shipper_name 과 COUNT(DISTINCT shipper_tier) 를 확인하세요.")

# ---- TODO 2: 정규화 검증 요약
want = q("""
    SELECT 'order_fields' AS check_name, COUNT(*) AS mismatches
    FROM (
        SELECT DISTINCT d.order_id
        FROM wms_dump AS d
        JOIN orders AS o ON o.order_id = d.order_id
        JOIN shippers AS s ON s.shipper_id = o.shipper_id
        WHERE d.order_date != o.order_date
           OR d.region != o.region
           OR d.order_status != o.status
           OR d.shipper_name != s.name
    )
    UNION ALL
    SELECT 'shipper_tier', COUNT(*)
    FROM (
        SELECT DISTINCT d.shipper_name
        FROM wms_dump AS d
        JOIN shippers AS s ON s.name = d.shipper_name
        WHERE d.shipper_tier != s.tier
    )
    ORDER BY check_name
""")
got = answer(["check_name", "mismatches"], "TODO 2")
if got != want:
    if [r[0] for r in got] != ["order_fields", "shipper_tier"]:
        fail("TODO 2: check_name 은 order_fields, shipper_tier 두 행이어야 합니다. UNION ALL 과 ORDER BY check_name 을 확인하세요.")
    if any(r[1] != 0 for r in got):
        fail("TODO 2: 불일치가 0이 아닙니다. 조인 키(order_id, shipper_id/name)와 비교 열을 확인하세요.")
    fail("TODO 2: 결과가 맞지 않습니다. 두 서브쿼리의 COUNT 와 UNION ALL 구조를 확인하세요.")

# ---- TODO 3: 복합 인덱스와 실행 계획
index_tables = [r for r in results if [c.lower() for c in r["columns"]] == ["name", "sql"]]
if not index_tables:
    fail("TODO 3: sqlite_master 에서 name, sql 을 조회한 결과가 없습니다. 인덱스를 만든 뒤 SELECT name, sql FROM sqlite_master ... 를 실행하세요.")
index_rows = index_tables[-1]["rows"]
if not index_rows:
    fail("TODO 3: idx_shipments_driver_status 인덱스가 없습니다. CREATE INDEX 문을 확인하세요.")
name, sql = index_rows[0][0], index_rows[0][1]
if name != "idx_shipments_driver_status":
    fail(f"TODO 3: 인덱스 이름이 {name} 입니다. idx_shipments_driver_status 로 만드세요.")
compact = "".join(str(sql).lower().split())
if "shipments(driver_id,status)" not in compact:
    fail("TODO 3: 인덱스 열 순서가 (driver_id, status) 가 아닙니다. 왼쪽 접두사가 driver_id 여야 합니다.")

plan_tables = [r for r in results if "detail" in [c.lower() for c in r["columns"]]]
if not plan_tables:
    fail("TODO 3: EXPLAIN QUERY PLAN 결과가 없습니다. 인덱스를 만든 뒤 계획을 출력하세요.")
plan_cols = [c.lower() for c in plan_tables[-1]["columns"]]
detail_idx = plan_cols.index("detail")
details = [str(row[detail_idx]) for row in plan_tables[-1]["rows"]]
if not any(
    ("using index idx_shipments_driver_status" in d.lower())
    or ("using covering index idx_shipments_driver_status" in d.lower())
    for d in details
):
    fail("TODO 3: 계획에 idx_shipments_driver_status 사용이 보이지 않습니다. WHERE driver_id = 'D11' AND status = 'FAILED' 조건과 인덱스 열을 확인하세요.")

# ---- TODO 4: 스타 스키마 집계
want = q("""
    WITH fact AS (
        SELECT sh.shipment_id,
               substr(COALESCE(sh.delivered_at, sh.shipped_at), 1, 10) AS date_key,
               o.shipper_id, sh.driver_id, sh.warehouse_id, o.region,
               CASE WHEN sh.status = 'DELIVERED' THEN 1 ELSE 0 END AS delivered_cnt,
               CASE WHEN sh.status IN ('FAILED', 'RETURNED') THEN 1 ELSE 0 END AS failed_cnt
        FROM shipments AS sh
        JOIN orders AS o ON o.order_id = sh.order_id
    )
    SELECT s.tier, w.name AS warehouse,
           SUM(f.delivered_cnt) AS delivered, SUM(f.failed_cnt) AS failed
    FROM fact AS f
    JOIN shippers AS s ON s.shipper_id = f.shipper_id
    JOIN warehouses AS w ON w.warehouse_id = f.warehouse_id
    GROUP BY s.tier, w.name
    ORDER BY s.tier, w.name
""")
got = answer(["tier", "warehouse", "delivered", "failed"], "TODO 4")
if got != want:
    if len(got) != len(want):
        fail(f"TODO 4: 등급·창고 조합은 {len(want)}행인데 {len(got)}행입니다. fact_shipments 와 GROUP BY s.tier, w.name 을 확인하세요.")
    if any(r[2] != w[2] or r[3] != w[3] for r, w in zip(got, want)):
        fail("TODO 4: delivered/failed 합계가 맞지 않습니다. CASE 조건(DELIVERED, FAILED/RETURNED)과 SUM 을 확인하세요.")
    fail("TODO 4: 값은 맞지만 순서가 다릅니다. ORDER BY tier, warehouse 를 쓰세요.")

ok()
