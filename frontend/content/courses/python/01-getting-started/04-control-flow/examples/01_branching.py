# if / elif / else

FREE_SHIPPING_MIN = 50000

print("== if / else ==")
total = 77000
if total >= FREE_SHIPPING_MIN:
    shipping_fee = 0
    print("무료 배송입니다")
else:
    shipping_fee = 3000
print("배송비:", shipping_fee)  # 들여쓰기가 끝났으므로 조건과 무관하게 항상 실행

print()
print("== elif: 처음 참인 가지 하나만 실행 ==")
for total in [250000, 120000, 77000, 12000]:
    if total >= 200000:
        grade = "VIP"
    elif total >= 100000:
        grade = "GOLD"
    elif total >= 50000:
        grade = "SILVER"
    else:
        grade = "BASIC"
    print(f"{total:>8,}원 → {grade}")

print()
print("== 순서가 틀리면: 넓은 조건이 먼저 걸립니다 ==")
for total in [250000, 120000, 77000, 12000]:
    if total >= 50000:  # 25만 원도 여기서 걸려 버립니다
        grade = "SILVER"
    elif total >= 100000:
        grade = "GOLD"
    elif total >= 200000:
        grade = "VIP"
    else:
        grade = "BASIC"
    print(f"{total:>8,}원 → {grade}")

print()
print("== elif 대신 if 를 여러 번 쓰면: 전부 검사합니다 ==")
total = 250000
if total >= 200000:
    grade = "VIP"
if total >= 100000:
    grade = "GOLD"  # 이것도 참이라 덮어씁니다
if total >= 50000:
    grade = "SILVER"  # 이것도 참이라 또 덮어씁니다
print("250,000원 →", grade)

print()
print("== truthy / falsy 를 조건으로 ==")
for memo in ["문 앞에 놓아 주세요", ""]:
    if memo:
        print("메모:", memo)
    else:
        print("메모 없음")

print()
print("== 조건 표현식 (한 줄 양자택일) ==")
for total in [77000, 12000]:
    fee = 0 if total >= FREE_SHIPPING_MIN else 3000
    print(f"{total:,}원 → 배송비 {fee:,}원")

print()
print("== or 의 함정 ==")
status = "cancelled"
if status == "paid" or "shipped":  # "shipped" 는 비어 있지 않은 문자열 → 항상 참
    print("잘못된 조건: cancelled 인데도 통과했습니다")
if status == "paid" or status == "shipped":
    print("이 줄은 출력되지 않습니다")
else:
    print("올바른 조건: cancelled 는 걸러집니다")
