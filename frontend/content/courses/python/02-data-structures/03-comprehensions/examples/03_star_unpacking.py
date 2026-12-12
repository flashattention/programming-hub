# 별표 언패킹: 나머지 받기와 풀어 넣기

table = [
    ["id", "name", "amount"],
    ["A1", "kim", "59000"],
    ["A2", "lee", "4500"],
    ["A3", "park", "289000"],
]

print("== 나머지 받기 ==")
header, *rows = table
print("header:", header)
print("rows  :", rows)

first, *middle, last = rows
print("first:", first, "/ middle:", middle, "/ last:", last)

only_first, *_ = rows  # 나머지는 쓰지 않음
print("첫 행만:", only_first)

print()
print("== 받을 것이 없으면 빈 리스트 ==")
head, *tail = ["혼자"]
print("head:", head, "/ tail:", tail)

print()
print("== 언패킹 + 컴프리헨션: 표를 딕셔너리의 리스트로 ==")
records = [dict(zip(header, row)) for row in rows]
print(records[0])
amounts = [int(row[2]) for row in rows]
print("금액 합계:", sum(amounts))

print()
print("== for 문에서: 길이가 제각각인 레코드 ==")
scores = [("kim", 90, 85, 77), ("lee", 60, 95), ("park", 100)]
for name, *points in scores:
    print(f"  {name}: {len(points)}과목 평균 {sum(points) / len(points):.1f}")

print()
print("== 풀어 넣기: 리스트 ==")
morning = ["A1", "A2"]
afternoon = ["B1"]
all_ids = [*morning, *afternoon, "C1"]
print(all_ids)
print("튜플·집합에도:", (*morning, "끝"), sorted({*morning, *afternoon, "A1"}))

print()
print("== 풀어 넣기: 딕셔너리 (뒤쪽이 이깁니다) ==")
defaults = {"theme": "light", "lang": "ko", "page_size": 20}
overrides = {"theme": "dark"}
settings = {**defaults, **overrides, "debug": True}
print(settings)
print("| 연산자와 같은 결과:", {**defaults, **overrides} == defaults | overrides)

print()
print("== 함수 호출에서 풀기 ==")
print(all_ids)  # 리스트 하나를 출력
print(*all_ids)  # 항목 네 개를 각각의 인자로 → print("A1", "A2", "B1", "C1")
print(*all_ids, sep=" / ")

print()
print("== zip(*…) 으로 행과 열 바꾸기 ==")
ids, names, amount_texts = zip(*rows)  # 세 행을 zip 의 인자 세 개로 풀어 넣음
print("id 열:", ids)
print("이름 열:", names)

print()
print("== 별표 이름은 한 번만 ==")
try:
    exec("a, *b, *c = [1, 2, 3]")  # 문법 오류를 예제 안에서 보여 주려고 exec 를 썼습니다
except SyntaxError as error:
    print("SyntaxError:", error.msg)
