"""컨텍스트 정밀도와 재현율을 계산한다.

정밀도는 검색된 것 중 관련 있는 비율, 재현율은 필요한 근거 중 검색된 비율이다.
순위를 반영한 정밀도도 함께 본다.
"""

QUERIES = [
    {
        "q": "반품 기간",
        "retrieved": ["d1", "d9", "d2", "d8"],
        "gold": {"d1", "d2"},
    },
    {
        "q": "충전기 발열",
        "retrieved": ["d8", "d4", "d12", "d5"],
        "gold": {"d4", "d5", "d6"},
    },
    {
        "q": "배송비",
        "retrieved": ["d3", "d10"],
        "gold": {"d3"},
    },
]


def context_precision(retrieved, gold, k=4):
    top = retrieved[:k]
    return len(set(top) & gold) / len(top) if top else 0.0


def context_recall(retrieved, gold, k=4):
    return len(set(retrieved[:k]) & gold) / len(gold) if gold else 0.0


def rank_weighted_precision(retrieved, gold, k=4):
    """관련 청크가 앞에 있을수록 높은 값을 주는 평균 정밀도."""
    top = retrieved[:k]
    hits = 0
    total = 0.0
    for rank, doc in enumerate(top, start=1):
        if doc in gold:
            hits += 1
            total += hits / rank
    return total / max(len(gold), 1)


print("[1] 질문별 컨텍스트 지표")
for item in QUERIES:
    p = context_precision(item["retrieved"], item["gold"])
    r = context_recall(item["retrieved"], item["gold"])
    rp = rank_weighted_precision(item["retrieved"], item["gold"])
    print(f"  {item['q']:<8} precision={p:.2f} recall={r:.2f} rank-weighted={rp:.2f}")
    print(f"    검색={item['retrieved']}  정답={sorted(item['gold'])}")

print("\n[2] 평균")
n = len(QUERIES)
print(f"  precision={sum(context_precision(i['retrieved'], i['gold']) for i in QUERIES) / n:.2f}")
print(f"  recall   ={sum(context_recall(i['retrieved'], i['gold']) for i in QUERIES) / n:.2f}")
print(f"  rank-w   ={sum(rank_weighted_precision(i['retrieved'], i['gold']) for i in QUERIES) / n:.2f}")

print("\n[3] 읽을 것")
print("  - 정밀도가 높아도 재현율이 낮으면 답에 필요한 근거가 빠져 있다.")
print("  - 재현율이 높아도 정밀도가 낮으면 잡음과 토큰 낭비가 크다.")
print("  - 순위 가중 정밀도는 관련 청크가 위에 있을수록 높다.")
print("  - 두 지표를 함께 보고, 어느 쪽이 병목인지 판단한다.")
