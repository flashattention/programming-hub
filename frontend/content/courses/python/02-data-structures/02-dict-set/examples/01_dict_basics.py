# 딕셔너리 기본: 조회, 수정, 순회, 키의 조건

prices = {"키보드": 59000, "마우스": 25000, "모니터": 289000}
print("처음:", prices)

print()
print("== 조회 / 추가 / 수정 / 삭제 ==")
print("prices['키보드'] =", prices["키보드"])
prices["케이블"] = 4500  # 없는 키 → 추가
prices["마우스"] = 23000  # 있는 키 → 수정
del prices["모니터"]
print("변경 후:", prices, "/ 쌍의 개수:", len(prices))
print("'모니터' in prices:", "모니터" in prices)  # in 은 키를 검사
print("23000 in prices:", 23000 in prices)  # 값은 검사하지 않습니다
print("23000 in prices.values():", 23000 in prices.values())

print()
print("== 없는 키: [] 는 KeyError, get 은 기본값 ==")
print("get('태블릿')    =", prices.get("태블릿"))
print("get('태블릿', 0) =", prices.get("태블릿", 0))
try:
    prices["태블릿"]
except KeyError as error:
    print("prices['태블릿'] → KeyError:", error)

print()
print("== get 으로 견적 내기: 가격표에 없는 상품은 0원 ==")
wanted = ["키보드", "태블릿", "마우스"]
quote = 0
for name in wanted:
    quote += prices.get(name, 0)
print("견적 합계:", quote)

print()
print("== 순회: 넣은 순서대로 나옵니다 ==")
for name in prices:
    print("  키:", name)
for name, price in prices.items():
    print(f"  {name}: {price:,}원")
print("값의 합계:", sum(prices.values()))

print()
print("== pop: 꺼내며 삭제 ==")
removed = prices.pop("케이블")
print("pop('케이블') =", removed, "/ 남은 것:", prices)
print("pop('없는 키', None) =", prices.pop("없는 키", None))

print()
print("== 키는 해시 가능(불변)해야 합니다 ==")
stock = {("서울", "키보드"): 12, ("부산", "키보드"): 3}  # 튜플 키
print("서울 키보드 재고:", stock[("서울", "키보드")])
try:
    bad = {["서울", "키보드"]: 12}
except TypeError as error:
    print("리스트 키 → TypeError:", error)
print("hash('키보드') 는 정수:", type(hash("키보드")))

print()
print("== 순회 중 크기 변경은 RuntimeError ==")
flags = {"a": 1, "b": 0, "c": 0}
try:
    for key in flags:
        if flags[key] == 0:
            del flags[key]
except RuntimeError as error:
    print("RuntimeError:", error)
flags = {"a": 1, "b": 0, "c": 0}
for key in list(flags):  # 키 목록의 복사본을 돕니다
    if flags[key] == 0:
        del flags[key]
print("올바른 결과:", flags)

print()
print("== 병합: 오른쪽이 이깁니다 ==")
defaults = {"theme": "light", "lang": "ko", "page_size": 20}
user_settings = {"theme": "dark"}
print(defaults | user_settings)

print()
print("== 1, 1.0, True 는 같은 키 ==")
print({1: "int", 1.0: "float", True: "bool"})
