"""hublab — Programming Hub 강의용 도우미.

    from hublab import llm, embed

    r = llm.chat("한 문장으로 답해 줘: RAG가 뭐야?")      # API 키가 없으면 결정적 Mock 응답
    v = embed.encode(["청킹이란 무엇인가"])                # 로컬 다국어 임베딩 (384차원, 정규화됨)

- `hublab.llm`    : Anthropic(기본)·OpenAI 를 감싼 얇은 채팅 래퍼 + Mock 모드
- `hublab.embed`  : 로컬 임베딩(multilingual-e5-small) + 해시 임베딩 대체
- `hublab.check`  : check.py(자동 채점 스크립트)에서 쓰는 도우미
- `hublab.sqlrun` : .sql 파일 실행기 (러너가 호출)
"""

from . import check, embed, llm

__all__ = ["llm", "embed", "check"]
