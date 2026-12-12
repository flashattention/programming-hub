"""채점: exercise.sql 의 결과 표를 setup.sql 데이터에서 직접 구한 정답과 비교한다."""
import sqlite3
from pathlib import Path

from hublab.check import fail, ok, sql_results

db = sqlite3.connect(":memory:")
db.executescript(Path("setup.sql").read_text(encoding="utf-8"))
results = sql_results()


def q(sql: str) -> list[list]:
    return [list(r) for r in db.execute(sql).fetchall()]


def answer(cols: list[str], todo: str) -> list[list]:
    """열 이름이 cols 와 같은 마지막 결과 표를 찾는다."""
    found = [r for r in results if [c.lower() for c in r["columns"]] == cols]
    if not found:
        if any(r["columns"] == ["todo"] and r["rows"] == [[todo]] for r in results):
            fail(f"{todo}: 아직 'SELECT '{todo}' AS todo;' 자리 그대로입니다. 답 쿼리로 바꿔 주세요.")
        fail(f"{todo}: 열 이름이 ({', '.join(cols)}) 인 결과 표가 없습니다. SELECT 의 열 이름·순서·AS 별칭을 확인하세요.")
    return found[-1]["rows"]


# ---- TODO 1
want = q("SELECT order_id, amount FROM orders WHERE region='부산' AND status='CONFIRMED' ORDER BY amount DESC, order_id")
got = answer(["order_id", "amount"], "TODO 1")
if got != want:
    ids = {r[0] for r in got}
    cancelled = {r[0] for r in q("SELECT order_id FROM orders WHERE status='CANCELLED'")}
    if ids & cancelled:
        fail("TODO 1: 취소(CANCELLED)된 주문이 섞였습니다. status = 'CONFIRMED' 조건을 AND 로 더하세요.")
    if sorted(map(tuple, got)) == sorted(map(tuple, want)):
        fail("TODO 1: 주문은 맞지만 순서가 다릅니다. ORDER BY amount DESC, order_id 로 정렬하세요.")
    fail(f"TODO 1: 결과가 맞지 않습니다 (제출 {len(got)}행, 정답 {len(want)}행). region = '부산' 과 확정 조건을 확인하세요.")

# ---- TODO 2
want = q("SELECT order_id, region, amount FROM orders WHERE region IN ('서울','경기') AND amount >= 100000 ORDER BY amount DESC")
got = answer(["order_id", "region", "amount"], "TODO 2")
if got != want:
    if any(r[2] < 100000 for r in got):
        fail("TODO 2: 10만 원 미만 주문이 섞였습니다. AND 가 OR 보다 먼저 묶입니다. (region = '서울' OR region = '경기') 처럼 괄호로 감싸세요.")
    if sorted(map(tuple, got)) == sorted(map(tuple, want)):
        fail("TODO 2: 행은 맞지만 순서가 다릅니다. 금액 큰 순(ORDER BY amount DESC)으로 정렬하세요.")
    fail(f"TODO 2: 결과가 맞지 않습니다 (제출 {len(got)}행, 정답 {len(want)}행). 이 문제는 취소 주문도 포함합니다.")

# ---- TODO 3
want = q("SELECT COUNT(*) FROM orders WHERE status='CONFIRMED' AND (memo IS NULL OR memo <> '파손주의')")
got = answer(["not_fragile"], "TODO 3")
if got != want:
    wrong_null = q("SELECT COUNT(*) FROM orders WHERE status='CONFIRMED' AND memo <> '파손주의'")
    if got == wrong_null:
        fail(f"TODO 3: {got[0][0]}건은 메모가 NULL 인 주문을 빠뜨린 숫자입니다. memo <> '파손주의' 는 NULL 행에서 참이 아닙니다. memo IS NULL OR … 로 챙기세요.")
    with_cancel = q("SELECT COUNT(*) FROM orders WHERE memo IS NULL OR memo <> '파손주의'")
    if got == with_cancel:
        fail("TODO 3: 취소 주문까지 셌습니다. 확정(CONFIRMED) 주문만 세야 합니다.")
    fail(f"TODO 3: 건수가 맞지 않습니다 (제출: {got}). 한 행 한 열(COUNT(*) AS not_fragile)인지 확인하세요.")

# ---- TODO 4
want = q("SELECT order_id, COALESCE(promised_date, '미정') FROM orders WHERE order_date='2026-04-18' AND status='CONFIRMED' ORDER BY order_id")
got = answer(["order_id", "promised"], "TODO 4")
if got != want:
    if any(r[1] is None for r in got):
        fail("TODO 4: NULL 이 그대로 남아 있습니다. COALESCE(promised_date, '미정') AS promised 를 쓰세요.")
    if len(got) > len(want):
        fail("TODO 4: 행이 너무 많습니다. 4월 18일(order_date = '2026-04-18')의 확정 주문만 골라야 합니다.")
    fail(f"TODO 4: 결과가 맞지 않습니다 (제출 {len(got)}행, 정답 {len(want)}행). 정렬은 order_id 오름차순입니다.")

# ---- TODO 5
want = q("SELECT order_id, shipper_id, amount FROM orders WHERE status='CONFIRMED' ORDER BY amount DESC LIMIT 3 OFFSET 3")
got = answer(["order_id", "shipper_id", "amount"], "TODO 5")
if got != want:
    top = q("SELECT order_id, shipper_id, amount FROM orders WHERE status='CONFIRMED' ORDER BY amount DESC LIMIT 3")
    if got == top:
        fail("TODO 5: 1~3위를 냈습니다. 앞의 3개를 건너뛰려면 OFFSET 3 이 필요합니다.")
    off2 = q("SELECT order_id, shipper_id, amount FROM orders WHERE status='CONFIRMED' ORDER BY amount DESC LIMIT 3 OFFSET 2")
    if got == off2:
        fail("TODO 5: 3~5위를 냈습니다. OFFSET 은 '건너뛸 행 수'라서 4위부터 보려면 OFFSET 3 입니다.")
    fail(f"TODO 5: 결과가 맞지 않습니다 (제출 {len(got)}행). 확정 주문만, 금액 큰 순, LIMIT 3 OFFSET 3 인지 확인하세요.")

ok()
