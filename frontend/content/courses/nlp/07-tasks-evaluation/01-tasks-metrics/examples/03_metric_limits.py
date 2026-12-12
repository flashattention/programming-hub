"""지표의 한계: 높은 점수가 좋은 답을 보장하지 않는 경우.

부정어 하나, 숫자 하나가 의미를 뒤집지만 n-gram 지표는 이를 잘 잡지 못합니다.
또한 요약이 길어지면 ROUGE 재현율이 올라가는 편향도 확인합니다.
"""

from collections import Counter


def token_f1(candidate, reference):
    c = Counter(candidate.split())
    r = Counter(reference.split())
    overlap = sum((c & r).values())
    precision = overlap / sum(c.values()) if c else 0.0
    recall = overlap / sum(r.values()) if r else 0.0
    return 2 * precision * recall / (precision + recall) if overlap else 0.0


def rouge_recall(candidate, reference):
    c = Counter(candidate.split())
    r = Counter(reference.split())
    overlap = sum((c & r).values())
    return overlap / sum(r.values()) if r else 0.0


cases = [
    (
        "부정어 누락",
        "배송이 늦었습니다",
        "배송이 늦지 않았습니다",
    ),
    (
        "숫자 오류",
        "환불 금액은 12000원입니다",
        "환불 금액은 21000원입니다",
    ),
    (
        "주체 뒤바뀜",
        "고객이 상담원에게 환불을 요청했습니다",
        "상담원이 고객에게 환불을 요청했습니다",
    ),
]

print("=== 의미가 다른데도 높은 어휘 겹침 ===")
for name, reference, candidate in cases:
    print(f"{name:<10} token F1={token_f1(candidate, reference):.3f}")

print()
print("=== 길이 편향 ===")
reference = "배송이 늦어 환불했습니다"
short = "배송이 늦어 환불했습니다"
long = "배송이 늦어 환불했습니다 추가로 상담원이 사과했고 쿠폰을 주었으며 재배송은 취소되었습니다"
print("짧은 요약 ROUGE recall:", round(rouge_recall(short, reference), 3))
print("긴 요약   ROUGE recall:", round(rouge_recall(long, reference), 3))
print("→ 참조에 없는 내용을 덧붙여도 재현율은 1.0입니다. 정밀도와 사실성을 함께 봐야 합니다.")

print()
print("=== 실무 원칙 ===")
print("1. 자동 지표는 후보를 거르는 용도로 쓰고, 최종 판단은 사람이 한다.")
print("2. 숫자·날짜·고유명사는 별도 규칙으로 정확히 검사한다.")
print("3. 지표별 신뢰구간을 계산해 작은 차이를 과대 해석하지 않는다.")
print("4. LLM 심사자를 쓸 때는 사람 라벨과의 일치도(카파)를 먼저 확인한다.")
