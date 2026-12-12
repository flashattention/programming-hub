# sorted, list.sort, key
from operator import itemgetter

print("== sorted 는 새 리스트, sort 는 제자리 ==")
amounts = [59000, 4500, 289000]
ordered = sorted(amounts)
print("sorted 결과:", ordered, "/ 원본:", amounts)
returned = amounts.sort()
print("sort() 가 돌려준 값:", returned, "/ 원본:", amounts)
print("내림차순:", sorted(amounts, reverse=True))

print()
print("== sorted 는 어떤 묶음이든 받습니다 ==")
print("튜플:", sorted((3, 1, 2)))
print("집합:", sorted({"lee", "kim", "park"}))
print("딕셔너리(키):", sorted({"b": 2, "a": 1}))
print("문자열(글자):", sorted("python"))

print()
print("== 문자열 비교는 코드 포인트 순서 ==")
names = ["banana", "Apple", "cherry", "fig"]
print("기본:", sorted(names + ["apple", "Banana"]))  # 대문자가 모두 앞으로
print("숫자 문자열:", sorted(["10", "9", "100"]))  # 글자 단위 비교

print()
print("== key: 각 항목에 적용할 함수 (괄호 없이 함수 자체를 넘깁니다) ==")
print("key=str.lower:", sorted(names + ["apple", "Banana"], key=str.lower))
print("key=len      :", sorted(names, key=len))
print("key=int      :", sorted(["10", "9", "100"], key=int))
print("key=abs      :", sorted([-30, 10, -5, 20], key=abs))

print()
print("== 레코드 정렬: itemgetter ==")
orders = [
    ("A1", "kim", "서울", 59000),
    ("A2", "lee", "부산", 4500),
    ("A3", "park", "서울", 289000),
    ("A4", "choi", "대구", 120000),
]
get_amount = itemgetter(3)
print("itemgetter(3) 이 하는 일:", get_amount(orders[0]))  # orders[0][3]

print("금액 오름차순:")
for order in sorted(orders, key=itemgetter(3)):
    print("  ", order)
print("금액 내림차순:")
for order in sorted(orders, key=itemgetter(3), reverse=True):
    print("  ", order)
print("(지역, 고객) 순:")
for order in sorted(orders, key=itemgetter(2, 1)):
    print("  ", order)

print()
print("== 딕셔너리 레코드는 키 이름으로 ==")
records = [{"id": "A1", "amount": 59000}, {"id": "A2", "amount": 4500}]
print(sorted(records, key=itemgetter("amount")))

print()
print("== 집계 딕셔너리를 값 기준으로 정렬 ==")
spend = {"kim": 71000, "lee": 29500, "park": 289000}
ranking = sorted(spend.items(), key=itemgetter(1), reverse=True)  # (고객, 금액) 쌍을 금액으로
print(ranking)
print("key=spend.get 으로 키만 정렬:", sorted(spend, key=spend.get, reverse=True))

print()
print("== 상위 N개 = 정렬 + 슬라이스 ==")
top2 = sorted(orders, key=itemgetter(3), reverse=True)[:2]
print([order_id for order_id, *_ in top2])

print()
print("== 비교할 수 없는 타입이 섞이면 TypeError ==")
try:
    sorted([3, "10", 2])
except TypeError as error:
    print("TypeError:", error)
