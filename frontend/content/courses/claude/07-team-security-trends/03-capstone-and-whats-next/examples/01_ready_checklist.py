"""Claude-ready 성숙도 체크리스트를 점수로 계산한다.

실제 파일을 검사하는 대신, 리포에서 확인해야 할 항목을 나열하고
샘플 리포의 상태를 점수로 보여 준다.
"""

checks = [
    ("CLAUDE.md 에 빌드·테스트·규칙이 있다", True, 10),
    ("CLAUDE.md 가 80줄 이하다", True, 5),
    ("비밀 경로 Read deny 가 있다", True, 10),
    ("생성 코드 Edit deny 가 있다", True, 10),
    ("push·삭제가 ask 로 막혀 있다", True, 10),
    ("보호 훅이 보호 경로를 차단한다", True, 15),
    ("릴리스 점검 스킬이 있다", True, 10),
    ("PR 리뷰 워크플로가 읽기 전용이다", True, 15),
    ("리뷰에 턴·시간 상한이 있다", True, 10),
    ("소유자와 감사 주기가 정해져 있다", False, 5),
]

score = sum(weight for _, done, weight in checks if done)
total = sum(weight for _, _, weight in checks)

print(f"{'항목':<42} | 상태 | 배점")
print("-" * 66)
for label, done, weight in checks:
    print(f"{label:<42} | {'통과' if done else '미흡':<4} | {weight:>3}")

print()
print(f"점수: {score}/{total}")
print("85점 이상이면 파일럿 준비 완료로 본다.")
print("미흡 항목은 소유자·감사 주기를 문서화하는 것이다.")
print("점수는 목적이 아니라, 빠진 층을 찾는 도구다.")
