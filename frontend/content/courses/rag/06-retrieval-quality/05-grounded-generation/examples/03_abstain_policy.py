"""기권 정책 — 근거 충분도에 따라 답변·부분 답변·기권을 고른다.

임계값을 낮추면 답변이 늘고 오답 위험이 커진다.
임계값을 높이면 안전하지만 답할 수 있는 질문도 놓친다.
"""

CASES = [
    {"q": "반품 기간은?", "score": 0.92, "answerable": True, "would_be_correct": True},
    {"q": "환불 소요 시간은?", "score": 0.84, "answerable": True, "would_be_correct": True},
    {"q": "제주 반품 배송비는?", "score": 0.62, "answerable": True, "would_be_correct": False},
    {"q": "해외 배송도 되나요?", "score": 0.18, "answerable": False, "would_be_correct": False},
    {"q": "계약 갱신 조건은?", "score": 0.08, "answerable": False, "would_be_correct": False},
    {"q": "교환 조건은?", "score": 0.73, "answerable": True, "would_be_correct": True},
]


def decide(score, answer_threshold=0.7, partial_threshold=0.5):
    if score >= answer_threshold:
        return "answer"
    if score >= partial_threshold:
        return "partial"
    return "abstain"


def evaluate(answer_threshold, partial_threshold):
    answered = correct = unsafe = 0
    answerable = sum(1 for c in CASES if c["answerable"])
    covered = 0
    for case in CASES:
        action = decide(case["score"], answer_threshold, partial_threshold)
        if action == "abstain":
            continue
        answered += 1
        if case["answerable"]:
            covered += 1
        if case["would_be_correct"]:
            correct += 1
        elif action == "answer":
            unsafe += 1
    return {
        "answered": answered,
        "coverage": covered / answerable,
        "precision": correct / answered if answered else 0.0,
        "unsafe": unsafe,
    }


print(f"{'answer_th':>10}{'partial_th':>11}{'답변수':>8}{'커버리지':>10}{'정밀도':>8}{'위험답변':>9}")
for a, p in ((0.5, 0.3), (0.7, 0.5), (0.8, 0.6), (0.95, 0.9)):
    r = evaluate(a, p)
    print(f"{a:>10.2f}{p:>11.2f}{r['answered']:>8}{r['coverage']:>10.2f}{r['precision']:>8.2f}{r['unsafe']:>9}")

print("\n[질문별 판단 @ 0.7/0.5]")
for case in CASES:
    print(f"  {case['q']:<22} score={case['score']:.2f} → {decide(case['score'])}")

print("""
[읽을 것]
 - 임계값을 낮추면 답변 수와 커버리지는 오르지만, 틀린 답(위험 답변)도 늘어난다.
 - '제주 반품 배송비'는 근거가 부분적이라 답하면 틀릴 수 있다. 부분 답변이나 기권이 안전하다.
 - 기권은 실패가 아니라 정책이다. 다만 너무 높이면 답할 수 있는 질문도 놓친다.
 - 도메인 비용에 따라 균형점이 다르다. 의료·금융은 보수적으로, 일반 안내는 완화한다.
 - 실제 score 는 검색 점수·근거 수·검증 결과를 조합해 만든다. 이 예제는 가정이다.""")
