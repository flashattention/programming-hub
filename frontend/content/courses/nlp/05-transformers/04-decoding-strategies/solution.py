"""실습: 디코딩 전략 (TODO를 채우세요)

구현할 함수 (모두 torch 1차원 텐서를 다룹니다)
1. greedy(logits) -> int
2. beam_search(logits_fn, beam_width, max_len) -> (tokens: list[int], score: float)
   - logits_fn(prefix: list[int]) -> 다음 토큰 로짓 (1차원).
   - 누적 로그 확률이 높은 beam_width 개를 유지하며 max_len 스텝 탐색.
   - 동점이면 토큰 순서가 사전순으로 앞선 쪽을 먼저 두어 결정적으로 만드세요.
3. apply_temperature(logits, temperature)
   - temperature > 0 이면 logits / temperature.
   - temperature <= 0 이면 argmax 위치만 0, 나머지는 -inf 인 원-핫 로짓.
4. top_k_filter(logits, k)
   - 상위 k개만 원래 값을 남기고 나머지는 -inf.
5. top_p_filter(logits, p)
   - 확률 내림차순 누적이 p를 넘기 전까지 남깁니다. 최소 1개는 남깁니다.
6. repetition_penalty(logits, recent_ids, rho=1.2)
   - 최근 토큰의 양의 로짓은 /rho, 0 이하 로짓은 *rho. 나머지는 그대로.
"""

import torch


def greedy(logits):
    return int(logits.argmax())


def beam_search(logits_fn, beam_width, max_len):
    beams = [([], 0.0)]
    for _ in range(max_len):
        candidates = []
        for prefix, score in beams:
            logp = torch.log_softmax(logits_fn(prefix), dim=-1)
            for i in range(logp.numel()):
                candidates.append((prefix + [i], score + float(logp[i])))
        candidates.sort(key=lambda x: (-x[1], x[0]))
        beams = candidates[:beam_width]
    return beams[0]


def apply_temperature(logits, temperature):
    if temperature <= 0:
        out = torch.full_like(logits, float("-inf"))
        out[int(logits.argmax())] = 0.0
        return out
    return logits / temperature


def top_k_filter(logits, k):
    if k >= logits.numel():
        return logits.clone()
    values, indices = torch.topk(logits, k)
    out = torch.full_like(logits, float("-inf"))
    out[indices] = values
    return out


def top_p_filter(logits, p):
    sorted_logits, sorted_idx = torch.sort(logits, descending=True)
    probs = torch.softmax(sorted_logits, dim=-1)
    cumulative = torch.cumsum(probs, dim=-1)
    keep = (cumulative - probs) < p
    keep[0] = True
    out = torch.full_like(logits, float("-inf"))
    out[sorted_idx[keep]] = logits[sorted_idx[keep]]
    return out


def repetition_penalty(logits, recent_ids, rho=1.2):
    out = logits.clone()
    for i in set(recent_ids):
        if out[i] > 0:
            out[i] = out[i] / rho
        else:
            out[i] = out[i] * rho
    return out


if __name__ == "__main__":
    logits = torch.tensor([1.0, 3.0, 2.0, 0.5])
    print("greedy:", greedy(logits))
    print("top-k:", top_k_filter(logits, 2))
    print("top-p:", top_p_filter(logits, 0.8))

# ------------------------------------------------------------------ 자가 채점
_logits = torch.tensor([0.2, 2.5, -1.0, 1.0])
assert greedy(_logits) == 1, "greedy: 가장 큰 로짓의 인덱스를 반환하세요"
assert greedy(torch.tensor([-5.0, -2.0, -3.0])) == 1, "greedy: 음수 로짓도 argmax"

_TABLE = {
    (): torch.log(torch.tensor([0.4, 0.5, 0.1])),
    (0,): torch.log(torch.tensor([0.05, 0.05, 0.9])),
    (1,): torch.log(torch.tensor([0.5, 0.3, 0.2])),
    (2,): torch.log(torch.tensor([0.2, 0.3, 0.5])),
}


def _fn(prefix):
    return _TABLE[tuple(prefix)]


def _brute():
    best = (-1e9, None)
    for a in range(3):
        for b in range(3):
            lp = _fn([])[a] + _fn([a])[b]
            if float(lp) > best[0]:
                best = (float(lp), [a, b])
    return best


_best_score, _best_tokens = _brute()
_tokens, _score = beam_search(_fn, 3, 2)
assert _tokens == _best_tokens, f"beam_search: 전역 최적 {_best_tokens} 를 찾아야 합니다. 현재 {_tokens}"
assert abs(_score - _best_score) < 1e-6, f"beam_search: 누적 로그 확률 {_best_score:.4f} 와 일치해야 합니다"

_t1, _s1 = beam_search(_fn, 1, 2)
assert _t1 == [1, 0], f"beam_search: width=1 은 greedy 처럼 동작해야 합니다. 현재 {_t1}"

_T = apply_temperature(_logits, 2.0)
assert torch.allclose(_T, _logits / 2.0), "apply_temperature: logits / temperature"
assert greedy(apply_temperature(_logits, 0.0)) == 1, "apply_temperature: 0 이하면 argmax"
assert torch.isfinite(apply_temperature(_logits, 0.0)).sum() == 1, \
    "apply_temperature: 0 이하면 argmax 위치만 유한한 원-핫"

_k = top_k_filter(_logits, 2)
assert torch.isfinite(_k).sum() == 2, "top_k_filter: 정확히 k개만 유한해야 합니다"
assert set(torch.topk(_logits, 2).indices.tolist()) == set(torch.isfinite(_k).nonzero().flatten().tolist()), \
    "top_k_filter: 상위 k개의 위치를 남겨야 합니다"
assert torch.allclose(torch.softmax(_k, -1).sum(), torch.tensor(1.0)), "top_k_filter: softmax 합은 1"
assert torch.equal(top_k_filter(_logits, 10), _logits), "top_k_filter: k가 어휘보다 크면 그대로"

_p = torch.log(torch.tensor([0.5, 0.3, 0.15, 0.05]))
assert torch.isfinite(top_p_filter(_p, 0.8)).sum() == 2, "top_p_filter: p=0.8 이면 상위 2개"
assert torch.isfinite(top_p_filter(_p, 0.95)).sum() == 3, "top_p_filter: p=0.95 이면 상위 3개"
assert torch.isfinite(top_p_filter(_p, 0.5)).sum() == 1, "top_p_filter: 최소 1개는 남겨야 합니다"
assert torch.allclose(top_p_filter(_p, 0.8).max(), _p.max()), "top_p_filter: 남긴 로짓 값은 그대로"

_rep = repetition_penalty(torch.tensor([2.0, -1.0, 0.5, 3.0]), [0, 1, 2], rho=2.0)
assert torch.allclose(_rep, torch.tensor([1.0, -2.0, 0.25, 3.0])), \
    "repetition_penalty: 양수는 /rho, 0 이하는 *rho, 나머지는 그대로"
assert torch.equal(repetition_penalty(_logits, [0, 1], rho=1.0), _logits), "repetition_penalty: rho=1은 변화 없음"

print("✅ 모든 테스트 통과!")
