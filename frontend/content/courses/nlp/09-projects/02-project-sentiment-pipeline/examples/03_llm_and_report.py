"""프로젝트 2-3: LLM 프롬프트 분류와 오류 분석 리포트.

hublab의 Mock LLM으로 리뷰를 분류하고, 기준선과 같은 형식의 오류 리포트를 만듭니다.
Mock은 키워드 규칙으로 답하므로 'LLM의 실제 품질'이 아니라 파이프라인을 보여 줍니다.
"""

from collections import Counter

from hublab import llm

reviews = [
    ("배송이 하루 만에 와서 만족합니다", "긍정"),
    ("포장이 꼼꼼하고 상품 상태가 좋아요", "긍정"),
    ("상담원이 친절하게 안내해 주었습니다", "긍정"),
    ("품질이 기대 이상입니다", "긍정"),
    ("배송은 늦었지만 상품은 좋아요", "긍정"),
    ("가격은 비싸지만 품질은 만족합니다", "긍정"),
    ("포장이 찢어져서 실망했습니다", "부정"),
    ("배송이 너무 늦어서 화가 납니다", "부정"),
    ("상품이 파손되어 도착했습니다", "부정"),
    ("품질이 좋지 않아요", "부정"),
    ("친절했지만 문제 해결은 안 됐어요", "부정"),
    ("사용법이 어려워서 불편합니다", "부정"),
    ("크기와 색상이 사진과 달라요", "부정"),
    ("문의해도 답변이 없어서 답답했어요", "부정"),
]

POSITIVE = ["좋", "만족", "훌륭", "친절", "빠르", "편리", "괜찮", "깨끗", "기대"]
NEGATIVE = ["실망", "늦", "파손", "불친절", "비싸", "불편", "반품", "엉망", "답답", "안 "]


def mock_llm(messages):
    text = messages[-1]["content"]
    score = sum(word in text for word in POSITIVE) - sum(word in text for word in NEGATIVE)
    return "긍정" if score > 0 else "부정"


rows = []
for text, gold in reviews:
    prompt = f"다음 리뷰의 감성을 긍정 또는 부정으로만 답하세요.\n리뷰: {text}\n감성:"
    r = llm.chat(prompt, system="감성 분류기", mock=mock_llm, temperature=0)
    pred = r.text.strip()
    rows.append({"text": text, "gold": gold, "pred": pred})


def f1(gold, pred, label):
    tp = sum(g == label and p == label for g, p in zip(gold, pred))
    fp = sum(g != label and p == label for g, p in zip(gold, pred))
    fn = sum(g == label and p != label for g, p in zip(gold, pred))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


gold = [r["gold"] for r in rows]
pred = [r["pred"] for r in rows]
acc = sum(g == p for g, p in zip(gold, pred)) / len(rows)
macro = (f1(gold, pred, "긍정") + f1(gold, pred, "부정")) / 2

print("Mock 모드:", llm.is_mock())
print(f"정확도: {acc:.3f} | macro F1: {macro:.3f}")
print("혼동:", Counter((r["gold"], r["pred"]) for r in rows))

errors = [r for r in rows if r["gold"] != r["pred"]]
print()
print("오분류:")
for r in errors:
    if "안 " in r["text"] or "않" in r["text"] or "지 않" in r["text"]:
        kind = "부정어"
    elif "지만" in r["text"]:
        kind = "대조 표현"
    else:
        kind = "어휘 부족"
    print(f"  [{kind}] '{r['text']}' gold={r['gold']} pred={r['pred']}")

print()
print("# 감성 분석 오류 리포트")
print(f"- 평가셋: {len(rows)}건")
print(f"- 정확도: {acc:.3f}, macro F1: {macro:.3f}")
print(f"- 오류: {len(errors)}건")
for kind, count in Counter(
    ("부정어" if ("안 " in r["text"] or "않" in r["text"]) else "대조" if "지만" in r["text"] else "기타")
    for r in errors
).most_common():
    print(f"  - {kind}: {count}건")
print("- 다음 행동: 부정어 예시 보강, 대조 문장 라벨 기준 명확화, LLM 프롬프트에 판단 근거 요구")

print()
print("주의:")
print("- Mock은 키워드 규칙이므로 실제 LLM 성능이 아닙니다.")
print("- 실제 비교에서는 같은 테스트셋·같은 지표·신뢰구간을 사용합니다.")
print("- 오류 유형은 사람이 검수해 라벨링하고, 유형별 빈도를 추적합니다.")
