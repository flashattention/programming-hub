"""T5식 스팬 손상 복원을 단순화해 구현합니다.

연속된 토큰 구간을 센티널 토큰으로 바꾸고, 정답에는
'센티널 + 원래 구간 토큰'을 이어 붙인 뒤 마지막 센티널로 끝냅니다.
"""

TOKENS = ["고객", "이", "배송", "지연", "을", "문의", "했", "습니다", "환불", "을", "요청"]


def span_corruption(tokens, sentinels, span_len=3):
    inputs, target = [], []
    n_spans = (len(tokens) + span_len - 1) // span_len
    if len(sentinels) < n_spans + 1:
        raise ValueError("센티널이 부족합니다")
    for s in range(n_spans):
        span = tokens[s * span_len:(s + 1) * span_len]
        inputs.append(f"<extra_id_{s}>")
        target.append(f"<extra_id_{s}>")
        target.extend(span)
    inputs.extend(tokens[n_spans * span_len:])
    target.append(f"<extra_id_{n_spans}>")
    return inputs, target


sentinels = [f"<extra_id_{i}>" for i in range(20)]
inp, tgt = span_corruption(TOKENS, sentinels, span_len=3)

print("원문:", " ".join(TOKENS))
print("입력:", " ".join(inp))
print("정답:", " ".join(tgt))
print("\n입력 길이:", len(inp), "정답 길이:", len(tgt))

# 복원 대상 확인: 입력에 없는 원문 토큰이 정답에 있는가
n_spans = (len(TOKENS) + 3 - 1) // 3
removed = [t for s in range(n_spans) for t in TOKENS[s * 3:(s + 1) * 3]]
print("입력에서 제거된 토큰:", removed)
print("정답이 모든 제거 토큰을 포함하는가:", all(t in tgt for t in removed))
print("정답이 센티널로 끝나는가:", tgt[-1].startswith("<extra_id_"))

print("\n스팬 길이를 1로 바꾸면 개별 토큰 손상에 가까워집니다.")
inp2, tgt2 = span_corruption(TOKENS, sentinels, span_len=1)
print("입력:", " ".join(inp2))
print("정답:", " ".join(tgt2))
