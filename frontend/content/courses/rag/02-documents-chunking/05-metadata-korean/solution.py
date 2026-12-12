"""실습: 한국어 정규화, 콘텐츠 해시, 근접 중복 제거, 메타데이터 사전 필터 검색

1. normalize_text(text)
   검색용 문자열로 정규화합니다.
   - unicodedata.normalize("NFC", text) 로 한글 조합형을 완성형으로 통일
   - 이어서 unicodedata.normalize("NFKC", ...) 로 전각 영문·호환 문자를 일반 문자로
   - 제로 폭 공백("\u200b")과 BOM("\ufeff")을 제거
   - 연속 공백(공백·탭·줄바꿈)을 한 칸으로, 앞뒤 공백 제거, 영문 소문자화

2. content_hash(text)
   normalize_text 한 뒤 UTF-8 바이트의 SHA-256 16진수 문자열(64자)을 돌려줍니다.

3. dedupe_texts(texts, threshold=0.85, n=3)
   입력 순서를 유지하며 중복을 제거한 '원문' 리스트를 돌려줍니다.
   - 정규화 텍스트에서 공백을 모두 뺀 뒤 문자 n-gram 집합을 만듭니다.
   - 이미 남긴 텍스트와의 자카드 유사도가 threshold 이상이면 버립니다.
   - 자카드 = 교집합 크기 / 합집합 크기. 둘 다 비면 1.0.

4. filtered_search(vectors, metadata, query_vec, k=5, where=None)
   메타데이터 조건에 맞는 후보를 먼저 고른 뒤(사전 필터) 벡터 내적으로 top-k 를 돌려줍니다.
   - vectors: (n, d) 정규화 배열, query_vec: (d,)
   - where: {필드: 값} 조건. 모든 조건을 만족해야 후보입니다.
     · 메타데이터 값이 리스트이면(예: acl) 'where 값이 그 리스트에 포함'되면 만족입니다.
     · where 가 None 이거나 비면 전체가 후보입니다.
   - 점수가 같으면 인덱스가 작은 쪽이 앞입니다. 후보가 없으면 [].
"""

import hashlib
import re
import unicodedata

import numpy as np
from hublab import embed


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", unicodedata.normalize("NFC", text))
    text = text.replace("\u200b", "").replace("\ufeff", "")
    return re.sub(r"\s+", " ", text).strip().lower()


def content_hash(text: str) -> str:
    return hashlib.sha256(normalize_text(text).encode("utf-8")).hexdigest()


def _shingles(text: str, n: int) -> set[str]:
    t = normalize_text(text).replace(" ", "")
    return {t[i : i + n] for i in range(max(0, len(t) - n + 1))}


def _jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a or b else 1.0


def dedupe_texts(texts: list[str], threshold: float = 0.85, n: int = 3) -> list[str]:
    kept: list[str] = []
    kept_sets: list[set[str]] = []
    for text in texts:
        grams = _shingles(text, n)
        if any(_jaccard(grams, other) >= threshold for other in kept_sets):
            continue
        kept.append(text)
        kept_sets.append(grams)
    return kept


def filtered_search(vectors, metadata: list[dict], query_vec, k: int = 5, where: dict | None = None) -> list[int]:
    def matches(meta: dict) -> bool:
        for key, value in (where or {}).items():
            found = meta.get(key)
            if isinstance(found, list):
                if value not in found:
                    return False
            elif found != value:
                return False
        return True

    candidates = [i for i, meta in enumerate(metadata) if matches(meta)]
    if not candidates or k <= 0:
        return []
    scores = np.asarray(vectors)[candidates] @ np.asarray(query_vec)
    order = np.argsort(-scores, kind="stable")[:k]
    return [int(candidates[i]) for i in order]


def mock_encode(texts, kind: str = "passage"):
    return embed.encode(texts, kind=kind, backend="hash")


