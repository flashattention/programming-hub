"""여러 인덱스 상태를 헬스체크하고, 장애별 대응을 출력한다."""

STATES = [
    {
        "name": "정상",
        "active_count": 1000,
        "expected_count": 1000,
        "stale_seconds": 300,
        "error_rate": 0.002,
        "dead_letter": 2,
    },
    {
        "name": "부분 인덱스",
        "active_count": 940,
        "expected_count": 1000,
        "stale_seconds": 600,
        "error_rate": 0.003,
        "dead_letter": 12,
    },
    {
        "name": "오래된 인덱스",
        "active_count": 1000,
        "expected_count": 1000,
        "stale_seconds": 7200,
        "error_rate": 0.001,
        "dead_letter": 1,
    },
    {
        "name": "검색 오류",
        "active_count": 1000,
        "expected_count": 1000,
        "stale_seconds": 300,
        "error_rate": 0.08,
        "dead_letter": 30,
    },
]

RUNBOOK = {
    "문서 수 부족": "전환을 중단하고 누락 문서를 재처리한다.",
    "인덱스가 오래됨": "마지막 성공 배치를 확인하고 수동 재실행한다.",
    "검색 오류율 높음": "벡터 DB·레플리카 상태를 확인하고 BM25 폴백을 켠다.",
    "데드레터 증가": "실패 유형을 분류하고 파서·임베딩 워커를 점검한다.",
}


def health(state):
    issues = []
    if state["active_count"] < state["expected_count"] * 0.99:
        issues.append("문서 수 부족")
    if state["stale_seconds"] > 3600:
        issues.append("인덱스가 오래됨")
    if state["error_rate"] > 0.01:
        issues.append("검색 오류율 높음")
    if state["dead_letter"] > 10:
        issues.append("데드레터 증가")
    return issues


for state in STATES:
    issues = health(state)
    print(f"[{state['name']}] {'정상' if not issues else '경고'}")
    if not issues:
        print("  조치 없음")
    for issue in issues:
        print(f"  - {issue}: {RUNBOOK[issue]}")

print("\n[읽을 것]")
print("  - 헬스체크는 프로세스 생존이 아니라 서비스 품질을 본다.")
print("  - 경고마다 실행 가능한 런북 조치를 연결한다.")
print("  - 권한 서비스 장애는 fail closed 로 검색을 중단한다.")
print("  - 알림은 SLO 위반과 연결해 우선순위를 정한다.")
