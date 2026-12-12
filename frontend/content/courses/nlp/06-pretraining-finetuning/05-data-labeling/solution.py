"""실습: 라벨 품질과 데이터 감사 (TODO를 채우세요)

구현할 함수
1. cohen_kappa(a, b) -> float
   - a, b 는 같은 길이의 라벨 리스트.
   - po = 일치 비율, pe = 각 라벨 빈도 곱의 합.
   - kappa = (po - pe) / (1 - pe). pe == 1 이면 완전 일치일 때 1.0, 아니면 0.0.
2. majority_vote(votes, abstain=-1) -> label
   - abstain 값은 투표에서 제외합니다.
   - 모두 abstain 이면 abstain 을 반환합니다.
   - 동률이면 문자열 기준으로 가장 작은 라벨을 반환해 결정적으로 만듭니다.
3. near_duplicate(a, b, threshold=0.5, n=5) -> bool
   - 문자 n-gram 집합의 Jaccard 유사도가 threshold 이상이면 True.
   - 두 문자열 중 하나라도 n보다 짧으면 전체 문자열을 하나의 gram 으로 봅니다.
"""


from collections import Counter


def cohen_kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    labels = set(a) | set(b)
    pe = sum((a.count(k) / n) * (b.count(k) / n) for k in labels)
    if pe >= 1.0:
        return 1.0 if po >= 1.0 else 0.0
    return (po - pe) / (1 - pe)


def majority_vote(votes, abstain=-1):
    valid = [v for v in votes if v != abstain]
    if not valid:
        return abstain
    counts = Counter(valid)
    best = max(counts.values())
    return sorted(k for k, v in counts.items() if v == best)[0]


def _grams(text, n):
    if len(text) <= n:
        return {text}
    return {text[i:i + n] for i in range(len(text) - n + 1)}


def near_duplicate(a, b, threshold=0.5, n=5):
    A, B = _grams(a, n), _grams(b, n)
    union = A | B
    if not union:
        return True
    return len(A & B) / len(union) >= threshold


if __name__ == "__main__":
    print("kappa:", cohen_kappa(["A", "A", "B", "B"], ["A", "B", "B", "B"]))
    print("vote:", majority_vote(["배송", "환불", "배송"]))
    print("dup:", near_duplicate("배송이 늦어요", "배송이 늦어요!"))

# ------------------------------------------------------------------ 자가 채점
_a = ["배송", "배송", "환불", "결제", "회원", "배송"]
_b = ["배송", "배송", "환불", "결제", "회원", "배송"]
assert abs(cohen_kappa(_a, _b) - 1.0) < 1e-9, "cohen_kappa: 완전 일치는 1.0"
_chance_a = ["배송", "배송", "환불", "환불"]
_chance_b = ["배송", "환불", "배송", "환불"]
assert abs(cohen_kappa(_chance_a, _chance_b)) < 1e-9, "cohen_kappa: 우연 수준이면 0"
_mixed = cohen_kappa(["A", "A", "B", "B"], ["A", "B", "B", "B"])
assert 0.0 < _mixed < 1.0, "cohen_kappa: 부분 일치는 0과 1 사이"
assert abs(cohen_kappa(["A"] * 5, ["A"] * 5) - 1.0) < 1e-9, "cohen_kappa: pe=1, 완전 일치"
assert cohen_kappa(["A"] * 5, ["B"] * 5) == 0.0, "cohen_kappa: pe=1, 불일치"

assert majority_vote(["배송", "배송", "환불"]) == "배송", "majority_vote: 최다 득표"
assert majority_vote(["환불", "배송"]) == "배송", "majority_vote: 동률은 사전순"
assert majority_vote([-1, -1, -1]) == -1, "majority_vote: 모두 기권이면 abstain"
assert majority_vote([-1, "회원", "회원"]) == "회원", "majority_vote: 기권은 제외"
assert majority_vote(["결제", "결제", "회원", "회원"]) == "결제", "majority_vote: 동률 사전순"

_s1 = "배송이 늦어서 환불하고 싶어요"
_s2 = "배송이 늦어서 환불하고 싶습니다"
_s3 = "카드 결제가 두 번 승인됐어요"
assert near_duplicate(_s1, _s1), "near_duplicate: 같은 문자열은 True"
assert near_duplicate(_s1, _s2, threshold=0.5), "near_duplicate: 표현이 조금 달라도 유사하면 True"
assert not near_duplicate(_s1, _s3, threshold=0.5), "near_duplicate: 다른 내용은 False"
assert near_duplicate("짧음", "짧음", n=5), "near_duplicate: n보다 짧은 문자열도 처리"
assert not near_duplicate("짧음", "다름", n=5), "near_duplicate: 짧은 문자열이 다르면 False"

print("✅ 모든 테스트 통과!")
