# 클로저: 바깥 변수를 기억하는 함수, 그리고 늦은 바인딩 함정
def make_discount(rate):
    """rate(%) 할인을 적용하는 함수를 만들어 돌려준다."""

    def apply(price):
        return price * (100 - rate) // 100

    return apply


print("== 설정이 들어간 함수 찍어 내기 ==")
welcome10 = make_discount(10)
vip25 = make_discount(25)
for price in [20000, 59000]:
    print(f"  {price:,}원 → WELCOME10 {welcome10(price):,}원 / VIP25 {vip25(price):,}원")

print()
print("== 클로저가 기억하는 것 ==")
print("  함수 이름 :", welcome10.__name__)
print("  자유 변수 :", welcome10.__code__.co_freevars)
print("  기억한 값 :", [cell.cell_contents for cell in welcome10.__closure__], "/", [c.cell_contents for c in vip25.__closure__])

print()
print("== 함수는 값: 리스트에 담아 순서대로 적용 ==")
pipeline = [make_discount(10), make_discount(5)]  # 10% 할인 뒤 5% 추가 할인
price = 100000
for step in pipeline:
    price = step(price)
print("  100,000원 → 연속 할인 →", f"{price:,}원")

print()
print("== 늦은 바인딩 함정 ==")
rates = [10, 20, 30]
buggy = []
for rate in rates:

    def apply(price):
        return price * (100 - rate) // 100  # rate 는 '호출할 때' 읽습니다

    buggy.append(apply)
print("  기대: [9000, 8000, 7000]")
print("  버그:", [d(10000) for d in buggy], "← 모두 마지막 rate(30)를 봅니다")

lambdas = [lambda p: p * (100 - rate) // 100 for rate in rates]
print("  lambda 도 같음:", [d(10000) for d in lambdas])

print()
print("== 고치는 방법 ==")
fixed_factory = [make_discount(rate) for rate in rates]  # 호출마다 새 지역 변수
print("  팩토리 함수   :", [d(10000) for d in fixed_factory])
fixed_default = [lambda p, rate=rate: p * (100 - rate) // 100 for rate in rates]  # 기본값은 def 시점에 평가
print("  기본값 관용구 :", [d(10000) for d in fixed_default])
print("  (단점) 기본값은 덮어쓸 수 있음:", fixed_default[0](10000, rate=99))

print()
print("== 상태를 가진 클로저: 고객별 요청 제한 ==")


def make_rate_limiter(limit):
    used = {}

    def allow(user):
        used[user] = used.get(user, 0) + 1
        return used[user] <= limit

    return allow


allow = make_rate_limiter(2)
for user in ["kim", "kim", "lee", "kim", "lee", "lee"]:
    print(f"  {user}: {'허용' if allow(user) else '거절'}")
