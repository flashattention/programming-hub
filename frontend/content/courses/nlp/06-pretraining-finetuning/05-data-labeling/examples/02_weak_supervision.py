"""약지도(labeling function)와 중복 탐지.

- 키워드 규칙 4개의 커버리지·정확도
- 다수결 투표와 정답 비교
- 문자 5-gram Jaccard 로 가까운 중복 문서 찾기
"""

from collections import Counter

DOCS = [
    ("배송이 늦어서 언제 도착하는지 궁금합니다", "배송"),
    ("택배 기사님이 주소를 못 찾는다고 합니다", "배송"),
    ("환불 신청했는데 금액이 아직 안 들어왔어요", "환불"),
    ("반품 처리 기간이 얼마나 걸리나요", "환불"),
    ("카드 결제가 두 번 승인됐습니다", "결제"),
    ("결제 취소했는데 포인트가 복구되지 않았어요", "결제"),
    ("비밀번호를 잊어서 로그인이 안 됩니다", "회원"),
    ("회원 탈퇴 후 재가입하고 싶어요", "회원"),
    ("주소를 변경하고 싶은데 배송이 이미 시작됐어요", "배송"),
    ("환불 대신 교환으로 바꿀 수 있나요", "환불"),
    ("환불 금액이 카드 결제로 아직 안 들어왔어요", "환불"),
    ("배송이 늦어서 언제 도착하는지 궁금해요", "배송"),
]

LABELING_FUNCTIONS = {
    "배송 키워드": lambda t: "배송" if ("배송" in t or "택배" in t or "주소" in t) else None,
    "환불 키워드": lambda t: "환불" if ("환불" in t or "반품" in t) else None,
    "결제 키워드": lambda t: "결제" if ("결제" in t or "카드" in t or "승인" in t) else None,
    "회원 키워드": lambda t: "회원" if ("회원" in t or "로그인" in t or "비밀번호" in t) else None,
}

print("labeling function별 커버리지와 정확도:")
for name, fn in LABELING_FUNCTIONS.items():
    covered = [(fn(t), y) for t, y in DOCS if fn(t) is not None]
    acc = sum(p == y for p, y in covered) / len(covered) if covered else 0.0
    print(f"  {name}: 커버 {len(covered)}/{len(DOCS)}, 정확도 {acc:.2f}")


def majority_vote(votes):
    votes = [v for v in votes if v is not None]
    if not votes:
        return None
    counts = Counter(votes)
    best = max(counts.values())
    return sorted(k for k, v in counts.items() if v == best)[0]


print("\n다수결 결과:")
correct = 0
for text, gold in DOCS:
    votes = [fn(text) for fn in LABELING_FUNCTIONS.values()]
    pred = majority_vote(votes)
    correct += pred == gold
    print(f"  {text[:24]:24s} gold={gold:3s} pred={str(pred):3s} votes={[v for v in votes if v]}")
print("정확도:", round(correct / len(DOCS), 3))
print("충돌(서로 다른 라벨이 2개 이상):",
      sum(len({v for v in [fn(t) for fn in LABELING_FUNCTIONS.values()] if v}) > 1 for t, _ in DOCS), "건")


def ngrams(text, n=5):
    return {text[i:i + n] for i in range(max(0, len(text) - n + 1))}


def jaccard(a, b):
    A, B = ngrams(a), ngrams(b)
    return len(A & B) / len(A | B) if A | B else 0.0


print("\n중복 후보 쌍 (Jaccard >= 0.3):")
found = 0
for i in range(len(DOCS)):
    for j in range(i + 1, len(DOCS)):
        sim = jaccard(DOCS[i][0], DOCS[j][0])
        if sim >= 0.3:
            found += 1
            print(f"  {sim:.2f}  {DOCS[i][0]}  ||  {DOCS[j][0]}")
if not found:
    print("  없음")
print("가까운 중복은 학습·테스트 분할 전에 제거하거나 같은 그룹으로 묶어야 합니다.")
