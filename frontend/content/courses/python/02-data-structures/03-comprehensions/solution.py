# 정답: 재고 데이터를 컴프리헨션으로 가공하기

import types

INVENTORIES = [
    [
        ("키보드", "전자", 59000, 12),
        ("마우스", "전자", 25000, 0),
        ("노트", "문구", 3000, 40),
        ("모니터", "전자", 289000, 3),
        ("펜", "문구", 1200, 0),
    ],
    [
        ("사과", "식품", 1500, 0),
        ("우유", "식품", 2800, 10),
    ],
]
SIZES = ["S", "M"]
COLORS = ["black", "white", "navy"]
TABLE = [
    ["id", "name", "amount"],
    ["A1", "kim", "59000"],
    ["A2", "lee", "4500"],
    ["A3", "park", "289000"],
]
MORNING = ["A1", "A2"]
AFTERNOON = ["B1"]
DEFAULTS = {"theme": "light", "lang": "ko", "page_size": 20}
OVERRIDES = {"theme": "dark", "page_size": 50}

# ---- [A]
results = []
for inventory in INVENTORIES:
    # 뒤의 if 는 필터: 개수가 줄어듭니다.
    in_stock_names = [name for name, _, _, stock in inventory if stock > 0]
    # {키: 값} 이면 딕셔너리
    price_by_name = {name: price for name, _, price, _ in inventory}
    # {값} 이면 집합: 중복이 사라집니다.
    categories = {category for _, category, _, _ in inventory}
    # sum 에 제너레이터 표현식: 중간 리스트를 만들지 않습니다.
    stock_value = sum(price * stock for _, _, price, stock in inventory)
    # 앞의 if-else 는 값 선택: 개수가 그대로입니다.
    labels = [f"{name}(품절)" if stock == 0 else name for name, _, _, stock in inventory]
    results.append((in_stock_names, price_by_name, categories, stock_value, labels))

# ---- [B]
expensive = (name for name, _, price, _ in INVENTORIES[0] if price >= 50000)
variants = [f"{size}-{color}" for size in SIZES for color in COLORS]

# ---- [C]
header, *rows = TABLE
amounts = [int(row[2]) for row in rows]
first_row, *_, last_row = rows
first_id = first_row[0]
last_id = last_row[0]
all_ids = [*MORNING, *AFTERNOON, "C1"]
settings = {**DEFAULTS, **OVERRIDES}

print("창고별 결과:", results)
print("조합:", variants)
print("머리글:", header, "/ 금액:", amounts, "/ 처음과 끝:", first_id, last_id)
print("전체 id:", all_ids, "/ 설정:", settings)

# ---- 자가 채점 (이 아래는 수정하지 마세요)
r0, r1 = results
assert r0[0] == ["키보드", "노트", "모니터"], "A: in_stock_names 는 수량이 1 이상인 상품명입니다. 뒤에 if stock > 0 을 붙이세요"
assert r0[1] == {"키보드": 59000, "마우스": 25000, "노트": 3000, "모니터": 289000, "펜": 1200}, "A: price_by_name 은 {name: price for …} 형태입니다"
assert r0[2] == {"전자", "문구"} and type(r0[2]) is set, "A: categories 는 {category for …} 형태의 집합입니다"
assert r0[3] == 1695000, "A: stock_value 는 sum(price * stock for …) 입니다"
assert r0[4] == ["키보드", "마우스(품절)", "노트", "모니터", "펜(품절)"], "A: labels 는 모든 상품을 남기되 값을 고릅니다. 앞쪽에 조건 표현식(… if … else …)을 쓰세요"
assert r1 == (["우유"], {"사과": 1500, "우유": 2800}, {"식품"}, 28000, ["사과(품절)", "우유"]), "A: 두 번째 창고의 결과가 다릅니다"

assert isinstance(expensive, types.GeneratorType), "B: expensive 는 제너레이터여야 합니다. 대괄호가 아니라 소괄호를 쓰세요"
assert list(expensive) == ["키보드", "모니터"], "B: expensive 는 INVENTORIES[0] 에서 단가 50000 이상인 상품명을 내놓아야 합니다"
assert list(expensive) == [], "B: 제너레이터는 한 번 다 꺼내면 비어 있어야 합니다"
assert variants == ["S-black", "S-white", "S-navy", "M-black", "M-white", "M-navy"], "B: variants 는 [f\"{size}-{color}\" for size in SIZES for color in COLORS] 입니다 (SIZES 가 바깥)"

assert header == ["id", "name", "amount"] and rows == TABLE[1:], "C: header, *rows = TABLE 로 나누세요"
assert amounts == [59000, 4500, 289000], "C: amounts 는 [int(row[2]) for row in rows] 입니다"
assert (first_id, last_id) == ("A1", "A3"), "C: first_row, *_, last_row = rows 로 나눈 뒤 각 줄의 [0] 을 꺼내세요"
assert all_ids == ["A1", "A2", "B1", "C1"], 'C: all_ids 는 [*MORNING, *AFTERNOON, "C1"] 입니다'
assert settings == {"theme": "dark", "lang": "ko", "page_size": 50}, "C: settings 는 {**DEFAULTS, **OVERRIDES} 입니다 (뒤쪽이 이깁니다)"
assert DEFAULTS == {"theme": "light", "lang": "ko", "page_size": 20} and settings is not DEFAULTS, "C: DEFAULTS 원본이 바뀌었습니다. update() 대신 새 딕셔너리를 만드세요"
print("✅ 모든 테스트 통과!")
