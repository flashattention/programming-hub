"""예제 3: f-string 으로 운영팀장에게 보낼 일일 요약 만들기

숫자를 계산하는 것만큼 '읽기 좋게 보여 주는 것'이 중요합니다.
f-string 의 서식 지정자(:, :>10, :.1f, :%)를 한 번에 익힙니다.
"""

shipper = "대성상사"
total = 37
delivered = 29
failed = 5
amount = 12_450_000          # 숫자 사이의 _ 는 읽기 편하게 쓰는 구분자일 뿐이다

# ---- 1) 기본: 중괄호 안에 변수나 식
print("=== 1) 기본 ===")
print(f"{shipper} 오늘 {total}건 중 {delivered}건 완료")
print(f"남은 건수: {total - delivered - failed}건")

# ---- 2) 서식 지정자
print("\n=== 2) 서식 지정자 ===")
rate = delivered / total
print(f"천 단위 쉼표   : {amount:,}원")
print(f"소수 한 자리   : {rate * 100:.1f}%")
print(f"퍼센트 서식    : {rate:.1%}")
print(f"0 채우기       : HB-{42:04d}")
print(f"오른쪽 정렬    : [{amount:>15,}]")
print(f"왼쪽 정렬      : [{shipper:<10}]")
print(f"가운데 정렬    : [{shipper:^10}]")

# ---- 3) 디버깅용 = (변수 이름과 값을 같이)
print("\n=== 3) 디버깅용 = ===")
print(f"{total=}, {failed=}, {rate=:.3f}")

# ---- 4) 표 모양 보고서
print("\n=== 4) 지역별 요약표 ===")
rows = [("서울", 120, 3, 34_500_000), ("부산", 85, 9, 21_300_000), ("제주", 12, 2, 2_900_000)]
print(f"{'지역':<4} {'건수':>6} {'실패':>6} {'실패율':>8} {'금액':>14}")
print("-" * 44)
for region, cnt, fail, money in rows:
    warn = " ⚠" if fail / cnt >= 0.1 else ""
    print(f"{region:<4} {cnt:>8} {fail:>8} {fail / cnt:>10.1%} {money:>15,}{warn}")

# ---- 5) 한글 폭 주의: 한글은 화면에서 2칸을 차지하지만 len 은 1 로 센다
print("\n=== 5) 한글 정렬의 함정 ===")
print(f"len('부산') = {len('부산')}, len('Busan') = {len('Busan')}")
print(f"[{'부산':>6}]  ← 6칸으로 맞췄지만 화면에서는 더 넓어 보인다")
print(f"[{'Busan':>6}]")
