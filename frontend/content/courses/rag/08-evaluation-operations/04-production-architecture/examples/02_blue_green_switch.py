"""새 인덱스를 검증하고 별칭을 전환한다. 문제가 있으면 롤백한다."""

INDEXES = {
    "v1": {"docs": 1000, "chunks": 12000, "recall": 0.72},
    "v2": {"docs": 1000, "chunks": 12150, "recall": 0.81},
    "v3": {"docs": 960, "chunks": 11000, "recall": 0.78},
}

ALIASES = {"rag_active": "v1"}

MIN_DOC_RATIO = 0.99
MIN_RECALL = 0.75


def validate(version, expected_docs):
    idx = INDEXES[version]
    issues = []
    if idx["docs"] < expected_docs * MIN_DOC_RATIO:
        issues.append(f"문서 수 부족 {idx['docs']}/{expected_docs}")
    if idx["recall"] < MIN_RECALL:
        issues.append(f"recall 낮음 {idx['recall']}")
    return issues


def build_and_switch(version, expected_docs):
    issues = validate(version, expected_docs)
    print(f"[{version}] 검증 결과: {'통과' if not issues else issues}")
    if issues:
        print("  전환하지 않는다.")
        return ALIASES["rag_active"]
    previous = ALIASES["rag_active"]
    ALIASES["rag_active"] = version
    print(f"  별칭 전환: {previous} -> {version}")
    return previous


print("[1] 현재 서비스")
print(" ", ALIASES)

print("\n[2] v2 배포")
build_and_switch("v2", 1000)
print("  현재:", ALIASES)

print("\n[3] v3 배포 — 문서 수가 부족하다")
previous = build_and_switch("v3", 1000)
print("  현재:", ALIASES, " (전환되지 않음)")

print("\n[4] 롤백 시뮬레이션")
ALIASES["rag_active"] = "v1"
print("  별칭을 v1으로 되돌림:", ALIASES)

print("\n[5] 읽을 것")
print("  - 전환은 별칭 하나를 바꾸는 원자적 연산으로 만든다.")
print("  - 문서 수만 보지 말고 골든 질문 recall 같은 품질도 검증한다.")
print("  - 실패한 버전은 삭제하지 말고 원인 분석용으로 남긴다.")
print("  - 임베딩 모델이 바뀌면 전체 재임베딩 후 새 인덱스로 전환한다.")
