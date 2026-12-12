"""예제 2: 제어 흐름 — 배송 로그를 한 줄씩 읽으며 판단하기

if/elif/else 로 분류하고, for 로 반복하고, while 로 '조건이 될 때까지' 반복합니다.
"""

# 4/13 오전 배송 로그 몇 줄 (터미널 강의에서 grep 으로 보던 그 형식)
log_lines = [
    "2026-04-13 08:10:37 INFO  delivery order=HB-3001 driver=D09 region=인천 status=DELIVERED",
    "2026-04-13 08:20:13 ERROR delivery order=HB-3002 driver=D11 region=부산 status=FAILED reason=수취거부",
    "2026-04-13 08:26:29 INFO  delivery order=HB-3003 driver=D07 region=경기 status=DELIVERED",
    "2026-04-13 08:50:38 WARN  wms-sync retry attempt=2 host=wms01.hanbit.internal",
    "2026-04-13 09:01:09 ERROR delivery order=HB-3007 driver=D11 region=부산 status=FAILED reason=부재",
    "",
    "2026-04-13 09:12:44 INFO  delivery order=HB-3008 driver=D03 region=서울 status=OUT_FOR_DELIVERY",
    "2026-04-13 09:30:02 ERROR delivery order=HB-3009 driver=D16 region=제주 status=FAILED reason=파손",
]

# ---- 1) for + if/elif/else : 상태별로 세기
print("=== 1) 상태별 건수 ===")
delivered = failed = in_progress = skipped = 0
for line in log_lines:
    if not line:                      # 빈 줄은 건너뛴다
        skipped += 1
        continue
    if " delivery " not in line:      # 배송 줄이 아니면(wms-sync 등) 건너뛴다
        skipped += 1
        continue

    if "status=DELIVERED" in line:
        delivered += 1
    elif "status=FAILED" in line:
        failed += 1
    else:
        in_progress += 1
print(f"완료 {delivered} · 실패 {failed} · 진행 중 {in_progress} · 건너뜀 {skipped}")

# ---- 2) 문자열 쪼개기 + 조건 조합(and / or / not)
print("\n=== 2) 실패 중 '다시 배송하면 되는' 건만 고르기 ===")
for line in log_lines:
    if "status=FAILED" not in line:
        continue
    parts = line.split()                         # 공백(여러 칸이어도)으로 쪼갠 조각들
    order = parts[4].removeprefix("order=")      # 0:날짜 1:시각 2:수준 3:delivery 4:order=…
    reason = parts[-1].removeprefix("reason=")   # 마지막 조각
    retryable = reason == "부재" or reason == "지연"
    action = "재배송 예약" if retryable else "CS 상담원에게 넘김"
    print(f"{order}: 사유={reason:4} → {action}")

# ---- 3) range 와 enumerate
print("\n=== 3) 줄 번호 붙이기 (enumerate) ===")
for no, line in enumerate(log_lines, start=1):
    if "ERROR" in line:
        print(f"{no}번째 줄: {line[20:60]}…")

# ---- 4) break: 찾으면 멈춘다
print("\n=== 4) 제주 첫 실패 찾기 (break) ===")
found = None
for line in log_lines:
    if "region=제주" in line and "FAILED" in line:
        found = line
        break                                    # 더 볼 필요가 없다
print("찾은 줄:", found)

# ---- 5) while: 조건이 거짓이 될 때까지
print("\n=== 5) while: WMS 재시도 대기 시간 (1초부터 2배씩, 최대 30초) ===")
wait = 1
attempt = 1
while attempt <= 6:
    print(f"  {attempt}번째 재시도 전 {wait}초 대기")
    wait = min(wait * 2, 30)
    attempt += 1

# ---- 6) 자주 하는 실수: = 와 ==, 그리고 들여쓰기
print("\n=== 6) 들여쓰기가 곧 문법 ===")
count_a = 0
count_b = 0
for line in log_lines:
    if "ERROR" in line:
        count_a += 1          # if 안: ERROR 줄에서만 실행
    count_b += 1              # for 안, if 밖: 모든 줄에서 실행
print("if 안에서 센 값  :", count_a)
print("if 밖에서 센 값  :", count_b, "← 들여쓰기 한 단계 차이로 전혀 다른 숫자")
