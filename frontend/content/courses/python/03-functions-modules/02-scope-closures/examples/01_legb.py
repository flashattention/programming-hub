# LEGB: 이름을 찾는 순서와 UnboundLocalError, nonlocal
rate = 10  # G: 모듈 최상위


def make_report():
    title = "일일 매출"  # 안쪽 함수 line 에게는 E(Enclosing)

    def line(amount):
        discounted = amount * (100 - rate) // 100  # amount, discounted: L / rate: G
        return f"{title}: {discounted:,}원"  # title: E

    return line(59000)


print("== LEGB ==")
report = make_report()
print(" ", report, "/ 길이(len 은 B):", len(report))

print()
print("== 함수 안의 변수는 밖에서 보이지 않습니다 ==")
try:
    print(title)  # noqa: F821
except NameError as error:
    print("  NameError:", error)

print()
print("== for 는 스코프를 만들지 않습니다 ==")
for order_id in ["A1", "A2", "A3"]:
    pass
print("  반복이 끝난 뒤의 order_id:", order_id)

print()
print("== 내장 이름 가리기 ==")
list = ["A1", "A2"]  # 전역 list 가 내장 list 를 가립니다
try:
    list(range(3))
except TypeError as error:
    print("  TypeError:", error)
del list  # 전역 이름을 지우면 다시 내장 list 가 보입니다
print("  del 뒤 list(range(3)):", list(range(3)))

print()
print("== 읽기만 하면 바깥에서 찾고, 대입하면 지역 ==")
last = 0


def peek():
    return f"마지막 번호는 {last}"  # 읽기만 → 전역 last


def next_order_id_buggy():
    last += 1  # 대입이 있으므로 last 는 지역 변수 → 값이 없는데 읽으려 함
    return f"ORD-{last:04d}"


print(" ", peek())
try:
    next_order_id_buggy()
except UnboundLocalError as error:
    print("  UnboundLocalError:", error)

print()
print("== global (가능하면 피합니다) ==")


def next_order_id_global():
    global last
    last += 1
    return f"ORD-{last:04d}"


print(" ", next_order_id_global(), next_order_id_global(), "/ 전역 last =", last)

print()
print("== nonlocal: 상태를 함수 안에 가두기 ==")


def make_order_counter(prefix):
    last = 0  # 이 last 는 make_order_counter 호출마다 새로 생깁니다

    def next_order_id():
        nonlocal last
        last += 1
        return f"{prefix}-{last:04d}"

    return next_order_id


web = make_order_counter("WEB")
app = make_order_counter("APP")
print(" ", web(), web(), app(), web(), app())
print("  전역 last 는 그대로:", last)

print()
print("== 객체 안을 고치는 것은 대입이 아닙니다 (nonlocal 불필요) ==")


def make_tally():
    counts = {}

    def record(status):
        counts[status] = counts.get(status, 0) + 1  # counts 이름에 대입하지 않음
        return counts

    return record


record = make_tally()
for status in ["paid", "paid", "refunded"]:
    result = record(status)
print(" ", result)
