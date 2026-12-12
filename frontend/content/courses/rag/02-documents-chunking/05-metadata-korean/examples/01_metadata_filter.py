"""메타데이터 필터 — 사후 필터와 사전 필터는 같은 질문에 다른 답을 준다.

문서 전체의 2%만 테넌트 A 문서라고 가정한다. 사후 필터는 전체에서 top-k를 뽑은 뒤
A가 아닌 것을 버리므로 결과가 비기 쉽다. 사전 필터는 A 후보 안에서만 검색한다.
"""

import numpy as np
from hublab import embed

docs = [
    {"id": 0, "tenant": "B", "category": "refund", "text": "B사 반품 배송비는 왕복 8,000원입니다."},
    {"id": 1, "tenant": "B", "category": "refund", "text": "B사 단순 변심 반품 배송비는 고객 부담입니다."},
    {"id": 2, "tenant": "B", "category": "shipping", "text": "B사 배송비는 주문 금액 3만원 이상이면 무료입니다."},
    {"id": 3, "tenant": "B", "category": "refund", "text": "B사 제주 반품 배송비는 12,000원입니다."},
    {"id": 4, "tenant": "A", "category": "refund", "text": "A사 반품 배송비는 왕복 6,000원입니다."},
    {"id": 5, "tenant": "A", "category": "shipping", "text": "A사 배송비는 3,000원이며 제주는 6,000원입니다."},
]

# 해시 목 임베딩: 글자 n-gram 겹침만 본다. 필터 동작을 보는 것이 목적이다.
vectors = embed.encode([d["text"] for d in docs], backend="hash")
query = embed.encode("반품 배송비 얼마인가요?", kind="query", backend="hash")[0]
scores = vectors @ query
order = np.argsort(-scores, kind="stable")
print("[0] 전체 점수 순위")
for i in order:
    print(f"    {scores[i]:.3f}  tenant={docs[i]['tenant']}  {docs[i]['text']}")

print("\n[1] 사후 필터: 전체 top-3를 뽑은 뒤 tenant=A 만 남긴다")
post = [int(i) for i in order[:3] if docs[i]["tenant"] == "A"]
print("    top-3:", [int(i) for i in order[:3]])
print("    필터 후:", post, "→ 결과가", len(post), "개뿐이다.")

print("\n[2] 사전 필터: tenant=A 후보 안에서 top-3")
candidates = [i for i, d in enumerate(docs) if d["tenant"] == "A"]
pre_order = sorted(candidates, key=lambda i: -scores[i])[:3]
print("    후보:", candidates)
print("    결과:", pre_order, "→", [docs[i]["text"] for i in pre_order])

print("\n[3] 오버샘플링: k를 늘려도 없는 후보는 나오지 않는다")
for k in (3, 5, 10, len(docs)):
    kept = [int(i) for i in order[:k] if docs[i]["tenant"] == "A"]
    print(f"    k={k:>2} → A 문서 {len(kept)}개: {kept}")
print("    전체에 A 문서가 2개뿐이므로 k를 아무리 늘려도 2개를 넘을 수 없다.")
print("    이때는 필터 값이 맞는지, 문서가 실제로 색인되었는지 먼저 확인한다.")

print("""
[4] 판단 기준
 - 필터 선택도가 높으면(조건에 맞는 문서가 많으면) 사후 필터도 잘 동작한다.
 - 선택도가 낮으면 사전 필터나 필터 가능한 ANN 인덱스를 쓴다.
 - 결과가 k보다 적을 때 다른 테넌트 문서로 채우지 않는다. 부족하다는 사실을 응답에 담는다.
 - 권한 필터는 서버 쿼리에서 강제한다. 클라이언트 필터는 보안이 아니다.""")
