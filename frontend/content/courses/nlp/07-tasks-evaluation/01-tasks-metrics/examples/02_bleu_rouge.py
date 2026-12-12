"""BLEU와 ROUGE-L을 직접 계산해 보기.

번역(BLEU)과 요약(ROUGE)은 참조 문장과의 겹침을 측정합니다.
같은 의미를 다른 말로 쓴 문장이 지표에서 어떻게 손해를 보는지 확인합니다.
"""

import math
from collections import Counter


def ngrams(tokens, n):
    return [tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)]


def bleu(candidate, references, max_n=4):
    """문장 단위 BLEU. 참조는 여러 개를 받을 수 있습니다."""
    cand = candidate.split()
    refs = [r.split() for r in references]
    if not cand:
        return 0.0
    precisions = []
    for n in range(1, max_n + 1):
        cand_count = Counter(ngrams(cand, n))
        max_ref = Counter()
        for ref in refs:
            for gram, count in Counter(ngrams(ref, n)).items():
                max_ref[gram] = max(max_ref[gram], count)
        overlap = sum(min(c, max_ref[g]) for g, c in cand_count.items())
        total = max(len(cand) - n + 1, 0)
        precisions.append(overlap / total if total else 0.0)
    if min(precisions) == 0:
        return 0.0
    log_precision = sum(math.log(p) for p in precisions) / max_n
    ref_len = min((len(r) for r in refs), key=lambda x: abs(x - len(cand)))
    brevity = 1.0 if len(cand) >= ref_len else math.exp(1 - ref_len / len(cand))
    return brevity * math.exp(log_precision)


def lcs_length(a, b):
    dp = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
    return dp[-1][-1]


def rouge_l(candidate, reference):
    cand, ref = candidate.split(), reference.split()
    if not cand or not ref:
        return 0.0
    lcs = lcs_length(cand, ref)
    precision = lcs / len(cand)
    recall = lcs / len(ref)
    return 2 * precision * recall / (precision + recall) if lcs else 0.0


reference = "The delivery is late and I want a refund"
candidates = {
    "완전 일치": "The delivery is late and I want a refund",
    "어순 변경": "I want a refund because the delivery is late",
    "동의어 바꿈": "The parcel arrived late so please give my money back",
    "짧은 요약": "delivery late refund",
}

print("=== BLEU (참조 1개) ===")
for name, cand in candidates.items():
    print(f"{name:<10} BLEU={bleu(cand, [reference]):.3f}")

summary_ref = "배송이 늦어서 환불을 요청했습니다"
summaries = {
    "일치": "배송이 늦어서 환불을 요청했습니다",
    "어순만 변경": "환불을 요청했습니다 배송이 늦어서",
    "핵심어만 나열": "배송 늦음 환불 요청",
    "내용 추가": "배송이 늦어서 환불을 요청했고 상담원이 친절했습니다",
}
print()
print("=== ROUGE-L (요약) ===")
for name, cand in summaries.items():
    print(f"{name:<12} ROUGE-L={rouge_l(cand, summary_ref):.3f}")

print()
print("관찰:")
print("- 어순이 바뀌면 BLEU의 고차 n-gram 겹침이 크게 줄어듭니다.")
print("- 동의어로 바꾼 번역은 의미가 같아도 BLEU가 거의 0에 가깝습니다.")
print("- ROUGE-L은 어순에 덜 민감하지만, 없는 내용을 추가해도 점수가 오를 수 있습니다.")
