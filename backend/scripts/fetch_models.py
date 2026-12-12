"""샌드박스가 쓰는 로컬 모델·캐시를 받아 둔다 (한 번만 실행).

    uv run python scripts/fetch_models.py

- data/models/multilingual-e5-small/ : 다국어 임베딩 모델 (ONNX int8 양자화, 약 118MB) — hublab.embed 가 사용
- data/tiktoken/                      : tiktoken 인코딩 캐시
"""

import os
import urllib.request
from pathlib import Path

DATA = Path(os.getenv("HUB_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))
REPO = "https://huggingface.co/intfloat/multilingual-e5-small/resolve/main"
FILES = {"onnx/model_qint8_avx512_vnni.onnx": "model.onnx", "tokenizer.json": "tokenizer.json"}


def main() -> None:
    dest = DATA / "models" / "multilingual-e5-small"
    dest.mkdir(parents=True, exist_ok=True)
    for src, name in FILES.items():
        out = dest / name
        if out.exists() and out.stat().st_size > 1000:
            print("있음:", out)
            continue
        print("받는 중:", src)
        tmp = out.with_suffix(".part")
        urllib.request.urlretrieve(f"{REPO}/{src}", tmp)
        tmp.rename(out)
    os.environ["TIKTOKEN_CACHE_DIR"] = str(DATA / "tiktoken")
    (DATA / "tiktoken").mkdir(parents=True, exist_ok=True)
    import tiktoken

    for enc in ("o200k_base", "cl100k_base"):
        tiktoken.get_encoding(enc)
    print("완료")


if __name__ == "__main__":
    main()
