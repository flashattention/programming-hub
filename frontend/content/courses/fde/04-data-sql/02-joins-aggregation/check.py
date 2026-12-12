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


def same_set(a, b) -> bool:
    return sorted(map(tuple, a), key=str) == sorted(map(tuple, b), key=str)


# ---- TODO 1
want = q("""SELECT s.name, COUNT(o.order_id), COALESCE(SUM(o.amount), 0)
            FROM shippers s LEFT JOIN orders o ON o.shipper_id = s.shipper_id AND o.status = 'CONFIRMED'
            GROUP BY s.shipper_id ORDER BY 3 DESC, 1""")
got = answer(["shipper", "orders", "total"], "TODO 1")
if got != want:
    names = {r[0] for r in got}
    zero = {r[0] for r in want if r[1] == 0}
    if not zero <= names:
        fail(f"TODO 1: 확정 주문이 없는 화주({', '.join(sorted(zero - names))})가 빠졌습니다. shippers 를 왼쪽에 두고 LEFT JOIN 하고, "
             "o.status 조건은 WHERE 가 아니라 ON 에 두세요.")
    if any(r[2] is None for r in got):
        fail("TODO 1: 주문 없는 화주의 total 이 NULL 입니다. COALESCE(SUM(o.amount), 0) 으로 0 을 넣으세요.")
    if any(r[0] in zero and r[1] != 0 for r in got):
        fail("TODO 1: 주문 없는 화주의 orders 가 1 입니다. COUNT(*) 는 NULL 로 채워진 행도 셉니다. COUNT(o.order_id) 를 쓰세요.")
    with_cancel = q("SELECT s.name, COUNT(o.order_id), COALESCE(SUM(o.amount),0) FROM shippers s LEFT JOIN orders o ON o.shipper_id=s.shipper_id GROUP BY s.shipper_id")
    if same_set(got, with_cancel):
        fail("TODO 1: 취소 주문까지 셌습니다. ON 절에 o.status = 'CONFIRMED' 를 더하세요.")
    if same_set(got, want):
        fail("TODO 1: 값은 맞지만 순서가 다릅니다. ORDER BY total DESC, shipper 로 정렬하세요.")
    fail(f"TODO 1: 결과가 맞지 않습니다 (제출 {len(got)}행, 정답 {len(want)}행).")

# ---- TODO 2
want = q("""SELECT sh.shipment_id, s.name, o.region, sh.driver_id, sh.fail_reason
            FROM shipments sh JOIN orders o ON o.order_id = sh.order_id JOIN shippers s ON s.shipper_id = o.shipper_id
            WHERE sh.status IN ('FAILED','RETURNED') ORDER BY 1""")
got = answer(["shipment_id", "shipper", "region", "driver_id", "fail_reason"], "TODO 2")
if got != want:
    if len(got) == len(q("SELECT 1 FROM shipments WHERE status = 'FAILED'")) and len(got) < len(want):
        fail("TODO 2: 반품(RETURNED) 건이 빠졌습니다. status IN ('FAILED', 'RETURNED') 로 고르세요.")
    if any(isinstance(r[1], int) for r in got):
        fail("TODO 2: shipper 열에 화주 번호가 들어 있습니다. shippers 와 조인해 s.name AS shipper 를 쓰세요.")
    if same_set(got, want):
        fail("TODO 2: 행은 맞지만 순서가 다릅니다. ORDER BY shipment_id 로 정렬하세요.")
    fail(f"TODO 2: 결과가 맞지 않습니다 (제출 {len(got)}행, 정답 {len(want)}행). region 은 orders 의 배송지 지역입니다.")

# ---- TODO 3
want = q("""SELECT d.driver_id, d.vehicle, COUNT(*) FROM shipments sh JOIN drivers d ON d.driver_id = sh.driver_id
            WHERE sh.status = 'DELIVERED' GROUP BY d.driver_id HAVING COUNT(*) >= 5 ORDER BY 3 DESC, 1""")
