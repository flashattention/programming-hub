"""Chain-of-Thought와 자기 일관성(self-consistency).

같은 문제를 여러 번 샘플링하고 최종 답을 다수결로 고릅니다.
Mock 응답으로도 '답 추출 → 투표' 절차를 그대로 연습할 수 있습니다.
"""

import re
from collections import Counter

from hublab import llm

problem = "한 상자에 사과가 12개 있습니다. 3상자를 사고 5개를 먹었습니다. 남은 사과는 몇 개일까요?"
prompt = f"""{problem}
단계적으로 생각한 뒤 마지막 줄에 '답: 숫자' 형식으로 쓰세요."""

# 실제 모델이라면 다양한 추론 경로가 나옵니다. 여기서는 결정적으로 재현합니다.
responses = [
    "12 × 3 = 36개를 샀습니다. 36 - 5 = 31개가 남습니다.\n답: 31",
    "3상자는 36개이고 5개를 먹었으므로 31개입니다.\n답: 31",
    "12 + 3 = 15, 15 - 5 = 10개입니다.\n답: 10",
    "한 상자 12개, 세 상자 36개. 5개를 먹으면 31개.\n답: 31",
    "36개에서 5개를 빼면 31개입니다.\n답: 31",
]


def parse_answer(text):
    match = re.search(r"답\s*:\s*(-?\d+)", text)
    return int(match.group(1)) if match else None


counter = {"i": 0}


def next_mock(messages):
    i = counter["i"]
    counter["i"] += 1
    return responses[i % len(responses)]


answers = []
for trial in range(len(responses)):
    r = llm.chat(prompt, system="수학 문제를 단계적으로 푼다", mock=next_mock, temperature=0.7)
    answer = parse_answer(r.text)
    answers.append(answer)
    print(f"[시도 {trial + 1}] 답={answer}")
    print("  추론:", r.text.splitlines()[0])

votes = Counter(a for a in answers if a is not None)
winner, count = votes.most_common(1)[0]
print()
print("투표:", dict(votes))
print(f"최종 답: {winner} ({count}/{len(answers)} 표)")
print("정답 여부:", winner == 31)
print()
print("관찰:")
print("- 한 경로의 산술 실수를 다수결이 걸러 냅니다.")
print("- 모든 경로가 같은 방식으로 틀리면 투표로 고칠 수 없습니다.")
print("- 추론 과정은 그럴듯해 보여도 실제 계산과 다를 수 있어, 검증기나 도구로 확인합니다.")
