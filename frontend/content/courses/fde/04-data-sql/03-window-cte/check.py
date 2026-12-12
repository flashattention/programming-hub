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


# ---- TODO 1: 배송 건별 최신 이벤트
want = q("""SELECT shipment_id, status, event_at FROM (
              SELECT *, ROW_NUMBER() OVER (PARTITION BY shipment_id ORDER BY event_at DESC) rn FROM shipment_events)
            WHERE rn = 1 ORDER BY shipment_id""")
got = answer(["shipment_id", "last_status", "last_event_at"], "TODO 1")
if got != want:
    if len(got) > len(want):
        fail(f"TODO 1: 배송 건은 {len(want)}개인데 {len(got)}행입니다. 바깥 쿼리에서 rn = 1 인 행만 남기세요.")
    first = q("""SELECT shipment_id, status, event_at FROM (
                   SELECT *, ROW_NUMBER() OVER (PARTITION BY shipment_id ORDER BY event_at) rn FROM shipment_events)
                 WHERE rn = 1 ORDER BY shipment_id""")
    if got == first:
        fail("TODO 1: 가장 '처음' 이벤트(RECEIVED)를 골랐습니다. 최신이 1번이 되도록 ORDER BY event_at DESC 로 번호를 매기세요.")
    if same_set(got, want):
        fail("TODO 1: 값은 맞지만 순서가 다릅니다. ORDER BY shipment_id 로 정렬하세요.")
    fail(f"TODO 1: 결과가 맞지 않습니다 (제출 {len(got)}행, 정답 {len(want)}행). PARTITION BY shipment_id 인지 확인하세요.")

# ---- TODO 2: 화주별 금액 상위 2건
want = q("""SELECT shipper, order_id, amount, rnk FROM (
              SELECT s.name shipper, o.order_id, o.amount,
                     ROW_NUMBER() OVER (PARTITION BY o.shipper_id ORDER BY o.amount DESC) rnk
              FROM orders o JOIN shippers s ON s.shipper_id = o.shipper_id WHERE o.status = 'CONFIRMED')
            WHERE rnk <= 2 ORDER BY shipper, rnk""")
got = answer(["shipper", "order_id", "amount", "rnk"], "TODO 2")
if got != want:
    if len(got) <= 2:
        fail("TODO 2: 전체에서 상위 2건만 남았습니다. 순위를 화주마다 따로 매기려면 OVER (PARTITION BY 화주 …) 가 필요합니다.")
    if any(r[3] not in (1, 2) for r in got):
        fail("TODO 2: rnk 가 3 이상인 행이 있습니다. 바깥 쿼리에서 rnk <= 2 로 거르세요.")
    if any(r[3] == 1 and r[2] < m[2] for r in got for m in want if m[0] == r[0] and m[3] == 1):
        fail("TODO 2: 1위가 가장 큰 금액이 아닙니다. ORDER BY o.amount DESC 로 순위를 매기세요.")
    cancelled = {r[0] for r in q("SELECT order_id FROM orders WHERE status = 'CANCELLED'")}
    if any(r[1] in cancelled for r in got):
        fail("TODO 2: 취소 주문이 순위에 들어갔습니다. 윈도 함수를 계산하기 전에 WHERE o.status = 'CONFIRMED' 로 거르세요.")
    if same_set(got, want):
        fail("TODO 2: 값은 맞지만 순서가 다릅니다. ORDER BY shipper, rnk 로 정렬하세요.")
    fail(f"TODO 2: 결과가 맞지 않습니다 (제출 {len(got)}행, 정답 {len(want)}행).")

# ---- TODO 3: 일별 금액과 누적
want = q("""SELECT order_date, d, SUM(d) OVER (ORDER BY order_date) FROM (
              SELECT order_date, SUM(amount) d FROM orders WHERE status = 'CONFIRMED' GROUP BY order_date)
            ORDER BY order_date""")
got = answer(["order_date", "daily_amount", "running_amount"], "TODO 3")
if got != want:
    if [r[:2] for r in got] == [r[:2] for r in want]:
        if all(r[1] == r[2] for r in got):
            fail("TODO 3: running_amount 가 daily_amount 와 같습니다. SUM(daily_amount) OVER (ORDER BY order_date) 로 누적하세요.")
        fail("TODO 3: 일별 금액은 맞지만 누적 금액이 다릅니다. OVER 안에 ORDER BY order_date 가 있는지 확인하세요.")
    with_cancel = q("SELECT order_date, SUM(amount) FROM orders GROUP BY order_date ORDER BY 1")
    if [r[:2] for r in got] == with_cancel:
        fail("TODO 3: 취소 주문까지 더했습니다. 확정(CONFIRMED) 주문만 더하세요.")
    fail(f"TODO 3: 결과가 맞지 않습니다 (제출 {len(got)}행, 정답 {len(want)}행). 일별로 먼저 묶은 CTE 위에 윈도를 쓰세요.")

