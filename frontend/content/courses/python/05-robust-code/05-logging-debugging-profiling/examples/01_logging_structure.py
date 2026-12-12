"""예제 1: 로거 계층·핸들러·전파"""

import io
import logging

stream = io.StringIO()
handler = logging.StreamHandler(stream)
handler.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))

root = logging.getLogger("demo")
root.setLevel(logging.DEBUG)
root.addHandler(handler)
root.propagate = False

orders = logging.getLogger("demo.orders")
orders.info("주문 접수", extra={"order_id": "HB-1"})
orders.warning("재고 부족")

try:
    1 / 0
except ZeroDivisionError:
    orders.exception("계산 실패")

print(stream.getvalue())

stream2 = io.StringIO()
child = logging.getLogger("demo.child")
child.setLevel(logging.ERROR)
child.addHandler(logging.StreamHandler(stream2))
child.propagate = False
child.info("보이지 않음")
child.error("보임")
print("child:", stream2.getvalue())
