# 딕셔너리·집합 컴프리헨션과 제너레이터 표현식
import sys

inventory = [
    ("키보드", "전자", 59000, 12),
    ("마우스", "전자", 25000, 0),
    ("노트", "문구", 3000, 40),
    ("모니터", "전자", 289000, 3),
]

print("== 딕셔너리 컴프리헨션: {키: 값 for …} ==")
price_by_name = {name: price for name, _, price, _ in inventory}
print(price_by_name)
on_sale = {name: price * 9 // 10 for name, price in price_by_name.items() if price >= 10000}
print("1만 원 이상 10% 할인:", on_sale)

print()
print("== 조회용 색인 ==")
orders = [{"id": "A1", "customer": "kim"}, {"id": "A2", "customer": "lee"}]
order_by_id = {order["id"]: order for order in orders}
print("A2 의 고객:", order_by_id["A2"]["customer"])

print()
print("== 같은 키가 여러 번 나오면 마지막 값만 남습니다 ==")
visits = [("kim", "월"), ("lee", "화"), ("kim", "수")]
last_visit = {name: day for name, day in visits}
print(last_visit, "← kim 의 '월' 은 덮어써졌습니다")

print()
print("== 집합 컴프리헨션: {값 for …} ==")
categories = {category for _, category, _, _ in inventory}
print(sorted(categories))
first_letters = {name[0] for name in price_by_name}
print(sorted(first_letters))

print()
print("== 제너레이터 표현식: 소괄호 ==")
gen = (price * stock for _, _, price, stock in inventory)
print("타입:", type(gen).__name__)
print("아직 계산하지 않은 상태:", gen)
print("sum 이 하나씩 꺼내 더함:", sum(gen))
print("다시 sum 하면:", sum(gen), "← 이미 다 꺼내서 비어 있습니다")

print()
print("== 소비하는 함수에 바로 넘기기 (괄호를 겹쳐 쓰지 않습니다) ==")
print("재고 금액 합계:", sum(price * stock for _, _, price, stock in inventory))
print("최고가:", max(price for _, _, price, _ in inventory))
print("품절이 하나라도 있는가:", any(stock == 0 for _, _, _, stock in inventory))
print("이름 잇기:", ", ".join(name for name, _, _, _ in inventory))

print()
print("== 메모리: 리스트는 전부 담고, 제너레이터는 방법만 기억 ==")
n = 1_000_000
as_list = [i * i for i in range(n)]
as_gen = (i * i for i in range(n))
print(f"리스트 객체 크기    : {sys.getsizeof(as_list):>12,} 바이트")
print(f"제너레이터 객체 크기: {sys.getsizeof(as_gen):>12,} 바이트")
print("합계는 같습니다:", sum(as_list) == sum(as_gen))

print()
print("== 지연 평가: 필요한 만큼만 계산 ==")
checked = []
found = any(checked.append(n) or n * n > 50 for n in range(1, 1_000_000))  # 확인 과정을 기록
print("제곱이 50 을 넘는 수가 있는가:", found, "/ 실제로 확인한 수:", checked)

print()
print("== 제너레이터에는 len 도 인덱싱도 없습니다 ==")
gen = (price for price in [1, 2, 3])
try:
    len(gen)
except TypeError as error:
    print("TypeError:", error)
print("튜플이 필요하면 tuple(…):", tuple(price * 2 for price in [1, 2, 3]))
