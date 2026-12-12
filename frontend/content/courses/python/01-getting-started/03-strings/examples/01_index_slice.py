# 인덱싱과 슬라이싱

code = "ORD-2026-000417"
print("주문 번호:", code, "/ 길이:", len(code))

print()
print("== 인덱싱: 한 글자 꺼내기 ==")
print("code[0]  =", code[0])  # 첫 글자 (인덱스는 0부터)
print("code[3]  =", code[3])
print("code[-1] =", code[-1])  # 마지막 글자
print("code[-2] =", code[-2])

print()
print("== 슬라이싱: [시작:끝] — 끝은 포함하지 않습니다 ==")
print("code[0:3]  =", code[0:3])  # 인덱스 0, 1, 2
print("code[4:8]  =", code[4:8])  # 연도
print("code[:3]   =", code[:3])  # 시작 생략 = 처음부터
print("code[9:]   =", code[9:])  # 끝 생략 = 끝까지
print("code[-6:]  =", code[-6:])  # 뒤의 6글자
print("code[:-7]  =", code[:-7])  # 뒤의 7글자를 뺀 나머지

print()
print("== 길이는 항상 (끝 - 시작) 이고, 둘로 나누면 빈틈없이 이어집니다 ==")
print("len(code[4:8]) =", len(code[4:8]))
print("code[:3] + code[3:] == code ?", code[:3] + code[3:] == code)

print()
print("== 간격(step) ==")
print("code[::2]  =", code[::2])  # 한 글자씩 건너뛰기
print("code[::-1] =", code[::-1])  # 뒤집기

print()
print("== 범위를 벗어나면? ==")
print("code[100:] =", repr(code[100:]))  # 슬라이싱은 오류 없이 빈 문자열
print("code[:100] =", code[:100])  # 가능한 만큼만
# print(code[100])  # 인덱싱은 IndexError — 주석을 풀어 확인해 보세요

print()
print("== 문자열은 불변: 새 문자열을 만들어 이름을 다시 붙입니다 ==")
# code[0] = "X"  # TypeError — 주석을 풀어 확인해 보세요
new_code = "RET" + code[3:]  # 반품 번호로 바꾸기
print("원본:", code)  # 원본은 그대로
print("새 문자열:", new_code)

print()
print("== 잘라 낸 조각을 숫자로 ==")
year = int(code[4:8])
sequence = int(code[-6:])  # 앞의 0 은 int 변환 때 사라집니다
print("연도:", year, "/ 일련번호:", sequence, "/ 다음 번호:", sequence + 1)
