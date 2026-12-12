"""예제 3: Protocol과 합성으로 결합도 낮추기"""

from typing import Protocol


class Notifier(Protocol):
    def send(self, message: str) -> None: ...


class Repository(Protocol):
    def save(self, order: dict) -> None: ...
    def find(self, order_id: str) -> dict | None: ...


class EmailNotifier:
    def send(self, message: str) -> None:
        print("email:", message)


class SlackNotifier:
    def send(self, message: str) -> None:
        print("slack:", message)


class InMemoryRepository:
    def __init__(self) -> None:
        self.orders: dict[str, dict] = {}

    def save(self, order: dict) -> None:
        self.orders[order["id"]] = order

    def find(self, order_id: str) -> dict | None:
        return self.orders.get(order_id)


class OrderService:
    def __init__(self, repo: Repository, notifier: Notifier):
        self._repo = repo
        self._notifier = notifier

    def place(self, order_id: str) -> None:
        self._repo.save({"id": order_id, "status": "PLACED"})
        self._notifier.send(f"주문 {order_id} 접수")


repo = InMemoryRepository()
service = OrderService(repo, SlackNotifier())
service.place("HB-8001")
print(repo.find("HB-8001"))

service2 = OrderService(repo, EmailNotifier())
service2.place("HB-8002")
print("저장된 주문 수:", len(repo.orders))
