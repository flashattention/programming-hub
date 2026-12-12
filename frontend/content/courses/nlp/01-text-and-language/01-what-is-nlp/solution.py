"""실습: 고객 문의 의도 분류기를 '규칙'과 '통계' 두 방식으로 만들기

쇼핑몰 고객 문의를 "배송" / "환불" / "결제" / "기타" 로 분류합니다.
토큰화는 단순하게 공백 기준(text.split())으로 합니다.

1. rule_classify(text)
   - RULES 의 키워드가 문의에 '부분 문자열'로 들어 있으면 그 라벨을 반환합니다.
   - RULES 에 적힌 순서대로 검사해, 먼저 맞는 라벨을 반환합니다(우선순위).
   - 어느 키워드도 없으면 "기타".
2. train(examples)
   - examples: [(문의, 라벨), ...]
   - 반환: {단어: Counter({라벨: 그 단어가 나온 문의 수})}
   - 한 문의 안에 같은 단어가 여러 번 나와도 1번으로 셉니다.
3. stat_classify(model, text)
   - 문의의 각 단어(중복 포함)가 '자기가 가장 자주 나온 라벨'에 한 표씩 던집니다.
     (한 단어의 라벨별 횟수가 동률이면 그 단어는 투표하지 않습니다.)
   - 학습 때 못 본 단어는 무시합니다.
   - 표가 가장 많은 라벨을 반환합니다. 표가 하나도 없거나 1등이 동률이면 "기타".
4. accuracy(preds, golds): 맞은 비율(0.0 ~ 1.0)
"""

from collections import Counter

RULES = {
    "환불": ["환불", "반품", "취소"],
    "결제": ["결제", "카드", "입금"],
    "배송": ["배송", "택배", "도착"],
}

TRAIN = [
    ("배송 언제 도착 하나요", "배송"),
    ("택배 기사님 연락 이 안 돼요", "배송"),
    ("주문 한 지 일주일 인데 아직 안 왔어요", "배송"),
    ("송장 번호 조회 가 안 돼요", "배송"),
    ("환불 처리 언제 되나요", "환불"),
    ("상품 이 마음 에 안 들어서 반품 하고 싶어요", "환불"),
    ("주문 취소 했는데 돈 이 안 들어왔어요", "환불"),
    ("사이즈 가 안 맞아서 돌려보내고 싶어요", "환불"),
    ("카드 결제 가 두 번 됐어요", "결제"),
    ("무통장 입금 했는데 확인 이 안 돼요", "결제"),
    ("할부 개월 수 변경 가능 한가요", "결제"),
    ("영수증 발급 은 어디서 하나요", "결제"),
]


def rule_classify(text: str) -> str:
    for label, keywords in RULES.items():
        if any(kw in text for kw in keywords):
            return label
    return "기타"


def train(examples: list[tuple[str, str]]) -> dict[str, Counter]:
    model: dict[str, Counter] = {}
    for text, label in examples:
        for word in set(text.split()):
            model.setdefault(word, Counter())[label] += 1
    return model


def stat_classify(model: dict[str, Counter], text: str) -> str:
    votes: Counter = Counter()
    for word in text.split():
        if word not in model:
            continue
        ranked = model[word].most_common()
        if len(ranked) > 1 and ranked[0][1] == ranked[1][1]:
            continue  # 이 단어는 어느 라벨의 증거도 아니다
        votes[ranked[0][0]] += 1
    ranked = votes.most_common()
    if not ranked or (len(ranked) > 1 and ranked[0][1] == ranked[1][1]):
        return "기타"
    return ranked[0][0]


def accuracy(preds: list[str], golds: list[str]) -> float:
    return sum(p == g for p, g in zip(preds, golds)) / len(golds)


if __name__ == "__main__":
    model = train(TRAIN)
    for q in ["송장 조회 가 안 돼요", "돈 이 아직 안 들어왔어요", "배송 전 인데 취소 하고 싶어요"]:
        print(f"{q:<24} 규칙={rule_classify(q):<4} 통계={stat_classify(model, q)}")

# ------------------------------------------------------------------ 자가 채점
assert rule_classify("환불 해 주세요") == "환불", "rule_classify: '환불' 키워드가 있으면 '환불'을 반환해야 합니다"
assert rule_classify("택배가 안 와요") == "배송", "rule_classify: 키워드는 부분 문자열로 찾습니다('택배가' 안의 '택배')"
assert rule_classify("배송 전인데 취소할게요") == "환불", "rule_classify: RULES 순서가 우선순위입니다(환불이 배송보다 먼저)"
assert rule_classify("카드로 결제했는데 배송은 언제 되나요") == "결제", "rule_classify: 여러 라벨이 맞으면 RULES 에서 먼저 나오는 라벨"
assert rule_classify("회원 탈퇴는 어떻게 하나요") == "기타", "rule_classify: 키워드가 없으면 '기타'"

_m = train([("a b b", "X"), ("a c", "Y"), ("a d", "Y"), ("b e", "Y"), ("e", "X")])
assert isinstance(_m, dict) and set(_m) == {"a", "b", "c", "d", "e"}, "train: 모든 단어가 키로 들어 있어야 합니다"
assert _m["a"] == Counter({"Y": 2, "X": 1}), "train: 단어별로 '그 단어가 나온 문의 수'를 라벨마다 셉니다"
assert _m["b"] == Counter({"X": 1, "Y": 1}), "train: 한 문의 안의 중복 단어는 1번만 셉니다('a b b' 의 b)"

assert stat_classify(_m, "a") == "Y", "stat_classify: 단어는 자기가 가장 자주 나온 라벨에 투표합니다"
assert stat_classify(_m, "b e") == "기타", "stat_classify: 라벨별 횟수가 동률인 단어(b, e)는 투표하지 않습니다"
assert stat_classify(_m, "zzz") == "기타", "stat_classify: 못 본 단어뿐이면 '기타'"
_m2 = train([("p", "X"), ("q", "Y"), ("r", "Y")])
assert stat_classify(_m2, "p q") == "기타", "stat_classify: 1등 라벨이 동률이면 '기타'"
assert stat_classify(_m2, "p p q") == "X", "stat_classify: 같은 단어가 두 번 나오면 두 표입니다"
assert stat_classify(_m2, "p q r zzz") == "Y", "stat_classify: 표가 가장 많은 라벨을 반환합니다"

_model = train(TRAIN)
assert stat_classify(_model, "송장 조회 가 안 돼요") == "배송", "stat_classify: 키워드 규칙에 없는 '송장'도 데이터에서 배워야 합니다"
assert stat_classify(_model, "영수증 발급 해 주세요") == "결제", "stat_classify: '영수증', '발급'은 결제 문의에서 배운 단어입니다"
assert rule_classify("송장 조회 가 안 돼요") == "기타", "rule_classify: 규칙에 없는 표현은 '기타'가 됩니다"

assert accuracy(["a", "b", "c", "d"], ["a", "b", "x", "d"]) == 0.75, "accuracy: 맞은 개수 / 전체 개수"
assert accuracy(["a"], ["b"]) == 0.0, "accuracy: 하나도 못 맞히면 0.0"
print("✅ 모든 테스트 통과!")
