"""채점: 트랜잭션·업서트·SAVEPOINT·마이그레이션·멱등성 결과를 확인한다."""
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


# ---- TODO 1: 원자적 주문 생성
want_order = [["HB-9002", 80000, "PAID"]]
got_order = answer(["order_id", "total_cents", "status"], "TODO 1")
if got_order != want_order:
    fail(f"TODO 1: 주문 결과가 {got_order} 입니다. order_id·total_cents·status 와 COMMIT 을 확인하세요.")

want_inv = [["P-200", 2], ["P-300", 4]]
got_inv = answer(["product_id", "qty"], "TODO 1")
if got_inv != want_inv:
    fail(f"TODO 1: 재고 결과가 {got_inv} 입니다. WH-ICN 의 P-200 은 3, P-300 은 1만큼 차감해야 합니다.")

# ---- TODO 2: 업서트
want = [["WH-BSN", "P-100", 5], ["WH-ICN", "P-300", 8]]
got = answer(["warehouse_id", "product_id", "qty"], "TODO 2")
if got != want:
    if any(r[2] < 0 for r in got):
        fail("TODO 2: 재고가 음수입니다. 기존 값에 더하는지 확인하세요.")
    fail(f"TODO 2: 결과가 {got} 입니다. ON CONFLICT (warehouse_id, product_id) DO UPDATE SET qty = inventory.qty + EXCLUDED.qty 를 확인하세요.")

# ---- TODO 3: SAVEPOINT
stage_tables = [r for r in results if [c.lower() for c in r["columns"]] == ["stage", "total_cents"]]
if not stage_tables:
    fail("TODO 3: stage, total_cents 열을 가진 결과가 없습니다. 할인 전후 total_cents 를 조회하세요.")
got = [row for t in stage_tables for row in t["rows"]]
want = [["after_discount", 41000], ["after_rollback", 42000]]
if got != want:
    if len(got) < 2:
        fail("TODO 3: after_discount 와 after_rollback 두 행이 필요합니다.")
    if got[0][1] == 42000:
        fail("TODO 3: 할인 적용 후 값이 그대로입니다. total_cents - 1000 을 실행하세요.")
    if got[-1][1] != 42000:
        fail("TODO 3: ROLLBACK TO 이후 값이 42000 이 아닙니다. SAVEPOINT 이름과 ROLLBACK TO / RELEASE 순서를 확인하세요.")
    fail(f"TODO 3: 결과가 {got} 입니다. stage 이름과 순서를 확인하세요.")

# ---- TODO 4: 확장-이관
want = [
    ["CANCELLED", "cancelled", 1],
    ["PAID", "paid", 1],
    ["PENDING", "pending", 1],
    ["SHIPPED", "shipped", 1],
]
got = answer(["status", "status_v2", "n"], "TODO 4")
if got != want:
    if any(r[1] is None for r in got):
        fail("TODO 4: status_v2 가 NULL 입니다. UPDATE 로 기존 status 를 채우세요.")
    if any(r[1] != r[0].lower() for r in got):
        fail("TODO 4: status_v2 가 소문자로 변환되지 않았습니다. lower(status) 를 사용하세요.")
    fail(f"TODO 4: 결과가 {got} 입니다. HB-800% 주문만 조회했는지, GROUP BY status, status_v2 인지 확인하세요.")

# ---- TODO 5: 멱등성 키
want = [["pay-HB-8001", 1, 42000]]
got = answer(["idempotency_key", "n", "amount"], "TODO 5")
if got != want:
    if got and got[0][1] > 1:
        fail("TODO 5: 같은 idempotency_key 로 결제가 2건 이상 생겼습니다. ON CONFLICT (idempotency_key) DO NOTHING 을 쓰세요.")
    fail(f"TODO 5: 결과가 {got} 입니다. 기존 결제 42000 이 1건만 남아야 합니다.")

ok()
