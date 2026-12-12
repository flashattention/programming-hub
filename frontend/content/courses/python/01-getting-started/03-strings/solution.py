# 정답: 고객 입력 정리와 정산 한 줄 만들기

raw_email = "  Kim.Minji@Example.COM \n"
order_code = "ORD-2026-000417"
phone = "010-1234-5678"
tags_text = "키보드, 무선 ,기계식"
name = "김민지"
total = 1234500
point_rate = 0.153

# 1. 메서드는 새 문자열을 돌려주므로 이어서 호출(체이닝)할 수 있습니다.
email = raw_email.strip().lower()

# 2. split 의 결과는 리스트. [0] 과 [1] 로 꺼냅니다.
email_parts = email.split("@")
user_id = email_parts[0]
domain = email_parts[1]

# 3. 슬라이싱으로 자른 것은 아직 문자열이므로 int() 로 변환합니다.
year = int(order_code[4:8])
sequence = int(order_code[-6:])

# 4. :06 은 폭 6칸에 빈자리를 0 으로 채웁니다.
next_code = f"ORD-{year}-{sequence + 1:06}"

# 5. 세 조각으로 나눠 가운데만 바꿔 다시 잇습니다.
phone_parts = phone.split("-")
masked = f"{phone_parts[0]}-{'*' * len(phone_parts[1])}-{phone_parts[2]}"

# 6. 공백 제거 → 쉼표로 쪼개기 → " #" 로 잇기 → 맨 앞에 "#"
tags = tags_text.replace(" ", "").split(",")
hashtags = "#" + " #".join(tags)

# 7. 서식은 표시만 바꿉니다. total 과 point_rate 값 자체는 그대로입니다.
line = f"{name:<5}|{total:>12,}원|{point_rate:.1%}"

# 8. 글자 수(len(name) == 3)와 바이트 수는 다릅니다. 한글은 UTF-8 에서 3바이트입니다.
name_bytes = len(name.encode("utf-8"))

print("이메일:", repr(email))
print("아이디:", user_id, "/ 도메인:", domain)
print("연도:", year, "/ 일련번호:", sequence)
print("다음 주문 번호:", next_code)
print("전화번호:", masked)
print("해시태그:", hashtags)
print("정산:", line)
print("이름 바이트 수:", name_bytes)

# ---- 자가 채점 (이 아래는 수정하지 마세요)
assert email == "kim.minji@example.com", "email: strip() 으로 양 끝을 정리하고 lower() 로 소문자로 바꾸세요. 결과를 변수에 받아야 합니다"
assert user_id == "kim.minji" and domain == "example.com", 'user_id/domain: email.split("@") 의 [0] 과 [1] 을 쓰세요'
assert type(year) is int and year == 2026, "year: order_code[4:8] 을 잘라 int() 로 변환하세요"
assert type(sequence) is int and sequence == 417, "sequence: order_code[-6:] 을 잘라 int() 로 변환하세요"
assert next_code == "ORD-2026-000418", 'next_code: f"ORD-{year}-{sequence + 1:06}" 형태로 만드세요'
assert masked == "010-****-5678", 'masked: phone.split("-") 로 세 조각을 얻어 가운데만 "****" 로 바꿔 다시 이으세요'
assert hashtags == "#키보드 #무선 #기계식", 'hashtags: replace(" ", "") → split(",") → " #".join(…) → 맨 앞에 "#" 순서로 만드세요'
assert line == "김민지  |   1,234,500원|15.3%", 'line: f"{name:<5}|{total:>12,}원|{point_rate:.1%}" 의 각 서식을 확인하세요'
assert name_bytes == 9, 'name_bytes: len(name) 이 아니라 len(name.encode("utf-8")) 입니다'
print("✅ 모든 테스트 통과!")
