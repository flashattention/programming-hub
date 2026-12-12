"""예제 2: 인스턴스 속성 vs 클래스 속성, 가변 클래스 속성 함정"""

class Order:
    currency = "KRW"       # 클래스 속성 (공유)
    count = 0              # 클래스 속성 (공유 카운터)

    def __init__(self, order_id: str):
        self.order_id = order_id   # 인스턴스 속성
        Order.count += 1

a = Order("HB-8001")
b = Order("HB-8002")
print("count:", Order.count)
print("currency via a:", a.currency, "via class:", Order.currency)

a.currency = "USD"     # a 에 인스턴스 속성이 새로 생김
print("a:", a.currency, "b:", b.currency, "class:", Order.currency)


class BadOrder:
    items = []             # 모든 인스턴스가 공유하는 가변 리스트

x = BadOrder()
y = BadOrder()
x.items.append("P-100")
print("y.items 도 오염:", y.items)


class GoodOrder:
    def __init__(self):
        self.items = []    # 인스턴스마다 새 리스트

p = GoodOrder()
q = GoodOrder()
p.items.append("P-100")
print("q.items 는 독립:", q.items)
