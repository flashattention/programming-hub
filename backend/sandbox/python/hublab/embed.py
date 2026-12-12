"""임베딩 도우미.

    from hublab import embed

    docs = embed.encode(["고양이는 귀엽다", "주식 시장이 하락했다"])           # (2, 384) float32, L2 정규화
    q = embed.encode("귀여운 동물", kind="query")                             # (1, 384)
    scores = docs @ q[0]                                                      # 코사인 유사도 = 내적

백엔드
- "e5"   (기본): 로컬 multilingual-e5-small (ONNX, 384차원). 의미 유사도를 실제로 잡는다. 한국어 지원.
                 e5 계열은 질의에 "query: ", 문서에 "passage: " 접두사를 붙여 학습했으므로 kind 로 구분한다.
- "hash"       : 문자 n-gram 해싱 임베딩(384차원). 모델 없이 동작하며 **글자 겹침만** 잡는다(동의어는 못 잡는다).
                 모델 파일이 없으면 자동으로 이쪽으로 떨어진다. 어휘 기반 검색의 한계를 보여 줄 때도 쓴다.
결과는 결정적이다. API 키 유무와 상관없이 같은 값을 돌려주므로 채점이 흔들리지 않는다.
"""

from __future__ import annotations

import hashlib
import os
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

DIM = 384
_MODEL_DIR = Path(os.environ.get("HUB_MODEL_DIR", "")) / "multilingual-e5-small"


def backend() -> str:
    """기본으로 쓰이는 백엔드 이름: 'e5' 또는 'hash'."""
    return "e5" if (_MODEL_DIR / "model.onnx").exists() and (_MODEL_DIR / "tokenizer.json").exists() else "hash"


@lru_cache(maxsize=1)
def _e5():
    import onnxruntime as ort
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(_MODEL_DIR / "tokenizer.json"))
    tok.enable_truncation(max_length=512)
    tok.enable_padding(pad_id=1, pad_token="<pad>")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.log_severity_level = 3
    sess = ort.InferenceSession(str(_MODEL_DIR / "model.onnx"), opts, providers=["CPUExecutionProvider"])
    return tok, sess, {i.name for i in sess.get_inputs()}


def _encode_e5(texts: list[str], kind: str, batch_size: int = 16) -> np.ndarray:
    tok, sess, names = _e5()
    prefix = "query: " if kind == "query" else "passage: "
    out = []
    for i in range(0, len(texts), batch_size):
        enc = tok.encode_batch([prefix + t for t in texts[i : i + batch_size]])
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
        feed = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in names:
            feed["token_type_ids"] = np.zeros_like(ids)
        hidden = sess.run(None, feed)[0]  # (b, t, 384)
        m = mask[..., None].astype(np.float32)
        out.append((hidden * m).sum(1) / np.clip(m.sum(1), 1e-9, None))  # 평균 풀링
    return np.concatenate(out, 0)


_WORD = re.compile(r"[0-9a-z가-힣]+")


def _encode_hash(texts: list[str]) -> np.ndarray:
    vecs = np.zeros((len(texts), DIM), dtype=np.float32)
    for row, text in enumerate(texts):
        feats: dict[str, int] = {}
        for w in _WORD.findall(text.lower()):
            grams = [w] + [w[i : i + n] for n in (2, 3) for i in range(max(0, len(w) - n + 1))]
            for g in grams:
                feats[g] = feats.get(g, 0) + 1
        for g, c in feats.items():
            h = int.from_bytes(hashlib.blake2b(g.encode(), digest_size=8).digest(), "little")
            vecs[row, h % DIM] += (1.0 if (h >> 32) & 1 else -1.0) * (1.0 + np.log(c))
    return vecs


def encode(texts: str | list[str], *, kind: str = "passage", backend: str | None = None, normalize: bool = True) -> np.ndarray:
    """텍스트를 (n, 384) float32 배열로 바꾼다. kind 는 'passage'(문서) 또는 'query'(질의)."""
    if isinstance(texts, str):
        texts = [texts]
    texts = [str(t) for t in texts]
    if not texts:
        return np.zeros((0, DIM), dtype=np.float32)
    use = backend or globals()["backend"]()
    if use not in ("e5", "hash"):
        raise ValueError("backend 는 'e5' 또는 'hash' 여야 합니다")
    vecs = _encode_e5(texts, kind) if use == "e5" else _encode_hash(texts)
    vecs = vecs.astype(np.float32)
    if normalize:
        vecs /= np.clip(np.linalg.norm(vecs, axis=1, keepdims=True), 1e-12, None)
    return vecs


def similarity(a: str | list[str], b: str | list[str], **kw) -> np.ndarray:
    """a(질의들) × b(문서들) 코사인 유사도 행렬."""
    return encode(a, kind="query", **kw) @ encode(b, kind="passage", **kw).T
