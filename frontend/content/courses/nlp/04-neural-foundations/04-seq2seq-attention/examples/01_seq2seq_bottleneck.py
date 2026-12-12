"""어텐션 없는 seq2seq의 병목.

숫자 시퀀스를 뒤집는 과제를 길이 4와 8로 학습한다.
인코더의 마지막 은닉 상태 하나만 디코더에 넘기므로,
길이가 길어지면 정보가 병목을 통과하지 못해 정확도가 떨어진다.
"""

import numpy as np
import torch
import torch.nn as nn

torch.manual_seed(0)
rng = np.random.default_rng(0)
PAD, SOS, EOS = 0, 1, 2
V, EMB, H = 8, 16, 32


def make_data(n, T):
    xs, ys = [], []
    for _ in range(n):
        seq = rng.integers(3, 8, size=T)
        xs.append(seq)
        ys.append([SOS] + list(seq[::-1]) + [EOS])
    return torch.tensor(np.array(xs)), torch.tensor(np.array(ys))


class Seq2Seq(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = nn.Embedding(V, EMB, padding_idx=PAD)
        self.enc = nn.GRU(EMB, H, batch_first=True)
        self.dec = nn.GRU(EMB, H, batch_first=True)
        self.out = nn.Linear(H, V)

    def forward(self, x, y):
        _, h = self.enc(self.emb(x))              # 마지막 상태 하나만 사용
        out, _ = self.dec(self.emb(y[:, :-1]), h)
        return self.out(out)

    def predict(self, x, T):
        B = x.shape[0]
        _, h = self.enc(self.emb(x))
        prev = torch.full((B, 1), SOS, dtype=torch.long)
        outs = []
        for _ in range(T + 1):
            out, h = self.dec(self.emb(prev[:, -1:]), h)
            nxt = self.out(out[:, -1]).argmax(-1, keepdim=True)
            outs.append(nxt)
            prev = torch.cat([prev, nxt], dim=1)
        return torch.cat(outs, dim=1)


for T in [4, 8, 12]:
    Xtr, ytr = make_data(400, T)
    Xte, yte = make_data(100, T)
    model = Seq2Seq()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
    criterion = nn.CrossEntropyLoss()
    for _ in range(250):
        optimizer.zero_grad()
        logits = model(Xtr, ytr)
        loss = criterion(logits.reshape(-1, V), ytr[:, 1:].reshape(-1))
        loss.backward()
        optimizer.step()
    pred = model.predict(Xte, T)
    acc = (pred == yte[:, 1:]).all(dim=1).float().mean().item()
    print(f"길이 {T:2d}: 학습 손실 {loss.item():.4f}  문장 단위 정확도 {acc:.3f}")
    if T == 8:
        model8, Xte8, yte8 = model, Xte, yte

pred8 = model8.predict(Xte8, 8)
print("\n예시 (길이 8, 정답 = 입력 역순):")
for i in range(3):
    src = " ".join(str(int(x)) for x in Xte8[i])
    gold = " ".join(str(int(x)) for x in yte8[i, 1:-1])
    got = " ".join(str(int(x)) for x in pred8[i, :-1])
    print(f"  입력 {src} | 정답 {gold} | 예측 {got}")

print("\n→ 짧은 시퀀스는 외우지만, 길어지면 마지막 상태 하나에 모든 정보가 남지 않습니다.")
print("→ 디코더가 입력의 모든 위치를 볼 수 있다면 이 병목이 사라집니다(어텐션).")
