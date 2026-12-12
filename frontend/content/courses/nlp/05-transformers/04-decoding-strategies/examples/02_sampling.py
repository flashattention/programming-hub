"""temperature, top-k, top-p가 다음 토큰 분포를 어떻게 바꾸는지 비교합니다.

하나의 고정 로짓 벡터에 필터를 적용하고, 후보 수·엔트로피·샘플 분포를 출력합니다.
"""

import numpy as np
import torch

torch.manual_seed(0)

LOGITS = torch.tensor([2.4, 1.8, 1.1, 0.7, 0.2, -0.3, -1.0, -2.0])
NAMES = ["배송", "환불", "결제", "쿠폰", "주소", "회원", "상품", "기타"]


def show(tag, logits, n_samples=2000):
    probs = torch.softmax(logits, dim=-1)
    finite = torch.isfinite(logits)
    p = probs[finite]
    entropy = float(-(p * torch.log(p + 1e-12)).sum())
    g = torch.Generator().manual_seed(0)
    samples = torch.multinomial(probs, n_samples, replacement=True, generator=g)
    counts = torch.bincount(samples, minlength=len(logits)).float() / n_samples
    top = counts.topk(3)
    names = [f"{NAMES[i]}:{float(v):.2f}" for v, i in zip(top.values, top.indices)]
    print(f"{tag:22s} 후보 {int(finite.sum())}  엔트로피 {entropy:.3f}  상위 {names}")


print("원본 로짓:", LOGITS.tolist())
show("원본", LOGITS)

print("\n=== temperature ===")
for t in (0.5, 1.0, 1.5):
    show(f"T={t}", LOGITS / t)

print("\n=== top-k ===")
for k in (1, 3, 5):
    values, idx = torch.topk(LOGITS, k)
    filtered = torch.full_like(LOGITS, float("-inf"))
    filtered[idx] = values
    show(f"top-k={k}", filtered)


def top_p(logits, p):
    sorted_logits, sorted_idx = torch.sort(logits, descending=True)
    probs = torch.softmax(sorted_logits, dim=-1)
    cumulative = torch.cumsum(probs, dim=-1)
    keep = (cumulative - probs) < p
    keep[0] = True
    out = torch.full_like(logits, float("-inf"))
    out[sorted_idx[keep]] = logits[sorted_idx[keep]]
    return out


print("\n=== top-p ===")
for p in (0.5, 0.8, 0.95):
    show(f"top-p={p}", top_p(LOGITS, p))