# ---- TODO 4: 빈 날 포함 달력
want = q("""WITH RECURSIVE c(day) AS (SELECT '2026-04-13' UNION ALL SELECT date(day, '+1 day') FROM c WHERE day < '2026-04-19')
            SELECT c.day, COUNT(o.order_id), COALESCE(SUM(o.amount), 0) FROM c
            LEFT JOIN orders o ON o.order_date = c.day AND o.status = 'CONFIRMED' GROUP BY c.day ORDER BY c.day""")
got = answer(["day", "orders", "amount"], "TODO 4")
if got != want:
    days = [r[0] for r in got]
    if len(got) < 7:
        missing = [r[0] for r in want if r[0] not in days]
        fail(f"TODO 4: {', '.join(missing)} 가 빠졌습니다. 재귀 CTE 달력을 왼쪽에 두고 orders 를 LEFT JOIN 하세요. "
             "확정 조건을 WHERE 에 두면 빈 날이 사라집니다(ON 에 두세요).")
    if len(got) > 7:
        fail("TODO 4: 7행보다 많습니다. 재귀의 멈춤 조건(day < '2026-04-19')과 GROUP BY c.day 를 확인하세요.")
    if any(r[2] is None for r in got):
        fail("TODO 4: 빈 날의 amount 가 NULL 입니다. COALESCE(SUM(o.amount), 0) 을 쓰세요.")
    if any(r[1] == 1 for r, w in zip(got, want) if w[1] == 0):
        fail("TODO 4: 빈 날의 orders 가 1 입니다. COUNT(*) 대신 COUNT(o.order_id) 를 쓰세요.")
    fail("TODO 4: 건수나 금액이 맞지 않습니다. 취소 주문을 빼는 조건(o.status = 'CONFIRMED')을 ON 에 두었는지 확인하세요.")

# ---- TODO 5: 실패 뒤 다음 이벤트
want = q("""SELECT shipment_id, event_at, ns, CAST(ROUND((julianday(na) - julianday(event_at)) * 1440) AS INTEGER) FROM (
              SELECT *, LEAD(status) OVER w ns, LEAD(event_at) OVER w na FROM shipment_events
              WINDOW w AS (PARTITION BY shipment_id ORDER BY event_at))
            WHERE status = 'FAILED' ORDER BY shipment_id""")
got = answer(["shipment_id", "failed_at", "next_status", "minutes_to_next"], "TODO 5")
if len(got) != len(want):
    fail(f"TODO 5: 실패 이벤트는 {len(want)}건인데 {len(got)}행입니다. 바깥 쿼리에서 status = 'FAILED' 만 남기세요.")
if [r[:2] for r in got] != [r[:2] for r in want]:
    fail("TODO 5: shipment_id / failed_at 이 맞지 않습니다. 실패 이벤트의 event_at 을 failed_at 으로, shipment_id 순으로 정렬하세요.")
if all(r[2] is None for r in got):
    fail("TODO 5: next_status 가 모두 NULL 입니다. FAILED 만 먼저 거른 뒤 LEAD 를 쓰면 다음 이벤트가 사라집니다. "
         "CTE 에서 모든 이벤트에 LEAD 를 계산하고 바깥에서 거르세요.")
if [r[2] for r in got] != [r[2] for r in want]:
    fail("TODO 5: next_status 가 맞지 않습니다. LEAD(status) OVER (PARTITION BY shipment_id ORDER BY event_at) 인지 확인하세요.")
for g, w in zip(got, want):
    if w[3] is None:
        if g[3] is not None:
            fail(f"TODO 5: 배송 건 {g[0]} 은 다음 이벤트가 없으니 minutes_to_next 도 NULL 이어야 합니다.")
    elif g[3] is None or abs(float(g[3]) - w[3]) > 1:
        fail(f"TODO 5: 배송 건 {g[0]} 의 minutes_to_next 가 {g[3]} 입니다 (정답 {w[3]}). "
             "(julianday(다음) - julianday(지금)) * 24 * 60 을 반올림하세요.")

ok()
