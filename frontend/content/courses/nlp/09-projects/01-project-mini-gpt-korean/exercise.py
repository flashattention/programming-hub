"""실습: 미니 GPT의 마스크·top-k·생성 루프 (TODO를 채우세요)

1. causal_mask(seq_len) -> torch.BoolTensor (T, T)
   - 미래 토큰을 가리는 마스크. True 는 '볼 수 없음'(대각선 위), False 는 허용.
2. top_k_filter(logits, k) -> torch.Tensor
   - 마지막 차원에서 상위 k개만 남기고 나머지를 -inf 로 바꾼 새 텐서
   - k <= 0 이거나 k >= 어휘 수면 원본 복사본을 반환
3. generate(model, idx, max_new_tokens, block_size, temperature=1.0, top_k=None)
   -> torch.Tensor (1, T + max_new_tokens)
   - 매 단계 idx[:, -block_size:] 를 모델에 넣고 마지막 위치 logits 사용
   - temperature 로 나누고, top_k 가 있으면 필터링, softmax 후 multinomial 샘플
   - 샘플 토큰을 idx 뒤에 붙임
"""

import torch
import torch.nn.functional as F


def causal_mask(seq_len):
    # TODO: (T,T) bool 마스크를 만드세요.
    return torch.zeros(seq_len, seq_len, dtype=torch.bool)


def top_k_filter(logits, k):
    # TODO: 상위 k개만 남기세요.
    return logits.clone()


def generate(model, idx, max_new_tokens, block_size, temperature=1.0, top_k=None):
    # TODO: 자기회귀 생성 루프를 구현하세요.
    return idx


if __name__ == "__main__":
    print(causal_mask(4).int())
    print(top_k_filter(torch.tensor([[1.0, 2.0, 3.0, 4.0]]), 2))

# ------------------------------------------------------------------ 자가 채점
_mask = causal_mask(4)
assert _mask.shape == (4, 4) and _mask.dtype == torch.bool, "causal_mask: (T,T) bool"
assert not _mask[0, 0] and _mask[0, 3], "causal_mask: 대각선은 허용, 위쪽은 차단"
assert not _mask[2, 0] and not _mask[2, 1], "causal_mask: 아래쪽(과거)은 허용"
_expected = torch.tensor([[False, True, True, True], [False, False, True, True], [False, False, False, True], [False, False, False, False]])
assert _mask.equal(_expected), "causal_mask: 엄격한 상삼각만 True"

_logits = torch.tensor([[1.0, 2.0, 3.0, 4.0]])
_filtered = top_k_filter(_logits, 2)
assert torch.isinf(_filtered[0, 0]) and torch.isinf(_filtered[0, 1]), "top_k_filter: 하위 k개는 -inf"
assert torch.isfinite(_filtered[0, 2]) and torch.isfinite(_filtered[0, 3]), "top_k_filter: 상위 k개는 유지"
assert top_k_filter(_logits, 0).equal(_logits), "top_k_filter: k<=0 이면 원본"
assert top_k_filter(_logits, 4).equal(_logits), "top_k_filter: k>=어휘 수면 원본"
assert _logits[0, 0] == 1.0, "top_k_filter: 원본을 수정하지 마세요"


class Dummy(torch.nn.Module):
    def __init__(self, vocab=5):
        super().__init__()
        self.vocab = vocab
        self.seen = []

    def forward(self, idx):
        self.seen.append(idx.shape[1])
        logits = torch.full((1, idx.shape[1], self.vocab), -10.0)
        logits[:, :, 2] = 10.0
        return logits


_model = Dummy()
_out = generate(_model, torch.tensor([[0]]), max_new_tokens=3, block_size=8, temperature=1.0)
assert _out.shape == (1, 4), "generate: 시작 1 + 새 토큰 3"
assert _out[0, 0].item() == 0, "generate: 시작 토큰을 유지하세요"
assert _out[0, 1:].tolist() == [2, 2, 2], "generate: 모델이 예측한 토큰을 이어 붙이세요"

_model2 = Dummy()
generate(_model2, torch.tensor([[0, 1, 2, 3, 4]]), max_new_tokens=1, block_size=3)
assert max(_model2.seen) <= 3, "generate: block_size 로 문맥을 잘라야 합니다"

_model3 = Dummy()
_out3 = generate(_model3, torch.tensor([[0]]), max_new_tokens=2, block_size=8, temperature=1e-6, top_k=1)
assert _out3.shape == (1, 3) and _out3[0, 1:].tolist() == [2, 2], "generate: top_k=1 은 greedy 와 같아야 합니다"

print("✅ 모든 테스트 통과!")
