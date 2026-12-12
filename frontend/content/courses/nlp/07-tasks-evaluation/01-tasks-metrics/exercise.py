"""실습: 분류·생성 지표 직접 구현하기 (TODO를 채우세요)

1. token_f1(candidate, reference) -> float
   - 공백 토큰 기준 다중집합(multiset) 겹침으로 정밀도·재현율·F1을 계산합니다.
2. bleu(candidate, references, max_n=4) -> float
   - 문장 단위 BLEU. n=1..max_n 의 clipped precision 기하평균 × brevity penalty.
   - 참조가 여러 개면 n-gram마다 최대 등장 횟수를 사용합니다.
   - 참조 길이는 후보 길이와 가장 가까운 참조의 토큰 수로 정합니다.
3. macro_f1(gold, pred, labels) -> float
   - 각 라벨의 F1을 구해 단순 평균합니다. 등장하지 않는 라벨은 0으로 둡니다.
"""

import math
from collections import Counter


def ngrams(tokens, n):
    return [tuple(tokens[i : i + n]) for i in range(len(tokens) - n + 1)]


def token_f1(candidate, reference):
    c = candidate.split()
    r = reference.split()
    # TODO: 겹침을 세고 precision, recall, F1 을 반환하세요.
    return 0.0


def bleu(candidate, references, max_n=4):
    cand = candidate.split()
    refs = [r.split() for r in references]
    # TODO: n-gram별 clipped precision, brevity penalty 를 적용하세요.
    return 0.0


def macro_f1(gold, pred, labels):
    # TODO: 라벨별 precision/recall/F1 을 구하고 평균을 반환하세요.
    return 0.0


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
