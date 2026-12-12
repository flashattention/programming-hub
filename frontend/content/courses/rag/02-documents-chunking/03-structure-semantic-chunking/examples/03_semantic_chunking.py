"""의미적 청킹 — 제목도 문단도 없는 글에서 '주제가 바뀌는 곳' 을 임베딩으로 찾는다.

아이디어: 이웃한 문장(또는 문장 묶음)의 임베딩 유사도를 차례로 재고, 유사도가 뚝 떨어지는 곳에서 자른다.
회의록(data/meeting.txt)은 한 문단에 세 가지 안건이 이어져 있다: 배송 지연 → 적립금 이벤트 → 결제 오류
"""

import re
from pathlib import Path

import numpy as np
from hublab import embed

text = Path("data/meeting.txt").read_text(encoding="utf-8").strip()
sents = [s for s in re.split(r"(?<=[.?!])\s+", text) if s]
TRUE_BREAKS = {4, 8}  # 정답: 4번 문장 뒤, 8번 문장 뒤에서 주제가 바뀐다 (사람이 읽고 정한 것)
print(f"문장 {len(sents)}개. 사람이 정한 주제 경계: {sorted(TRUE_BREAKS)}번 문장 뒤\n")


def bar(x: float, lo: float = 0.80, hi: float = 0.95) -> str:
    return "█" * max(0, int((x - lo) / (hi - lo) * 30))


def window_sims(sents: list[str], w: int) -> dict[int, float]:
    """경계 i(문장 i 와 i+1 사이)마다 '왼쪽 w문장' 과 '오른쪽 w문장' 을 이어 붙여 임베딩하고 유사도를 잰다.
    양쪽에 w문장을 다 채울 수 없는 가장자리 경계는 건너뛴다(한쪽만 짧으면 값이 불공평하게 낮아진다)."""
    gaps = list(range(w - 1, len(sents) - w))
    left = embed.encode([" ".join(sents[i - w + 1 : i + 1]) for i in gaps])
    right = embed.encode([" ".join(sents[i + 1 : i + 1 + w]) for i in gaps])
    return {i: float(s) for i, s in zip(gaps, (left * right).sum(1))}


def report(sims: dict[int, float], n_breaks: int) -> set[int]:
    cut = set(sorted(sims, key=sims.get)[:n_breaks])  # 유사도가 가장 낮은 n곳
    for i, s in sims.items():
        mark = ("✂ " if i in cut else "  ") + ("← 정답 경계" if i in TRUE_BREAKS else "")
        print(f"    {i:>2}|{i + 1:<2} {s:.3f} {bar(s):<30} {mark}")
    print(f"    고른 경계 {sorted(cut)} / 정답 {sorted(TRUE_BREAKS)} → {'일치' if cut == TRUE_BREAKS else '불일치'}\n")
    return cut


print("[1] 문장 하나씩 비교 (window=1)")
report(window_sims(sents, 1), 2)
print("    문장 하나는 짧아서 유사도가 낱말 몇 개에 휘둘린다. '1,280건' 같은 숫자 문장 뒤가 가장 낮게 나왔다.")
print("    이 모델의 유사도는 0.81~0.91 사이에 몰려 있어, 주제가 같은 문장과 다른 문장의 차이가 작다.\n")

print("[2] 앞뒤 두 문장씩 묶어 비교 (window=2)")
cut = report(window_sims(sents, 2), 2)
print("    묶음은 주제를 더 안정적으로 대표한다. 잡음이 줄어 진짜 경계가 가장 낮은 두 곳이 된다.\n")

# ------------------------------------------------------------ 경계로 문장을 묶는다
chunks, cur = [], []
for i, s in enumerate(sents):
    cur.append(s)
    if i in cut:
        chunks.append(" ".join(cur))
        cur = []
chunks.append(" ".join(cur))
print("[3] 의미적 청킹 결과")
for c in chunks:
    print(f"    ({len(c)}자) {c[:46]}…")

# ------------------------------------------------------------ 몇 곳에서 자를지 정하는 방법
sims = window_sims(sents, 2)
vals = np.array(list(sims.values()))
print("\n[4] '몇 곳에서 자를지' 를 정하는 기준")
for name, th in [("백분위 25%", np.percentile(vals, 25)), ("평균 - 1표준편차", vals.mean() - vals.std()), ("고정값 0.88", 0.88)]:
    picked = sorted(i for i, s in sims.items() if s < th)
    print(f"    {name:<14} 임계값 {th:.3f} → 경계 {picked}")
print("""    고정 임계값은 모델과 문서마다 유사도 분포가 달라 옮겨 쓰기 어렵다. 문서 안의 분포로 정하는 상대 기준
    (백분위, 평균-표준편차)이 더 안정적이고, 그래도 결과가 너무 크거나 작으면 최소·최대 크기로 보정한다.
    비용: 문장 수만큼(창을 쓰면 그 두 배) 임베딩을 계산한다. 색인할 때 한 번이지만 문서가 많으면 무시할 수 없다.""")
