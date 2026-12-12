"""청킹과 검색 — 문서를 어떤 크기로 자르느냐가 검색 품질을 바꿉니다.

고정 크기 + 겹침(overlap)으로 정책 문서를 자르고, 질문과 가장 가까운 청크를 찾습니다.
청크가 너무 작으면 맥락이 끊기고, 너무 크면 여러 주제가 섞여 검색이 흐려집니다.
"""

from __future__ import annotations

import numpy as np

from hublab import embed

POLICY = (
    "한빛물류 배송 정책\n"
    "일반 배송은 출고 후 평균 2~3일이 걸립니다. 도서산간 지역은 1~2일이 더 걸릴 수 있습니다. "
    "제주 지역은 추가 배송비 3,000원이 붙고, 결제 화면에서 미리 안내합니다. "
    "배송 조회는 송장번호로 앱에서 확인할 수 있으며, 출고 전에는 주소 변경이 가능합니다. "
    "반품은 상품 수령 후 7일 이내에 신청할 수 있습니다. 개봉한 상품은 검수 후 반품 여부가 결정됩니다. "
    "환불은 상품 확인 후 영업일 기준 5일 안에 결제 수단으로 처리됩니다. "
    "단순 변심 교환은 왕복 배송비를 고객이 부담하고, 상품 불량은 판매자가 부담합니다."
)


def chunk_text(text: str, size: int = 120, overlap: int = 30) -> list[str]:
    if size <= 0:
        raise ValueError("size 는 1 이상이어야 합니다")
    if not 0 <= overlap < size:
        raise ValueError("overlap 은 0 이상 size 미만이어야 합니다")
    if not text:
        return []
    step = size - overlap
    chunks = []
    for start in range(0, len(text), step):
        chunks.append(text[start : start + size])
        if start + size >= len(text):
            break
    return chunks


for size, overlap in [(80, 20), (150, 40)]:
    chunks = chunk_text(POLICY, size, overlap)
    print(f"\n청크 크기 {size}, 겹침 {overlap} -> {len(chunks)}개")
    for i, chunk in enumerate(chunks):
        print(f"  [{i}] ({len(chunk)}자) {chunk[:50]}...")

    vectors = embed.encode([f"한빛물류 정책: {c}" for c in chunks])
    query = "제주도 추가 배송비는 얼마인가요?"
    query_vector = embed.encode(query, kind="query")[0]
    scores = vectors @ query_vector
    best = int(np.argmax(scores))
    print(f"  질문: {query}")
    print(f"  1위 청크 [{best}] 점수 {scores[best]:.3f}: {chunks[best]}")
    assert "3,000" in chunks[best] or "3,000원" in chunks[best], "제주 배송비가 있는 청크가 1위여야 합니다"

print("\n겹침이 경계에서 잘린 정보를 구제하는 예")
sample = "AAAA 배송비 3000원 BBBB"
small = chunk_text(sample, size=12, overlap=0)
with_overlap = chunk_text(sample, size=12, overlap=6)
print("  겹침 없음:", small)
print("  겹침 있음:", with_overlap)
assert not any("3000" in c and "배송비" in c for c in small), "겹침이 없으면 경계에서 단어가 잘립니다"
assert any("3000" in c for c in with_overlap), "겹침이 있으면 경계의 정보가 살아납니다"

print("\n정리")
print("- 청크 크기·겹침은 문서 종류와 질문 유형에 맞춰 실험합니다.")
print("- 제목·문서 ID 같은 메타데이터를 청크에 붙이면 검색과 출처 표시가 쉬워집니다.")
print("- 표·목록은 행 단위로 자르는 등 구조를 존중하는 청킹이 유리합니다.")
