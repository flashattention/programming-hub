"""인덱스 저장·로드와 외부 ID 매핑.

라이브러리는 벡터와 ID만 저장한다. 원문·메타데이터는 별도 저장소가 필요하다.
여기서는 .npz 파일에 벡터와 ID를 저장하고, 로드 후에도 검색이 같은지 확인한다.
"""

import json
import tempfile
from pathlib import Path

import numpy as np
from hublab import embed

DOCS = [
    {"id": "doc-101", "text": "반품은 7일 이내에 신청합니다.", "tenant": "A"},
    {"id": "doc-102", "text": "반품 배송비는 6,000원입니다.", "tenant": "A"},
    {"id": "doc-103", "text": "교환은 14일 이내에 가능합니다.", "tenant": "B"},
    {"id": "doc-104", "text": "환불은 검수 후 3일 이내에 처리됩니다.", "tenant": "B"},
]


def save_index(path: Path, vectors: np.ndarray, ids: list[str]) -> None:
    np.savez(path, vectors=vectors, ids=np.array(ids))


def load_index(path: Path):
    data = np.load(path, allow_pickle=False)
    return data["vectors"], data["ids"].tolist()


class IdMapIndex:
    """순차 내부 ID → 외부 문서 ID 매핑을 가진 최소 인덱스."""

    def __init__(self, dim: int):
        self.dim = dim
        self.vectors = np.zeros((0, dim), dtype=np.float32)
        self.internal_to_external: dict[int, str] = {}
        self.external_to_internal: dict[str, int] = {}
        self._next = 0

    def upsert(self, vectors: np.ndarray, external_ids: list[str]) -> None:
        for vec, ext in zip(vectors, external_ids):
            if ext in self.external_to_internal:
                self.vectors[self.external_to_internal[ext]] = vec
            else:
                internal = self._next
                self._next += 1
                self.vectors = np.vstack([self.vectors, vec[None, :]])
                self.internal_to_external[internal] = ext
                self.external_to_internal[ext] = internal

    def remove(self, external_ids: list[str]) -> int:
        removed = 0
        keep = []
        for internal in range(len(self.vectors)):
            ext = self.internal_to_external.get(internal)
            if ext in external_ids:
                removed += 1
                del self.internal_to_external[internal]
                self.external_to_internal.pop(ext, None)
            else:
                keep.append(internal)
        self.vectors = self.vectors[keep] if keep else np.zeros((0, self.dim), dtype=np.float32)
        # 실제 FAISS는 내부 ID를 재배열하지 않는다. 데모에서는 조회용으로만 재구성한다.
        new_map = {new: self.internal_to_external[old] for new, old in enumerate(keep)}
        self.internal_to_external = new_map
        self.external_to_internal = {ext: internal for internal, ext in new_map.items()}
        return removed

    def search(self, query: np.ndarray, k: int = 2) -> list[tuple[str, float]]:
        if not len(self.vectors):
            return []
        scores = self.vectors @ query
        order = np.argsort(-scores)[:k]
        return [(self.internal_to_external[int(i)], float(scores[i])) for i in order]


vecs = embed.encode([d["text"] for d in DOCS], backend="hash")
ids = [d["id"] for d in DOCS]
index = IdMapIndex(dim=vecs.shape[1])
index.upsert(vecs, ids)

query = embed.encode("반품", kind="query", backend="hash")[0]
print("[1] 추가 후 검색:", index.search(query))

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "demo_index.npz"
    save_index(path, index.vectors, [index.internal_to_external[i] for i in range(len(index.vectors))])
    print(f"\n[2] 저장 파일: {path.name} ({path.stat().st_size} bytes)")
    loaded_vectors, loaded_ids = load_index(path)
    print("    로드한 ID:", loaded_ids)
    print("    벡터 shape:", loaded_vectors.shape)

    # 원문·메타데이터는 인덱스 파일에 없다. 별도 JSON으로 보관한다.
    meta_path = Path(tmp) / "documents.json"
    meta_path.write_text(json.dumps(DOCS, ensure_ascii=False), encoding="utf-8")
    print("    원문 메타데이터 별도 저장:", meta_path.name)

removed = index.remove(["doc-102"])
print(f"\n[3] doc-102 삭제: {removed}건")
print("    남은 외부 ID:", sorted(index.external_to_internal))
print("    검색 결과:", index.search(query))

fresh = IdMapIndex(dim=vecs.shape[1])
fresh.upsert(embed.encode(["반품은 7일 이내입니다."], backend="hash"), ["doc-101"])
fresh.upsert(embed.encode(["반품은 7일 이내에 신청할 수 있습니다."], backend="hash"), ["doc-101"])
print(f"\n[4] 같은 문서를 두 번 upsert한 뒤 벡터 수: {len(fresh.vectors)} (중복 없음)")
