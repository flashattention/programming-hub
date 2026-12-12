"""왜 자르는가 — 문서를 통째로 임베딩하면 생기는 세 가지 문제를 눈으로 확인한다.

 1. 임베딩 모델은 입력 길이에 한계가 있다. 넘치는 뒷부분은 '조용히' 버려진다.
 2. 긴 글의 벡터는 여러 주제의 평균이 되어 어느 질문과도 어중간하게 가깝다.
 3. 찾은 것을 프롬프트에 넣어야 한다. 통째로 넣으면 관계없는 글까지 읽힌다.
"""

import os
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

from hublab import embed

text = Path("data/policy.txt").read_text(encoding="utf-8")
tokenizer = Tokenizer.from_file(os.environ["HUB_MODEL_DIR"] + "/multilingual-e5-small/tokenizer.json")


def n_tokens(s: str) -> int:
    return len(tokenizer.encode(s).ids)


# ------------------------------------------------------------ 1. 길이 한계: 뒷부분이 조용히 잘린다
LIMIT = 512  # multilingual-e5-small 이 한 번에 읽는 최대 토큰 수
print(f"[1] 정책 문서: {len(text)}자 = {n_tokens(text)} 토큰  (이 임베딩 모델의 한계: {LIMIT} 토큰)")
whole = embed.encode(text)[0]
tampered = embed.encode(text[:-60] + "이 문장은 원문에 없던 전혀 다른 내용입니다. 선물 포장은 2,000원입니다.")[0]
print("    문서 끝부분을 다른 내용으로 바꿔서 다시 임베딩 → 두 벡터가 같은가?", bool(np.allclose(whole, tampered)))
print("    같다. 한계를 넘은 뒷부분은 임베딩에 전혀 반영되지 않았다. 오류도 경고도 없다.")
print("    → 문서의 마지막 절('6. 문의')은 검색으로 찾을 방법이 없다.")

# ------------------------------------------------------------ 2. 통째 vs 조각: 무엇이 검색되는가
chunks = [p.strip() for p in text.split("\n\n") if len(p.strip()) > 40]  # 일단 단락 단위로 나눈다
chunk_vecs = embed.encode(chunks)
print(f"\n[2] 단락으로 나누면 {len(chunks)}개 조각 (길이 {min(map(len, chunks))}~{max(map(len, chunks))}자)")

questions = [
    "제주도에서 반품하면 배송비가 얼마인가요?",
    "교환하려는 상품의 재고가 없으면 어떻게 되나요?",
    "상담 전화는 몇 시까지 하나요?",
]
for q in questions:
    qv = embed.encode(q, kind="query")[0]
    scores = chunk_vecs @ qv
    best = int(scores.argmax())
    print(f"\n    Q. {q}")
    print(f"       문서 통째 : 유사도 {whole @ qv:.3f} → 프롬프트에 {len(text)}자 전부")
    print(f"       가장 가까운 조각: 유사도 {scores[best]:.3f} → 프롬프트에 {len(chunks[best])}자")
    print(f"         └ {chunks[best][:58]}…")

# ------------------------------------------------------------ 3. 문서가 여러 개라면
print("""
[3] 정리
 - 조각의 유사도가 문서 통째의 유사도보다 높다. 조각은 한 가지 주제만 담고 있어서 질문과 방향이 더 잘 맞는다.
 - 프롬프트에 넣는 양이 몇 분의 일로 줄어든다. 문서가 100쪽이라면 이 차이는 수백 배가 된다.
 - 세 번째 질문의 답은 문서 맨 끝에 있다. 통째로 임베딩했다면 잘려 나가 영영 찾을 수 없었을 내용이다.
 - 그래서 문서를 검색 단위로 자른다. 이 조각이 '청크'이고, 자르는 방법이 청킹이다.""")
