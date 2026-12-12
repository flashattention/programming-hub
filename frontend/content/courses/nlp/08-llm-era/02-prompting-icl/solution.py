"""실습: 프롬프트 구성과 응답 파싱

1. build_prompt(examples, text) -> str
2. parse_answer(text) -> str | None
3. majority_vote(answers) -> str
4. accuracy(preds, golds) -> float
"""

import re
from collections import Counter


def build_prompt(examples, text):
    blocks = [f"리뷰: {review}\n감성: {label}" for review, label in examples]
    return (
        "다음 예시처럼 리뷰의 감성을 분류하세요.\n\n"
        + "\n\n".join(blocks)
        + f"\n\n리뷰: {text}\n감성:"
    )


def parse_answer(text):
    matches = re.findall(r"답\s*:\s*([^\n]+)", text)
    if not matches:
        return None
    return matches[-1].strip().rstrip(".。")


def majority_vote(answers):
    counts = Counter(answers)
    best = max(counts.values())
    for answer in answers:
        if counts[answer] == best:
            return answer
    return ""


def accuracy(preds, golds):
    if not preds:
        return 0.0
    return sum(p == g for p, g in zip(preds, golds)) / len(golds)


if __name__ == "__main__":
    print(build_prompt([("배송이 늦어요", "부정")], "환불해 주세요"))
    print(parse_answer("계산했습니다.\n답: 31."))

# ------------------------------------------------------------------ 자가 채점
_p = build_prompt([("배송이 늦어요", "부정"), ("친절해요", "긍정")], "환불해 주세요")
assert _p.count("리뷰:") == 3, "build_prompt: 예시 2개와 질의 1개, 총 3개의 '리뷰:'가 있어야 합니다"
assert _p.count("감성:") == 3, "build_prompt: 각 리뷰에 '감성:' 줄이 있어야 합니다"
assert _p.index("배송이 늦어요") < _p.index("친절해요") < _p.index("환불해 주세요"), "build_prompt: 예시 순서와 질의 위치를 지키세요"
assert _p.strip().endswith("감성:"), "build_prompt: 질의 뒤에 '감성:'을 두어 모델이 이어 쓰게 하세요"

assert parse_answer("답: 31") == "31", "parse_answer: 기본 형식"
assert parse_answer("생각...\n답 : 긍정.") == "긍정", "parse_answer: 공백과 마침표를 제거하세요"
assert parse_answer("중간 답: 10\n최종 답: 31") == "31", "parse_answer: 마지막 답을 사용하세요"
assert parse_answer("답이 없습니다") is None, "parse_answer: 답이 없으면 None"

assert majority_vote(["긍정", "부정", "긍정"]) == "긍정", "majority_vote: 최빈값"
assert majority_vote(["부정", "긍정"]) == "부정", "majority_vote: 동률이면 먼저 등장한 값"
assert majority_vote(["중립"]) == "중립", "majority_vote: 하나면 그 값"

assert abs(accuracy(["긍정", "부정", "중립"], ["긍정", "긍정", "중립"]) - 2 / 3) < 1e-9, "accuracy: 3개 중 2개 일치"
assert accuracy([], []) == 0.0, "accuracy: 빈 입력은 0.0"

print("✅ 모든 테스트 통과!")
