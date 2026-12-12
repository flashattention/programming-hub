"""오류 유형화와 슬라이스 분석.

전체 F1이 같아도 어떤 고객·채널에서 실패하는지는 다를 수 있습니다.
오류에 태그를 붙이고, 슬라이스별 지표를 계산합니다.
"""

from collections import Counter

records = [
    {"text": "배송이 늦어요", "gold": "배송", "pred": "배송", "channel": "앱", "type": None},
    {"text": "환불 언제 되나요", "gold": "환불", "pred": "배송", "channel": "앱", "type": "의도 혼동"},
    {"text": "결제가 두 번 됐어요", "gold": "결제", "pred": "결제", "channel": "웹", "type": None},
    {"text": "배송지 변경 가능?", "gold": "배송", "pred": "기타", "channel": "웹", "type": "의도 혼동"},
    {"text": "환불해 주세요", "gold": "환불", "pred": "환불", "channel": "앱", "type": None},
    {"text": "카드 승인 취소", "gold": "결제", "pred": "환불", "channel": "웹", "type": "유사 범주"},
    {"text": "택배 오늘 오나요", "gold": "배송", "pred": "배송", "channel": "전화", "type": None},
    {"text": "상품이 깨졌어요", "gold": "환불", "pred": "기타", "channel": "전화", "type": "정보 부족"},
    {"text": "영수증 필요해요", "gold": "기타", "pred": "결제", "channel": "웹", "type": "유사 범주"},
    {"text": "주문 취소할래요", "gold": "환불", "pred": "환불", "channel": "앱", "type": None},
]


def f1(gold, pred):
    labels = sorted(set(gold) | set(pred))
    scores = []
    for label in labels:
        tp = sum(g == label and p == label for g, p in zip(gold, pred))
        fp = sum(g != label and p == label for g, p in zip(gold, pred))
        fn = sum(g == label and p != label for g, p in zip(gold, pred))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        scores.append(2 * precision * recall / (precision + recall) if precision + recall else 0.0)
    return sum(scores) / len(scores)


print("전체 macro F1:", round(f1([r["gold"] for r in records], [r["pred"] for r in records]), 3))
print()
print("슬라이스별 성능")
for channel in sorted({r["channel"] for r in records}):
    subset = [r for r in records if r["channel"] == channel]
    score = f1([r["gold"] for r in subset], [r["pred"] for r in subset])
    print(f"  {channel:<4} n={len(subset):>2} macro F1={score:.3f}")

print()
print("오류 유형")
errors = [r for r in records if r["type"]]
for error_type, count in Counter(r["type"] for r in errors).most_common():
    print(f"  {error_type}: {count}건")
    for r in errors:
        if r["type"] == error_type:
            print(f"    '{r['text']}' gold={r['gold']} pred={r['pred']}")

print()
print("다음 행동:")
print("- '의도 혼동'은 라벨 정의서와 학습 예시를 보강합니다.")
print("- '유사 범주'는 결제·환불 경계 규칙을 명확히 하고, 애매한 건은 '기타'로 보냅니다.")
print("- '정보 부족'은 분류기가 아니라 추가 질문을 생성하는 흐름으로 처리합니다.")