if __name__ == "__main__":
    docs = [
        {"tenant": "A", "text": "A사 반품 배송비는 왕복 6,000원입니다."},
        {"tenant": "B", "text": "B사 반품 배송비는 왕복 8,000원입니다."},
        {"tenant": "A", "text": "A사 배송비는 3,000원입니다."},
    ]
    vectors = mock_encode([d["text"] for d in docs])
    q = mock_encode("반품 배송비", kind="query")[0]
    print("A사 결과:", filtered_search(vectors, docs, q, k=3, where={"tenant": "A"}))

    # ------------------------------------------------------------------ 자가 채점
    # 1) 정규화
    nfd = unicodedata.normalize("NFD", "한글 배송비")
    assert normalize_text(nfd) == "한글 배송비", f"NFD 를 NFC 로 합쳐야 합니다: {normalize_text(nfd)!r}"
    assert normalize_text("  ＡＢＣ\u200b  배송비  ") == "abc 배송비", normalize_text("  ＡＢＣ\u200b  배송비  ")
    assert normalize_text("줄바꿈\n\t공백") == "줄바꿈 공백", "연속 공백·줄바꿈·탭은 한 칸으로"
    assert normalize_text("") == "", "빈 문자열은 빈 문자열"

    # 2) 해시
    a = content_hash("반품  배송비\u200b는 6,000원")
    b = content_hash("반품 배송비는 6,000원")
    assert a == b and len(a) == 64, "정규화 후 같은 글은 같은 64자 SHA-256 해시여야 합니다"
    assert content_hash("반품 배송비") != content_hash("교환 배송비"), "다른 글은 다른 해시"

    # 3) 중복 제거
    base = "반품 배송비는 왕복 6,000원이며 제주는 12,000원입니다."
    texts = [base, "  " + base.replace(" ", "  ") + "\u200b", "안내: " + base, "교환은 14일 이내에 신청합니다."]
    kept = dedupe_texts(texts, threshold=0.8)
    assert kept == [base, "교환은 14일 이내에 신청합니다."], f"정확·근접 중복은 제거되고 다른 글은 남아야 합니다: {kept}"
    assert dedupe_texts([], 0.8) == [], "빈 입력은 빈 리스트"
    assert dedupe_texts([base, base], 1.0) == [base], "완전히 같은 글은 임계값 1.0 에서도 제거"

    # 4) 사전 필터 검색
    vectors = np.array([[1.0, 0.0], [0.8, 0.6], [0.0, 1.0]])
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    meta = [
        {"tenant": "A", "acl": ["support"]},
        {"tenant": "B", "acl": ["legal"]},
        {"tenant": "A", "acl": ["legal", "support"]},
    ]
    q = np.array([1.0, 0.0])
    assert filtered_search(vectors, meta, q, k=5, where={"tenant": "A"}) == [0, 2], "A 후보 안에서 점수 순"
    assert filtered_search(vectors, meta, q, k=1, where={"tenant": "A"}) == [0], "k 를 지켜야 합니다"
    assert filtered_search(vectors, meta, q, k=5, where={"tenant": "A", "acl": "legal"}) == [2], (
        "리스트 값 acl 은 '포함'으로 비교합니다"
    )
    assert filtered_search(vectors, meta, q, k=5, where={"tenant": "C"}) == [], "후보가 없으면 빈 리스트"
    assert filtered_search(vectors, meta, q, k=5) == [0, 1, 2], "where 가 없으면 전체에서 검색"

    # 실제 문서에서 사전 필터가 다른 테넌트를 섞지 않는지
    docs = [
        {"tenant": "A", "text": "A사 반품 배송비는 왕복 6,000원입니다."},
        {"tenant": "B", "text": "B사 반품 배송비는 왕복 8,000원입니다."},
        {"tenant": "A", "text": "A사 배송비는 3,000원입니다."},
        {"tenant": "B", "text": "B사 제주 배송비는 12,000원입니다."},
    ]
    vecs = mock_encode([d["text"] for d in docs])
    qv = mock_encode("반품 배송비", kind="query")[0]
    hits = filtered_search(vecs, docs, qv, k=10, where={"tenant": "A"})
    assert hits and all(docs[i]["tenant"] == "A" for i in hits), f"다른 테넌트가 섞이면 안 됩니다: {hits}"
    assert len(hits) == 2, "A 문서 두 개만 나와야 합니다"

    print("✅ 모든 테스트 통과!")
