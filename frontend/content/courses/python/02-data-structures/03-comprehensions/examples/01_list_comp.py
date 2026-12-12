# 리스트 컴프리헨션: for 문과 나란히 비교

prices = [36000, 12000, 58000, 9000, 74000]

print("== 1) 변환: 부가세 포함 가격 ==")
loop_result = []
for price in prices:
    loop_result.append(price * 11 // 10)
comp_result = [price * 11 // 10 for price in prices]
print("for 문       :", loop_result)
print("컴프리헨션   :", comp_result)
print("결과가 같은가:", loop_result == comp_result)

print()
print("== 2) 필터: 3만 원 이상만 ==")
print([price for price in prices if price >= 30000])

print()
print("== 3) 필터 + 변환 ==")
print([price * 11 // 10 for price in prices if price >= 30000])

print()
print("== 4) if 의 위치: 뒤는 필터, 앞은 값 선택 ==")
filtered = [price for price in prices if price >= 30000]
labeled = ["대형" if price >= 30000 else "일반" for price in prices]
print("뒤의 if (개수가 줄어듦):", len(filtered), filtered)
print("앞의 if-else (개수 유지):", len(labeled), labeled)

print()
print("== 5) 튜플 레코드에서 필드 뽑기 ==")
inventory = [
    ("키보드", "전자", 59000, 12),
    ("마우스", "전자", 25000, 0),
    ("노트", "문구", 3000, 40),
    ("모니터", "전자", 289000, 3),
]
in_stock_names = [name for name, category, price, stock in inventory if stock > 0]
print("재고 있는 상품:", in_stock_names)
labels = [f"{name}(품절)" if stock == 0 else name for name, _, _, stock in inventory]
print("표시용 이름:", labels)

print()
print("== 6) 문자열 정리 ==")
raw_tags = ["  키보드", "무선 ", "", " 기계식 ", "  "]
tags = [tag.strip() for tag in raw_tags if tag.strip()]  # 공백뿐인 항목은 버리고 정리
print(tags)

print()
print("== 7) 중첩 for: 바깥 for 가 먼저 ==")
sizes = ["S", "M"]
colors = ["black", "white", "navy"]
variants = [f"{size}-{color}" for size in sizes for color in colors]
print(variants)

print()
print("== 8) 리스트의 리스트를 한 겹으로 펴기 ==")
pages = [["A1", "A2"], ["B1"], [], ["C1", "C2", "C3"]]
flat = [order_id for page in pages for order_id in page]
print(flat)

print()
print("== 9) 컴프리헨션의 변수는 바깥으로 새지 않습니다 ==")
price = "바깥의 값"
_ = [price * 2 for price in prices]
print("컴프리헨션 뒤의 price:", price)
for price in prices:
    pass
print("for 문 뒤의 price:", price)  # for 문은 마지막 값을 남깁니다

print()
print("== 10) 긴 컴프리헨션은 여러 줄로 ==")
report = [
    f"{name}: {price * stock:,}원"
    for name, category, price, stock in inventory
    if category == "전자" and stock > 0
]
print(report)
