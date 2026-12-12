"""실습: BERT MLM 마스킹과 T5 스팬 손상 (TODO를 채우세요)

구현할 것
1. mlm_mask(tokens, vocab_size, rng, mask_prob=0.15, mask_id=1, special_ids=())
   -> (inputs, labels)
   - tokens: 1차원 정수 배열, rng: numpy Generator.
   - special_ids 에 포함된 토큰은 절대 선택하지 않습니다.
   - 선택된 위치: labels[i] = 원래 토큰, 나머지 labels[i] = -100.
   - 선택된 토큰의 80%는 mask_id, 10%는 무작위 토큰(원래 토큰과 다르게),
     10%는 그대로 둡니다.
2. span_corruption(tokens, sentinels, span_len=3) -> (inputs, target)
   - tokens 를 span_len 개씩 연속 구간으로 나눕니다.
   - 각 구간을 sentinels[s] 로 바꿔 inputs 에 넣고,
     target 에는 sentinels[s] + 원래 구간 토큰들을 이어 붙입니다.
   - 마지막에 sentinels[n_spans] 를 target 끝에 붙입니다.
   - sentinels 가 n_spans+1 개보다 적으면 ValueError.

두 함수 모두 리스트 또는 numpy 배열을 반환하면 됩니다.
"""

import numpy as np


def mlm_mask(tokens, vocab_size, rng, mask_prob=0.15, mask_id=1, special_ids=()):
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


def span_corruption(tokens, sentinels, span_len=3):
    n_spans = (len(tokens) + span_len - 1) // span_len
    if len(sentinels) < n_spans + 1:
        raise ValueError("센티널이 부족합니다")
    inputs, target = [], []
    for s in range(n_spans):
        span = list(tokens[s * span_len:(s + 1) * span_len])
        inputs.append(sentinels[s])
        target.append(sentinels[s])
        target.extend(span)
    inputs.extend(list(tokens[n_spans * span_len:]))
    target.append(sentinels[n_spans])
    return inputs, target


if __name__ == "__main__":
    toks = np.array([2, 10, 11, 12, 13, 3])
    inp, lab = mlm_mask(toks, 50, np.random.default_rng(0), special_ids={2, 3})
    print("입력:", inp.tolist())
    print("라벨:", lab.tolist())
    print("스팬:", span_corruption([1, 2, 3, 4], [f"<s{i}>" for i in range(5)], 2))

# ------------------------------------------------------------------ 자가 채점
_rng = np.random.default_rng(0)
_tokens = np.array([2] + list(_rng.integers(4, 50, size=200)) + [3])
_inp, _lab = mlm_mask(_tokens, 50, np.random.default_rng(1), special_ids={2, 3})
assert _inp.shape == _tokens.shape and _lab.shape == _tokens.shape, "mlm_mask: 입력과 같은 모양"
assert _inp[0] == 2 and _inp[-1] == 3, "mlm_mask: 특수 토큰은 바꾸지 마세요"
assert _lab[0] == -100 and _lab[-1] == -100, "mlm_mask: 특수 토큰 위치의 라벨은 -100"
_sel = _lab != -100
assert 0.10 < _sel.mean() < 0.20, f"mlm_mask: 선택 비율이 15% 근처여야 합니다. 현재 {_sel.mean():.3f}"
assert np.array_equal(_lab[_sel], _tokens[_sel]), "mlm_mask: 선택된 위치의 라벨은 원래 토큰"
assert np.all(_lab[~_sel] == -100), "mlm_mask: 선택되지 않은 위치의 라벨은 -100"
assert np.any(_inp[_sel] == 1), "mlm_mask: [MASK] 토큰이 있어야 합니다"
_others = _inp[_sel] != 1
assert np.any(_inp[_sel][_others] != _tokens[_sel][_others]), \
    "mlm_mask: 무작위 대체가 최소 한 번은 있어야 합니다"

_inp2, _lab2 = mlm_mask(_tokens, 50, np.random.default_rng(1), special_ids={2, 3})
assert np.array_equal(_inp, _inp2) and np.array_equal(_lab, _lab2), "mlm_mask: 같은 시드면 같은 결과"

_big = np.array(list(_rng.integers(4, 50, size=5000)))
_big_in, _big_lab = mlm_mask(_big, 50, np.random.default_rng(2))
_bsel = _big_lab != -100
assert 0.145 < _bsel.mean() < 0.155, "mlm_mask: 큰 표본에서 선택 비율은 약 0.15"
assert 0.75 < (_big_in[_bsel] == 1).mean() < 0.85, "mlm_mask: 선택된 토큰의 약 80%가 [MASK]"

_sent = [f"<s{i}>" for i in range(10)]
_toks = list(range(11))
_inp, _tgt = span_corruption(_toks, _sent, span_len=3)
assert _inp == ["<s0>", "<s1>", "<s2>", "<s3>"], f"span_corruption: 입력은 센티널 4개여야 합니다. 현재 {_inp}"
assert _tgt == ["<s0>", 0, 1, 2, "<s1>", 3, 4, 5, "<s2>", 6, 7, 8, "<s3>", 9, 10, "<s4>"], \
    "span_corruption: 정답은 센티널 + 원래 구간 토큰 + 마지막 센티널"
assert _tgt[-1] == "<s4>", "span_corruption: 정답은 마지막 센티널로 끝나야 합니다"

_inp1, _tgt1 = span_corruption([1, 2, 3], _sent, span_len=1)
assert _inp1 == ["<s0>", "<s1>", "<s2>"], "span_corruption: span_len=1 이면 토큰마다 센티널"
assert _tgt1 == ["<s0>", 1, "<s1>", 2, "<s2>", 3, "<s3>"], "span_corruption: span_len=1 정답"

try:
    span_corruption([1, 2, 3, 4], ["<s0>", "<s1>"], span_len=2)
    raise AssertionError("span_corruption: 센티널이 부족하면 ValueError 를 내야 합니다")
except ValueError:
    pass

print("✅ 모든 테스트 통과!")
