"""예제 3: 관찰자와 단계 조합"""

from collections.abc import Callable


class OrderEvents:
    def __init__(self) -> None:
        self._subscribers: list[Callable[[str], None]] = []

    def subscribe(self, fn: Callable[[str], None]) -> None:
        self._subscribers.append(fn)

    def emit(self, order_id: str) -> None:
        for fn in list(self._subscribers):
            fn(order_id)


events = OrderEvents()
received: list[str] = []
events.subscribe(received.append)
events.subscribe(lambda oid: print("audit:", oid))
events.emit("HB-1")
print("received:", received)


def import_orders(fetch, parse, save) -> int:
    raw = fetch()
    rows = parse(raw)
    save(rows)
    return len(rows)


saved: list[list[str]] = []
count = import_orders(
    fetch=lambda: "a,b\nc,d",
    parse=lambda raw: [line.split(",") for line in raw.splitlines()],
    save=saved.append,
)
print("imported:", count, saved)
