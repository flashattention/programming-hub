# 실습: 고객 입력 정리와 정산 한 줄 만들기
#
# 고객센터 화면에 들어온 지저분한 문자열을 정리합니다.
# 아래 TODO 의 None 을 알맞은 식으로 바꾸세요. 결과 문자열을 직접 써넣지 말고
# 입력 변수에 인덱싱·슬라이싱·메서드·f-string 을 적용해 만듭니다.
#
#   1. email       raw_email 의 앞뒤 공백·줄바꿈을 없애고 모두 소문자로
#   2. user_id     email 에서 @ 앞부분
#      domain      email 에서 @ 뒷부분
#   3. year        order_code 의 연도 → int (2026)
#      sequence    order_code 의 마지막 6자리 일련번호 → int (417)
#   4. next_code   일련번호를 1 올린 다음 주문 번호 → "ORD-2026-000418"
#                  (연도와 일련번호를 f-string 에 넣고, 일련번호는 6자리 0 채우기)
#   5. masked      phone 의 가운데 4자리를 * 로 가린 문자열 → "010-****-5678"
#   6. hashtags    tags_text 를 "#키보드 #무선 #기계식" 형태로
#                  (힌트: 공백을 모두 없앤 뒤 "," 로 쪼개고, " #" 로 이은 다음 맨 앞에 "#")
#   7. line        정산 한 줄: 이름은 폭 5칸 왼쪽 정렬, 금액은 폭 12칸 오른쪽 정렬 + 천 단위 쉼표,
#                  적립률은 소수 첫째 자리 백분율. 칸 사이는 "|" 로 구분
#                  → "김민지  |   1,234,500원|15.3%"
#   8. name_bytes  name 을 UTF-8 로 저장할 때의 바이트 수

raw_email = "  Kim.Minji@Example.COM \n"
order_code = "ORD-2026-000417"
phone = "010-1234-5678"
tags_text = "키보드, 무선 ,기계식"
name = "김민지"
total = 1234500
point_rate = 0.153

# TODO 1
email = None

# TODO 2
user_id = None
domain = None

# TODO 3
year = None
sequence = None

# TODO 4
next_code = None

# TODO 5
masked = None

# TODO 6
hashtags = None

# TODO 7
line = None

# TODO 8
name_bytes = None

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
