"""실습: 감성 분석 평가와 오류 요약

1. tokenize(text)
2. evaluate(y_true, y_pred, labels)
3. summarize_errors(records)
"""

import re
from collections import Counter


def tokenize(text):
    return re.findall(r"[가-힣a-z0-9]+", text.lower())


def evaluate(y_true, y_pred, labels):
    n = len(y_true)
    accuracy = sum(t == p for t, p in zip(y_true, y_pred)) / n if n else 0.0
    per_class = {}
    f1s = []
    for label in labels:
        tp = sum(t == label and p == label for t, p in zip(y_true, y_pred))
        fp = sum(t != label and p == label for t, p in zip(y_true, y_pred))
        fn = sum(t == label and p != label for t, p in zip(y_true, y_pred))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        support = sum(t == label for t in y_true)
        per_class[label] = {"precision": precision, "recall": recall, "f1": f1, "support": support}
        f1s.append(f1)
    macro_f1 = sum(f1s) / len(f1s) if f1s else 0.0
    return {"accuracy": accuracy, "macro_f1": macro_f1, "per_class": per_class}


def summarize_errors(records):
    counts = Counter(r["type"] for r in records)
    by_type = dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))
    return {"total": len(records), "errors": len(records), "by_type": by_type}


if __name__ == "__main__":
    print(tokenize("환불해 주세요!! ORD-123"))
    print(evaluate(["긍정", "부정"], ["긍정", "긍정"], ["긍정", "부정"]))
    print(summarize_errors([{"type": "부정어"}, {"type": "대조"}, {"type": "부정어"}]))

# ------------------------------------------------------------------ 자가 채점
assert tokenize("환불해 주세요!!") == ["환불해", "주세요"], "tokenize: 구두점을 제거하고 공백으로 나누세요"
assert tokenize("Good 상품, GOOD!") == ["good", "상품", "good"], "tokenize: 소문자로 통일하세요"
assert tokenize("") == [], "tokenize: 빈 문자열은 빈 리스트"

_r = evaluate(
    ["긍정", "부정", "부정", "긍정"],
    ["긍정", "부정", "부정", "부정"],
    ["긍정", "부정"],
)
assert _r["accuracy"] == 0.75, "evaluate: 4건 중 3건 일치"
assert abs(_r["per_class"]["긍정"]["precision"] - 1.0) < 1e-9, "evaluate: 긍정 precision=1.0"
assert abs(_r["per_class"]["긍정"]["recall"] - 0.5) < 1e-9, "evaluate: 긍정 recall=0.5"
assert abs(_r["per_class"]["부정"]["f1"] - 0.8) < 1e-9, "evaluate: 부정 F1=0.8"
assert _r["per_class"]["긍정"]["support"] == 2, "evaluate: support 는 실제 라벨 수"
assert abs(_r["macro_f1"] - (2 / 3 + 0.8) / 2) < 1e-9, "evaluate: macro F1=(2/3+0.8)/2"
_all = evaluate(["긍정", "부정"], ["긍정", "부정"], ["긍정", "부정"])
assert _all["accuracy"] == 1.0 and abs(_all["macro_f1"] - 1.0) < 1e-9, "evaluate: 모두 맞으면 1.0"
_empty = evaluate([], [], ["긍정", "부정"])
assert _empty["accuracy"] == 0.0, "evaluate: 빈 입력은 0.0"

_s = summarize_errors([{"type": "부정어"}, {"type": "대조"}, {"type": "부정어"}, {"type": "어휘 부족"}])
assert _s["total"] == 4 and _s["errors"] == 4, "summarize_errors: 전체와 오류 수"
assert _s["by_type"] == {"부정어": 2, "대조": 1, "어휘 부족": 1}, "summarize_errors: 많은 순, 동률은 이름순"
assert summarize_errors([]) == {"total": 0, "errors": 0, "by_type": {}}, "summarize_errors: 빈 입력"

print("✅ 모든 테스트 통과!")