got = answer(["driver_id", "vehicle", "delivered"], "TODO 3")
if got != want:
    all_status = q("""SELECT d.driver_id, d.vehicle, COUNT(*) FROM shipments sh JOIN drivers d ON d.driver_id = sh.driver_id
                      GROUP BY d.driver_id HAVING COUNT(*) >= 5""")
    if same_set(got, all_status):
        fail("TODO 3: 배송 완료가 아닌 건까지 셌습니다. 묶기 전에 WHERE sh.status = 'DELIVERED' 로 거르세요.")
    if len(got) > len(want):
        fail("TODO 3: 5건 미만인 기사가 섞였습니다. GROUP BY 뒤에 HAVING COUNT(*) >= 5 를 쓰세요.")
    if same_set(got, want):
        fail("TODO 3: 값은 맞지만 순서가 다릅니다. ORDER BY delivered DESC, driver_id 로 정렬하세요.")
    fail(f"TODO 3: 결과가 맞지 않습니다 (제출 {len(got)}행, 정답 {len(want)}행).")

# ---- TODO 4
want = q("""SELECT o.region, SUM(o.amount), SUM(sc.n) FROM orders o
            JOIN (SELECT order_id, COUNT(*) n FROM shipments GROUP BY order_id) sc ON sc.order_id = o.order_id
            WHERE o.status = 'CONFIRMED' GROUP BY o.region ORDER BY 2 DESC""")
got = answer(["region", "total_amount", "shipment_count"], "TODO 4")
if got != want:
    inflated = q("""SELECT o.region, SUM(o.amount), COUNT(*) FROM orders o JOIN shipments sh ON sh.order_id = o.order_id
                    WHERE o.status = 'CONFIRMED' GROUP BY o.region""")
    if same_set(got, inflated):
        fail("TODO 4: 광주·대구의 금액이 부풀었습니다(팬아웃). 분할 배송된 주문의 금액이 배송 건 수만큼 더해졌습니다. "
             "shipments 를 먼저 order_id 별로 묶은 하위 쿼리와 조인하세요.")
    want_amt = {r[0]: r[1] for r in want}
    if all(want_amt.get(r[0]) == r[1] for r in got) and len(got) == len(want):
        fail("TODO 4: 금액은 맞지만 배송 건수가 다릅니다. 지역별 배송 건수는 하위 쿼리의 n 을 SUM 해야 합니다.")
    if same_set(got, want):
        fail("TODO 4: 값은 맞지만 순서가 다릅니다. ORDER BY total_amount DESC 로 정렬하세요.")
    fail(f"TODO 4: 결과가 맞지 않습니다 (제출 {len(got)}행). 확정 주문만 대상인지 확인하세요.")

# ---- TODO 5
want = q("""SELECT o.order_id, s.name, COUNT(*), SUM(i.qty * i.unit_price) FROM orders o
            JOIN shippers s ON s.shipper_id = o.shipper_id JOIN order_items i ON i.order_id = o.order_id
            WHERE o.status = 'CONFIRMED' GROUP BY o.order_id HAVING COUNT(*) >= 3 ORDER BY 1""")
got = answer(["order_id", "shipper", "item_kinds", "items_total"], "TODO 5")
if got != want:
    cancelled = {r[0] for r in q("SELECT order_id FROM orders WHERE status = 'CANCELLED'")}
    if any(r[0] in cancelled for r in got):
        fail("TODO 5: 취소 주문이 섞였습니다. WHERE o.status = 'CONFIRMED' 를 넣으세요.")
    if {r[0] for r in got} == {r[0] for r in want}:
        fail("TODO 5: 주문은 맞지만 숫자가 다릅니다. item_kinds 는 COUNT(*), items_total 은 SUM(i.qty * i.unit_price) 입니다.")
    fail(f"TODO 5: 결과가 맞지 않습니다 (제출 {len(got)}행, 정답 {len(want)}행). HAVING COUNT(*) >= 3 을 확인하세요.")

ok()
