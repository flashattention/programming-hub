# lambda, functools.partial, 디스패치 테이블
from functools import Placeholder, partial
from operator import itemgetter

orders = [
    {"id": "A1", "customer": "kim", "amount": 59000, "status": "paid"},
    {"id": "A2", "customer": "lee", "amount": 4500, "status": "refunded"},
    {"id": "A3", "customer": "park", "amount": 289000, "status": "paid"},
    {"id": "A4", "customer": "choi", "amount": 12000, "status": "cancelled"},
]

print("== lambda: key= 에 잠깐 넘기는 짧은 함수 ==")
by_amount = sorted(orders, key=lambda order: order["amount"], reverse=True)
print("  금액 내림차순:", [o["id"] for o in by_amount])
by_amount2 = sorted(orders, key=itemgetter("amount"), reverse=True)
print("  itemgetter 로도 같음:", [o["id"] for o in by_amount2])
by_status_then_amount = sorted(orders, key=lambda o: (o["status"], -o["amount"]))
print("  상태, 금액 내림차순:", [(o["status"], o["id"]) for o in by_status_then_amount])

print()
print("== lambda 는 이름이 <lambda> 라 오류 추적이 불편합니다 ==")
discount = lambda p: p * 90 // 100  # noqa: E731 — 이렇게 쓰지 말라는 예시입니다


def discount10(price):
    return price * 90 // 100


print("  lambda 이름:", discount.__name__, "/ def 이름:", discount10.__name__)

print()
print("== partial: 인자 일부를 미리 채운 함수 ==")


def shipping_fee(total, *, region="domestic", member=False):
    threshold = 30000 if member else 50000
    fee = 0 if total >= threshold else 3000
    return fee + (3000 if region == "jeju" else 0)


jeju_fee = partial(shipping_fee, region="jeju")
print("  jeju_fee(42000)              =", jeju_fee(42000))
print("  jeju_fee(42000, member=True) =", jeju_fee(42000, member=True))
print("  고정된 내용:", jeju_fee.func.__name__, jeju_fee.args, jeju_fee.keywords)

round_thousand = partial(round, ndigits=-3)  # round(value, ndigits=-3): 천 원 단위 반올림
print("  천 원 단위 반올림:", [round_thousand(o["amount"]) for o in orders], "← 4500 은 짝수 쪽 4000 으로(round 의 규칙)")

print()
print("== 3.14: Placeholder 로 중간 위치 인자 비워 두기 ==")


def price_line(name, amount, currency):
    return f"{name}: {amount:,}{currency}"


in_won = partial(price_line, Placeholder, Placeholder, "원")  # 세 번째 위치 인자만 고정
print(" ", in_won("키보드", 39000))
comma = partial(format, Placeholder, ",")  # format 은 위치 전용이라 키워드로는 고정할 수 없습니다
print("  천 단위 구분:", [comma(o["amount"]) for o in orders])

print()
print("== 디스패치 테이블: if/elif 대신 함수 딕셔너리 ==")


def handle_paid(order):
    return f"{order['id']} 출고 지시"


def handle_refunded(order):
    return f"{order['id']} 환불 {order['amount']:,}원 처리"


def handle_cancelled(order):
    return f"{order['id']} 재고 복구"


HANDLERS = {
    "paid": handle_paid,
    "refunded": handle_refunded,
    "cancelled": handle_cancelled,
}


def on_event(order):
    handler = HANDLERS.get(order["status"])
    if handler is None:
        raise ValueError(f"모르는 상태: {order['status']}")
    return handler(order)


for order in orders:
    print(" ", on_event(order))
try:
    on_event({"id": "A9", "status": "shipped"})
except ValueError as error:
    print("  ValueError:", error)
