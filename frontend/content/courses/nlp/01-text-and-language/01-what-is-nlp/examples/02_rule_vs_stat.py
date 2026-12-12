"""규칙 기반 vs 통계 기반: 같은 감성 분류 문제를 두 방식으로 풀어 봅니다.

- 규칙 기반: 사람이 긍정/부정 단어 목록을 직접 적는다.
- 통계 기반: 라벨이 붙은 리뷰에서 '어느 단어가 어느 라벨에 자주 나오는지'를 센다.
"""

from collections import Counter, defaultdict

from kiwipiepy import Kiwi

kiwi = Kiwi()

TRAIN = [
    ("배송이 빨라서 좋아요", "긍정"),
    ("포장이 꼼꼼하고 상품도 마음에 들어요", "긍정"),
    ("가격 대비 품질이 훌륭합니다", "긍정"),
    ("생각보다 훨씬 예쁘고 튼튼해요", "긍정"),
    ("재구매 의사 있습니다 만족해요", "긍정"),
    ("친절한 상담 덕분에 기분 좋게 샀어요", "긍정"),
    ("배송이 너무 느리고 포장도 엉망이에요", "부정"),
    ("받자마자 고장 나서 환불 요청했습니다", "부정"),
    ("사진과 달라서 실망했어요", "부정"),
    ("품질이 별로고 냄새도 심해요", "부정"),
    ("상담원이 불친절해서 기분 나빴어요", "부정"),
    ("돈이 아깝습니다 다시는 안 사요", "부정"),
]

TEST = [
    ("배송 빠르고 품질도 좋아요", "긍정"),
    ("포장이 엉망이라 실망입니다", "부정"),
    ("전혀 좋지 않아요", "부정"),          # 부정 표현 + 긍정 단어
    ("튼튼해서 만족합니다", "긍정"),
    ("냄새가 너무 심해요", "부정"),              # 규칙 목록에 없는 표현
    ("고장 없이 잘 쓰고 있어요", "긍정"),    # 부정 단어 + '없이'
]


def tokens(text: str) -> list[str]:
    """뜻을 가진 형태소(명사·동사·형용사·부사·어근)만 남긴다."""
    return [t.form for t in kiwi.tokenize(text) if t.tag[:2] in ("NN", "VV", "VA", "MA", "XR")]


# ---------------------------------------------------------------- 1) 규칙 기반
POSITIVE = {"좋", "만족", "훌륭", "예쁘", "튼튼", "빠르"}
NEGATIVE = {"느리", "엉망", "고장", "환불", "실망", "별로", "불친절", "아깝"}


def rule_classify(text: str) -> str:
    toks = tokens(text)
    score = sum(t in POSITIVE for t in toks) - sum(t in NEGATIVE for t in toks)
    return "긍정" if score >= 0 else "부정"


# ---------------------------------------------------------------- 2) 통계 기반
def train(examples):
    counts = defaultdict(Counter)  # counts[단어][라벨] = 등장 횟수
    for text, label in examples:
        for t in set(tokens(text)):
            counts[t][label] += 1
    return counts


def stat_classify(counts, text: str) -> str:
    votes = Counter()
    for t in tokens(text):
        if t in counts:
            votes[counts[t].most_common(1)[0][0]] += 1  # 그 단어가 더 자주 나온 라벨에 한 표
    if not votes or votes["긍정"] == votes["부정"]:
        return "긍정"  # 근거가 없거나 동률이면 기본값
    return votes.most_common(1)[0][0]


counts = train(TRAIN)
print("학습으로 얻은 '단어 → 라벨별 등장 횟수' 일부")
for w in ["배송", "포장", "좋", "환불", "기분"]:
    print(f"  {w:<4} {dict(counts[w])}")
print("  → '배송', '포장'은 긍정·부정 양쪽에 다 나옵니다. 사람이 감으로 고른 단어 목록에는 넣기 애매한 정보입니다.\n")

print(f"{'문장':<22}{'정답':<6}{'규칙':<6}{'통계':<6}")
rule_ok = stat_ok = 0
for text, gold in TEST:
    r, s = rule_classify(text), stat_classify(counts, text)
    rule_ok += r == gold
    stat_ok += s == gold
    print(f"{text:<22}{gold:<6}{r + ('' if r == gold else ' ✗'):<6}{s + ('' if s == gold else ' ✗'):<6}")
print(f"\n정확도  규칙: {rule_ok}/{len(TEST)}   통계: {stat_ok}/{len(TEST)}")
print("\n관찰")
print("- 두 방식 모두 '전혀 좋지 않아요', '고장 없이'처럼 단어의 뜻이 뒤집히는 문장에서 틀립니다.")
print("- 단어를 '세는' 것만으로는 어순과 문맥을 볼 수 없기 때문입니다. 이 한계가 이후 신경망·어텐션으로 이어집니다.")
print("- '냄새가 너무 심해요'는 규칙 목록에 없는 표현이라 규칙이 놓쳤지만, 통계는 학습 데이터에서 배웠습니다.")
print("  규칙은 사람이 목록을 고쳐야 좋아지고, 통계는 데이터를 더 모으면 좋아집니다.")
