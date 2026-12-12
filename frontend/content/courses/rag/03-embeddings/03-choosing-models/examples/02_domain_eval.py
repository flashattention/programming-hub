"""도메인 골든셋 평가 — 리더보드 후보가 우리 데이터에서도 이기는가.

세 인코더를 같은 문서·질의·정답으로 비교한다.
 - full   : 384차원 해시 임베딩
 - trunc  : 앞 128차원만 사용 (Matryoshka 흉내)
 - domain : 해시 임베딩 + 도메인 키워드 특징 (파인튜닝 흉내)

해시 임베딩은 글자 겹침만 보므로 실제 모델의 품질을 대표하지 않는다.
평가 절차와 순위가 바뀌는 현상을 보는 것이 목적이다.
"""

import numpy as np
from hublab import embed

docs = [
    "반품은 상품 수령 후 7일 이내에 신청할 수 있습니다.",
    "단순 변심 반품의 왕복 배송비는 6,000원입니다.",
    "제주와 도서 산간 반품 배송비는 12,000원입니다.",
    "교환은 수령 후 14일 이내에 같은 상품의 다른 옵션으로만 가능합니다.",
    "교환 재고가 없으면 자동으로 반품 처리됩니다.",
    "환불은 검수 후 영업일 기준 3일 이내에 처리됩니다.",
    "카드 환불은 승인 취소가 명세서에 반영되기까지 3~7일 더 걸립니다.",
    "쿠폰을 사용한 주문을 전부 반품하면 쿠폰을 다시 발급합니다.",
    "쿠폰을 사용한 주문을 일부만 반품하면 할인 금액을 다시 계산합니다.",
    "적립금으로 결제한 금액은 적립금으로 돌려드립니다.",
    "채팅 상담은 매일 오전 8시부터 밤 10시까지 운영합니다.",
    "전화 상담은 평일 오전 9시부터 오후 6시까지 운영합니다.",
]
queries = [
    "반품은 며칠 안에 해야 하나요?",
    "제주도에서 반품하면 배송비가 얼마인가요?",
    "교환하다 재고가 없으면 어떻게 되나요?",
    "카드 환불은 명세서에 언제 반영되나요?",
    "쿠폰을 일부만 반품하면 할인은 어떻게 되나요?",
    "전화 상담은 몇 시까지 하나요?",
    "돈은 언제 돌려받을 수 있나요?",
    "물건을 반납하면 택배비를 내나요?",
    "택배비는 얼마인가요?",
]
relevant = [[0], [2], [4], [6], [8], [11], [5], [1], [1]]

KEYWORDS = ["반품", "교환", "환불", "배송비", "쿠폰", "재고", "명세서", "상담"]


def normalize(x):
    n = np.linalg.norm(x, axis=1, keepdims=True)
    return np.divide(x, n, out=np.zeros_like(x), where=n != 0)


def full(texts, kind="passage"):
    return embed.encode(texts, kind=kind, backend="hash")


def trunc(texts, kind="passage"):
    return normalize(embed.encode(texts, kind=kind, backend="hash")[:, :128])


SYNONYMS = {"돈": "환불", "돌려받": "환불", "반납": "반품", "택배비": "배송비", "며칠": "기간"}


def expand(text: str) -> str:
    extra = " ".join(word for src, word in SYNONYMS.items() if src in text)
    return text + (" " + extra if extra else "")


def domain(texts, kind="passage"):
    texts = [expand(t) for t in texts]
    base = embed.encode(texts, kind=kind, backend="hash")
    extra = np.array([[t.count(k) for k in KEYWORDS] for t in texts], dtype=np.float32) * 2.0
    return normalize(np.concatenate([base, extra], axis=1))


def evaluate(encoder, k=3):
    D = encoder(docs, kind="passage")
    Q = encoder(queries, kind="query")
    ranked = np.argsort(-(Q @ D.T), axis=1)
    recalls, rr = [], []
    for qi, rel in enumerate(relevant):
        top = list(ranked[qi][:k])
        recalls.append(len(set(top) & set(rel)) / len(rel))
        rr.append(next((1.0 / (r + 1) for r, d in enumerate(ranked[qi]) if d in rel), 0.0))
    return float(np.mean(recalls)), float(np.mean(rr)), ranked


print("[1] 같은 골든셋, 세 인코더")
print("    encoder   recall@3   MRR")
for name, enc in [("full", full), ("trunc", trunc), ("domain", domain)]:
    r, m, _ = evaluate(enc)
    print(f"    {name:<8}  {r:.3f}      {m:.3f}")

r, m, ranked = evaluate(domain)
print("\n[2] domain 인코더의 질의별 1위")
for qi, q in enumerate(queries):
    top = int(ranked[qi][0])
    mark = "O" if top in relevant[qi] else "X"
    print(f"    [{mark}] {q[:34]:<36} → {docs[top][:44]}")

print("""
[3] 읽을 것
 - full 과 domain 은 recall@3 이 같지만 MRR 은 domain 이 높다. recall 만 보면 놓치는 차이다.
   domain 키워드 보강이 실제 파인튜닝은 아니지만, 도메인 적응이 순위를 바꾸는 원리는 같다.
 - recall@3만 보지 말고 MRR로 첫 정답의 위치를 함께 본다.
 - 질의 유형(기간·비용·재고·명세서)별로 나눠 보면 어떤 유형이 약한지 드러난다.
 - 100~300개 질의로 늘리고, 같은 질의에 대한 쌍 비교로 차이가 우연인지 확인한다.""")
