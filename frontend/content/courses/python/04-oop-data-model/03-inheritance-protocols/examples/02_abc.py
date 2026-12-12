"""예제 2: ABC로 구현 강제하기"""

from abc import ABC, abstractmethod


class PaymentMethod(ABC):
    @abstractmethod
    def pay(self, amount_cents: int) -> str:
        ...

    @abstractmethod
    def cancel(self, transaction_id: str) -> None:
        ...

    def describe(self) -> str:
        return f"{type(self).__name__} 결제 수단"


class CardPayment(PaymentMethod):
    def pay(self, amount_cents: int) -> str:
        return f"card-{amount_cents}"

    def cancel(self, transaction_id: str) -> None:
        print("카드 취소:", transaction_id)


class BrokenPayment(PaymentMethod):
    def pay(self, amount_cents: int) -> str:
        return f"broken-{amount_cents}"


card = CardPayment()
print(card.describe(), card.pay(1000))
card.cancel("tx-1")

try:
    BrokenPayment()
except TypeError as e:
    print("인스턴스화 거부:", e)

print("CardPayment is PaymentMethod:", isinstance(card, PaymentMethod))
