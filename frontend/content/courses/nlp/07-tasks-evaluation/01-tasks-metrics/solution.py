"""실습: 분류·생성 지표 직접 구현하기

1. token_f1(candidate, reference) -> float
2. bleu(candidate, references, max_n=4) -> float
3. macro_f1(gold, pred, labels) -> float
"""

import math
from collections import Counter


def ngrams(tokens, n):
    return [tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)]


def token_f1(candidate, reference):
    c = Counter(candidate.split())
    r = Counter(reference.split())
    overlap = sum((c & r).values())
    if overlap == 0:
        return 0.0
    precision = overlap / sum(c.values())
    recall = overlap / sum(r.values())
    return 2 * precision * recall / (precision + recall)


def bleu(candidate, references, max_n=4):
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


def macro_f1(gold, pred, labels):
    scores = []
    for label in labels:
        tp = sum(g == label and p == label for g, p in zip(gold, pred))
        fp = sum(g != label and p == label for g, p in zip(gold, pred))
        fn = sum(g == label and p != label for g, p in zip(gold, pred))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        scores.append(2 * precision * recall / (precision + recall) if precision + recall else 0.0)
    return sum(scores) / len(scores) if scores else 0.0


if __name__ == "__main__":
    print("token_f1:", token_f1("배송 지연 환불 요청", "배송 지연 환불"))
    print("bleu:", bleu("the delivery is late", ["the delivery is late"]))
    print("macro_f1:", macro_f1(["a", "a", "b", "b"], ["a", "b", "b", "b"], ["a", "b"]))

# ------------------------------------------------------------------ 자가 채점
assert abs(token_f1("배송 지연 환불 요청", "배송 지연 환불") - 2 * 3 / 7) < 1e-9, "token_f1: 겹침 3, 후보 4, 참조 3 → F1=6/7"
assert token_f1("같은 문장", "같은 문장") == 1.0, "token_f1: 완전 일치는 1.0"
assert token_f1("", "참조") == 0.0, "token_f1: 빈 후보는 0.0"

_same = "the delivery is late and i want a refund"
assert abs(bleu(_same, [_same]) - 1.0) < 1e-9, "bleu: 완전 일치는 1.0"
_short = bleu("the delivery is late", [_same])
assert 0.0 < _short < 1.0, "bleu: 짧은 후보는 brevity penalty 로 1 미만"
assert bleu("completely different words here", [_same]) == 0.0, "bleu: 겹치는 n-gram 이 없으면 0.0"
_multi = bleu("the delivery is late", ["the parcel is late", "the delivery is late"])
assert abs(_multi - 1.0) < 1e-9, "bleu: 여러 참조 중 하나와 일치하면 1.0"
_order = bleu("late is delivery the", [_same])
assert _order < 0.5, "bleu: 어순이 바뀌면 고차 n-gram 이 무너져 크게 낮아야 합니다"

_gold = ["a", "a", "b", "b"]
_pred = ["a", "b", "b", "b"]
_f1 = macro_f1(_gold, _pred, ["a", "b"])
assert abs(_f1 - (2 / 3 + 0.8) / 2) < 1e-9, "macro_f1: a=0.667, b=0.8 의 평균"
assert abs(macro_f1(["a", "b"], ["a", "b"], ["a", "b", "c"]) - 2 / 3) < 1e-9, "macro_f1: 등장하지 않는 라벨 c 의 F1 은 0, (1+1+0)/3"
assert macro_f1(["a"], ["b"], ["a", "b"]) == 0.0, "macro_f1: 모두 틀리면 0.0"

print("✅ 모든 테스트 통과!")
