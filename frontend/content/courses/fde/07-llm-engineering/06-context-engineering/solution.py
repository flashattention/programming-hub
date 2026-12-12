"""정답: 컨텍스트 압축과 서브에이전트 위임"""

from __future__ import annotations

import tiktoken

from hublab import llm

ENC = tiktoken.get_encoding("o200k_base")

SUMMARY_SYSTEM = (
    "대화를 압축합니다. 목표, 확정된 사실(주문번호·금액·날짜), 결정, 고객 제약, "
    "미해결 질문, 다음 단계를 포함하세요. 없는 내용은 만들지 않습니다."
)
SUBAGENT_SYSTEM = (
    "정책 조사 서브에이전트입니다. 주어진 문서만 근거로 간결한 보고서를 만들고, "
    "근거 번호를 붙입니다. 문서에 없는 내용은 쓰지 않습니다."
)

HISTORY = [
    {"role": "user", "content": "HB-8001 모니터 화면이 깨져서 왔어요."},
    {"role": "assistant", "content": "사진을 확인하겠습니다. 수령 후 3일 경과로 반품 기간 7일 이내입니다."},
    {"role": "user", "content": "결제 금액은 89,000원이고 카드로 결제했어요."},
    {"role": "assistant", "content": "환불로 진행하면 영업일 5일 안에 카드로 처리됩니다."},
    {"role": "user", "content": "수거는 오전 9시 이후에만 가능해요."},
    {"role": "assistant", "content": "오전 9시 이후로 수거를 요청하고, 접수번호는 RT-2001입니다."},
]

DOCS = [
    "반품은 수령 후 7일 이내 신청할 수 있습니다. 파손 상품은 사진을 첨부해야 합니다.",
    "환불은 상품 확인 후 영업일 5일 안에 원결제 수단으로 처리됩니다.",
]


def count_tokens(text: str) -> int:
    return len(ENC.encode(text))


def messages_tokens(messages: list[dict]) -> int:
    return sum(count_tokens(m["content"]) + 4 for m in messages)


def should_compact(messages: list[dict], limit: int) -> bool:
    return messages_tokens(messages) > limit


def missing_facts(summary: str, required: list[str]) -> list[str]:
    return [fact for fact in required if fact not in summary]


def compact(messages: list[dict], keep_last: int = 2, limit: int = 260, mock=None) -> tuple[list[dict], str]:
    if len(messages) <= keep_last or messages_tokens(messages) <= limit:
        return list(messages), ""

    old, recent = messages[:-keep_last], messages[-keep_last:]
    transcript = "\n".join(f"{m['role']}: {m['content']}" for m in old)
    prompt = f"다음 대화를 압축하세요.\n\n{transcript}"
    response = llm.chat(prompt, system=SUMMARY_SYSTEM, mock=mock)
    summary_message = {"role": "user", "content": f"[이전 대화 요약]\n{response.text}"}
    return [summary_message, *recent], prompt


def delegate(question: str, docs: list[str], mock=None) -> str:
    numbered = "\n\n".join(f"[{i}] {doc}" for i, doc in enumerate(docs, start=1))
    prompt = f"# 문서\n{numbered}\n\n# 요청\n{question}"
    return llm.chat(prompt, system=SUBAGENT_SYSTEM, mock=mock).text


if __name__ == "__main__":
    # 1) 토큰 계산
    assert count_tokens("배송") == len(ENC.encode("배송")), "count_tokens 는 실제 인코딩 결과와 같아야 합니다"
    assert count_tokens("") == 0
    expected = sum(count_tokens(m["content"]) + 4 for m in HISTORY)
    assert messages_tokens(HISTORY) == expected
    assert should_compact(HISTORY, limit=10) is True
    assert should_compact(HISTORY, limit=100_000) is False

    # 2) 필수 사실 점검
    summary = "주문 HB-8001, 금액 89,000원, 오전 9시 이후 수거"
    assert missing_facts(summary, ["HB-8001", "89,000"]) == []
    assert missing_facts(summary, ["HB-8001", "RT-2001", "89,000"]) == ["RT-2001"]
    assert missing_facts("", ["a", "b"]) == ["a", "b"]

    # 3) 압축
    mock_summary = "[요약] 목표: HB-8001 환불. 사실: 89,000원, 접수번호 RT-2001. 제약: 오전 9시 이후 수거."
    compacted, prompt = compact(HISTORY, keep_last=2, limit=10, mock=mock_summary)
    assert len(compacted) == 3
    assert compacted[0]["content"] == "[이전 대화 요약]\n" + mock_summary
    assert compacted[-2:] == HISTORY[-2:]
    assert messages_tokens(compacted) < messages_tokens(HISTORY)
    assert "HB-8001" in prompt and "89,000" in prompt
    assert prompt.startswith("다음 대화를 압축하세요.\n\n")
    assert prompt.count("\n") >= len(HISTORY) - 2
    assert missing_facts(compacted[0]["content"], ["HB-8001", "89,000", "오전 9시"]) == []

    unchanged, empty_prompt = compact(HISTORY, keep_last=2, limit=100_000, mock=mock_summary)
    assert unchanged == HISTORY and empty_prompt == ""

    # 4) 서브에이전트 위임
    report = "파손 상품은 7일 이내 사진 접수 시 보상됩니다[1]. 환불은 영업일 5일 안에 처리됩니다[2]."
    got = delegate("파손 반품의 환불 기간은?", DOCS, mock=report)
    assert got == report
    calls: list[dict] = []
    real_chat = llm.chat

    def spy(messages, **kw):
        calls.append({"messages": messages, **kw})
        return real_chat(messages, **kw)

    llm.chat = spy
    try:
        delegate("환불 기간은?", DOCS, mock=report)
    finally:
        llm.chat = real_chat
    sent = calls[0]["messages"]
    assert "[1] " + DOCS[0] in sent and "[2] " + DOCS[1] in sent
    assert sent.endswith("# 요청\n환불 기간은?")
    assert calls[0]["system"] == SUBAGENT_SYSTEM

    print("✅ 모든 테스트 통과!")
