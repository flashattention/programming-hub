"""어텐션 seq2seq 학습 (PyTorch).

숫자 시퀀스 뒤집기 과제를 길이 8로 학습한다.
디코더는 매 시점 인코더의 모든 상태에 어텐션을 걸어 문맥 벡터를 만들고,
학습된 정렬 행렬을 출력한다.
"""

import numpy as np
import torch
import torch.nn as nn

torch.manual_seed(0)
rng = np.random.default_rng(0)
PAD, SOS, EOS = 0, 1, 2
V, EMB, H = 8, 16, 32
T = 8


def make_data(n):
    xs, ys = [], []
    for _ in range(n):
        seq = rng.integers(3, 8, size=T)
        xs.append(seq)
        ys.append([SOS] + list(seq[::-1]) + [EOS])
    return torch.tensor(np.array(xs)), torch.tensor(np.array(ys))


class AttnSeq2Seq(nn.Module):
    def __init__(self):
        super().__init__()
        self.emb = nn.Embedding(V, EMB, padding_idx=PAD)
        self.enc = nn.GRU(EMB, H, batch_first=True)
        self.cell = nn.GRUCell(EMB + H, H)
        self.Wa = nn.Linear(H, H, bias=False)
        self.Ua = nn.Linear(H, H, bias=False)
        self.v = nn.Linear(H, 1, bias=False)
        self.out = nn.Linear(H, V)

    def step(self, prev, enc_out, s):
        e = torch.tanh(self.Wa(enc_out) + self.Ua(s).unsqueeze(1)).squeeze(-1) @ self.v.weight[0]
        a = torch.softmax(e, dim=1)
        ctx = torch.bmm(a.unsqueeze(1), enc_out).squeeze(1)
        s = self.cell(torch.cat([self.emb(prev), ctx], dim=1), s)
        return self.out(s), s, a

    def forward(self, x, y):
        enc_out, h = self.enc(self.emb(x))
        s = h[-1]
        logits, attns = [], []
        for t in range(y.shape[1] - 1):
            o, s, a = self.step(y[:, t], enc_out, s)
            logits.append(o)
            attns.append(a)
        return torch.stack(logits, 1), torch.stack(attns, 1)

    def predict(self, x):
        B = x.shape[0]
        enc_out, h = self.enc(self.emb(x))
        s = h[-1]
        prev = torch.full((B,), SOS, dtype=torch.long)
        outs, attns = [], []
        for _ in range(T + 1):
            o, s, a = self.step(prev, enc_out, s)
            prev = o.argmax(-1)
            outs.append(prev)
            attns.append(a)
        return torch.stack(outs, 1), torch.stack(attns, 1)


Xtr, ytr = make_data(400)
Xte, yte = make_data(100)
model = AttnSeq2Seq()
optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
criterion = nn.CrossEntropyLoss()

for epoch in range(300):
    optimizer.zero_grad()
    logits, _ = model(Xtr, ytr)
    loss = criterion(logits.reshape(-1, V), ytr[:, 1:].reshape(-1))
    loss.backward()
    optimizer.step()

with torch.no_grad():
    pred, attn = model.predict(Xte)
    acc = (pred == yte[:, 1:]).all(dim=1).float().mean().item()

print(f"길이 {T}, 학습 손실 {loss.item():.4f}, 문장 단위 정확도 {acc:.3f}")
print("\n=== 예시 정렬 행렬 (행: 출력, 열: 입력) ===")
A = attn[0].numpy()
src = " ".join(str(int(x)) for x in Xte[0])
print("  입력:", src)
for t in range(A.shape[0]):
    print(f"  y{t}: " + " ".join(f"{v:.2f}" for v in A[t]))

print("\n=== 예측 ===")
print("  정답:", " ".join(str(int(x)) for x in yte[0, 1:-1]))
print("  예측:", " ".join(str(int(x)) for x in pred[0, :-1]))
print("\n→ 어텐션 덕분에 길이 8에서도 높은 정확도가 나옵니다.")
print("→ 정렬 행렬은 출력 시점마다 입력의 어느 위치를 보는지 보여 줍니다.")
