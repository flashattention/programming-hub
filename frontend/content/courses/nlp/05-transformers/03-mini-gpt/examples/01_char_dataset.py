"""문자 단위 데이터셋과 슬라이딩 윈도.

1) 어휘 크기와 인코딩/디코딩
2) 입력과 한 칸 이동한 정답
3) 배치 모양과 각 위치의 학습 신호 수
"""

import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from corpus import TEXT, build_vocab, decode, encode

chars, stoi, itos = build_vocab()
data = torch.tensor(encode(TEXT, stoi), dtype=torch.long)

print("말뭉치 길이:", len(TEXT))
print("어휘 크기:", len(chars))
print("어휘:", "".join(chars))
print("앞 60자:", TEXT[:60])
print("인코딩 앞 20개:", data[:20].tolist())
print("다시 디코딩:", decode(data[:20].tolist(), itos))

BLOCK = 24
N = len(data) - BLOCK
X = torch.stack([data[i:i + BLOCK] for i in range(N)])
Y = torch.stack([data[i + 1:i + 1 + BLOCK] for i in range(N)])
print("\n윈도 수:", len(X), "입력 모양:", tuple(X.shape), "정답 모양:", tuple(Y.shape))
print("첫 입력:", decode(X[0].tolist(), itos))
print("첫 정답:", decode(Y[0].tolist(), itos))
print("정답이 한 칸 이동했는가:", torch.equal(X[0, 1:], Y[0, :-1]))

g = torch.Generator().manual_seed(0)
batch_idx = torch.randint(0, len(X), (4,), generator=g)
print("\n배치 입력 모양:", tuple(X[batch_idx].shape))
print("배치 정답 모양:", tuple(Y[batch_idx].shape))
print("한 배치의 학습 신호 수:", X[batch_idx].numel())
for i in batch_idx.tolist()[:2]:
    print("  ", decode(X[i].tolist(), itos))
