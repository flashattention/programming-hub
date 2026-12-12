# Counter 와 defaultdict: 손으로 쓰던 패턴과 비교
from collections import Counter, defaultdict

events = [
    ("kim", "view", 120),
    ("kim", "view", 80),
    ("lee", "cart", 200),
    ("kim", "cart", 150),
    ("lee", "view", 90),
    ("lee", "buy", 300),
]

print("== 세기: 손으로 쓴 버전 vs Counter ==")
manual = {}
for _, action, _ in events:
    manual[action] = manual.get(action, 0) + 1
counts = Counter(action for _, action, _ in events)
print("손으로  :", manual)
print("Counter :", counts)
print("같은가  :", manual == counts)  # Counter 는 딕셔너리의 한 종류

print()
print("== Counter 만의 기능 ==")
print("most_common(2):", counts.most_common(2))
print("없는 키 조회  :", counts["refund"], "/ 키가 생겼는가:", "refund" in counts)
print("전체 개수     :", counts.total())
print("가장 흔한 것  :", counts.most_common(1)[0][0])

print()
print("== 누적과 산술 ==")
counts.update(["view", "buy"])  # 데이터가 더 들어옴
print("update 후:", counts)
yesterday = Counter(view=10, cart=3, buy=1)
today = Counter(view=7, cart=5)
print("합계(+):", yesterday + today)
print("차이(-):", yesterday - today, "← 0 이하가 된 항목은 사라집니다")

print()
print("== 문자열은 글자 단위, 단어는 split 후 ==")
print(Counter("banana").most_common())
print(Counter("배송 지연 환불 배송 문의 배송".split()).most_common(2))

print()
print("== 묶기: 손으로 쓴 버전 vs defaultdict ==")
manual_groups = {}
for user, _, ms in events:
    manual_groups.setdefault(user, []).append(ms)
ms_by_user = defaultdict(list)
for user, _, ms in events:
    ms_by_user[user].append(ms)  # 없는 키면 빈 리스트가 자동으로 만들어집니다
print("손으로      :", manual_groups)
print("defaultdict :", dict(ms_by_user))

print()
print("== defaultdict(int): 키별 합계 ==")
total_ms = defaultdict(int)
for user, _, ms in events:
    total_ms[user] += ms  # 없는 키는 0 에서 시작
print(dict(total_ms))

print()
print("== defaultdict(set): 키별 고유 항목 ==")
actions_by_user = defaultdict(set)
for user, action, _ in events:
    actions_by_user[user].add(action)
for user, actions in actions_by_user.items():
    print(f"  {user}: {sorted(actions)}")

print()
print("== 함정: 대괄호로 조회만 해도 키가 생깁니다 ==")
print("조회 전 키:", list(ms_by_user))
if ms_by_user["park"]:  # 검사하려던 것뿐인데…
    pass
print("조회 후 키:", list(ms_by_user), "← park 이 빈 리스트로 생겼습니다")
print("in 과 get 은 키를 만들지 않습니다:", "choi" in ms_by_user, ms_by_user.get("choi"), list(ms_by_user))

print()
print("== 밖으로 내보낼 때는 dict() 로 ==")
plain = dict(total_ms)
try:
    plain["park"]
except KeyError as error:
    print("보통 딕셔너리는 없는 키에 KeyError:", error)
