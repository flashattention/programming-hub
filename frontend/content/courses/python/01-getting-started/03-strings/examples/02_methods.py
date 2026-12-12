# 문자열 메서드: 지저분한 고객 입력 정리하기

raw_email = "  Kim.Minji@Example.COM \n"
print("원본:", repr(raw_email))  # repr 은 공백과 \n 까지 보여 줍니다

print()
print("== 메서드는 새 문자열을 돌려줍니다 ==")
raw_email.strip()  # 결과를 받지 않았으므로 아무 효과가 없습니다
print("받지 않으면:", repr(raw_email))
email = raw_email.strip().lower()  # 체이닝: strip 한 결과에 lower
print("받으면:", repr(email))

print()
print("== 쪼개기와 꺼내기 ==")
parts = email.split("@")
print("split('@') =", parts)
user_id = parts[0]
domain = parts[1]
print("아이디:", user_id, "/ 도메인:", domain)
print("회사 메일인가?", email.endswith("@example.com"))
print("'@' 의 위치:", email.find("@"), "/ 없는 글자의 위치:", email.find("#"))

print()
print("== split() 과 split(' ') 의 차이 ==")
address = "서울  마포구   월드컵로"
print("split()    =", address.split())  # 연속 공백을 하나로
print("split(' ') =", address.split(" "))  # 공백 한 칸마다 → 빈 문자열이 생김

print()
print("== 잇기: 구분자.join(목록) ==")
print("-".join(["2026", "12", "01"]))
print(" ".join(address.split()))  # 공백 정리의 관용 표현

print()
print("== 치환과 마스킹 ==")
phone = "010-1234-5678"
print("하이픈 제거:", phone.replace("-", ""))
p = phone.split("-")
print("가운데 가리기:", p[0] + "-" + "*" * len(p[1]) + "-" + p[2])

print()
print("== 접두어 제거: strip 이 아니라 removeprefix ==")
sku = "SKU-KUS-001"
print("strip('SKU-')        =", sku.strip("SKU-"))  # S, K, U, - 를 양 끝에서 '모두' 제거 → 의도와 다름
print("removeprefix('SKU-') =", sku.removeprefix("SKU-"))

print()
print("== 검사 ==")
print("'417'.isdigit() =", "417".isdigit())
print("'-3'.isdigit()  =", "-3".isdigit())  # 부호는 숫자 문자가 아닙니다
print("'환불' in 문의   =", "환불" in "주문 취소하고 환불 받고 싶어요")
print("'banana'.count('a') =", "banana".count("a"))
