"""BERT식 MLM 마스킹을 numpy로 구현합니다.

- 특수 토큰은 마스킹하지 않음
- 선택된 토큰의 80%는 [MASK], 10%는 무작위, 10%는 유지
- 라벨은 선택된 위치만 원래 토큰, 나머지는 -100
"""

import numpy as np

rng = np.random.default_rng(0)

MASK_ID, CLS_ID, SEP_ID, PAD_ID = 1, 2, 3, 0
SPECIAL = {MASK_ID, CLS_ID, SEP_ID, PAD_ID}
VOCAB = 50

# 0은 패딩, 1은 마스크, 2는 CLS, 3은 SEP, 4 이상은 일반 토큰
tokens = np.array([CLS_ID] + list(rng.integers(4, VOCAB, size=18)) + [SEP_ID])


def mlm_mask(tokens, vocab_size, rng, mask_prob=0.15, mask_id=MASK_ID, special_ids=SPECIAL):
    labels = np.full(len(tokens), -100, dtype=np.int64)
    inputs = np.array(tokens, dtype=np.int64)
    for i, tok in enumerate(tokens):
        if tok in special_ids or rng.random() >= mask_prob:
            continue
        labels[i] = tok
        r = rng.random()
        if r < 0.8:
            inputs[i] = mask_id
        elif r < 0.9:
            rand = int(rng.integers(vocab_size))
            inputs[i] = rand if rand != tok else (rand + 1) % vocab_size
    return inputs, labels


inputs, labels = mlm_mask(tokens, VOCAB, np.random.default_rng(42))

print("원문 토큰:", tokens.tolist())
print("입력 토큰:", inputs.tolist())
print("라벨     :", labels.tolist())
print("\n선택된 위치:", np.flatnonzero(labels != -100).tolist())
print("선택 비율:", round(float((labels != -100).mean()), 3), "(특수 토큰 제외 효과로 0.15보다 낮음)")

print("\n변환 유형별 개수:")
masked = [i for i in range(len(tokens)) if labels[i] != -100 and inputs[i] == MASK_ID]
randomized = [i for i in range(len(tokens)) if labels[i] != -100 and inputs[i] not in (MASK_ID, labels[i])]
kept = [i for i in range(len(tokens)) if labels[i] != -100 and inputs[i] == labels[i]]
print(f"  [MASK] {len(masked)}  무작위 {len(randomized)}  유지 {len(kept)}")

print("\n특수 토큰이 바뀌었는가:",
      any(inputs[i] != tokens[i] for i in range(len(tokens)) if tokens[i] in SPECIAL))
print("라벨이 -100인 위치는 손실에서 제외됩니다.")

# 큰 표본으로 비율 확인
big = np.array([CLS_ID] + list(rng.integers(4, VOCAB, size=5000)) + [SEP_ID])
big_in, big_lab = mlm_mask(big, VOCAB, np.random.default_rng(7))
sel = big_lab != -100
print("\n큰 표본 선택 비율:", round(float(sel.mean()), 4))
print("선택된 토큰 중 [MASK] 비율:", round(float((big_in[sel] == MASK_ID).mean()), 3))
