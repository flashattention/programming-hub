"""얇은 LLM 래퍼. 키가 있으면 실제 모델(Anthropic 우선, 없으면 OpenAI)을, 없으면 결정적 Mock 을 쓴다.

메시지·도구 형식은 Anthropic Messages API 를 따른다.

    from hublab import llm

    r = llm.chat("서울의 수도는?", system="한 문장으로 답한다")
    r.text, r.tool_calls, r.stop_reason, r.usage

    # 도구 호출
    tools = [{"name": "get_weather", "description": "도시의 날씨 조회",
              "input_schema": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}}]
    r = llm.chat("서울 날씨 알려줘", tools=tools)
    r.tool_calls[0].name, r.tool_calls[0].input

    # 구조화 출력: JSON Schema 를 주면 r.data 에 dict 가 들어온다
    r = llm.chat("김철수(32)의 정보를 추출해", json_schema={...})

Mock 모드 (API 키 없음 — 기본)
- `mock=` 로 응답을 직접 지정하면 그대로 돌려준다. 강의 예제를 결정적으로 만들 때 쓴다.
    mock="고정 응답"                              → 텍스트
    mock={"tool": "get_weather", "input": {...}}   → 도구 호출
    mock={"data": {...}}                           → 구조화 출력
    mock=[a, b, c]                                 → 대화의 assistant 턴 수에 따라 순서대로
    mock=lambda messages: ...                      → 함수
  실제 키가 있으면 mock 은 무시되고 진짜 모델이 답한다.
- `mock` 이 없으면 규칙 기반으로 흉내 낸다: 도구가 있으면 질문과 가장 겹치는 도구를 부르고,
  도구 결과가 이미 있으면 그 결과를 요약하고, 스키마가 있으면 스키마에 맞는 값을 만들고,
  그 밖에는 프롬프트에서 질문과 가장 겹치는 문장을 뽑아 답한다(추출식). 추론은 하지 않는다.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

DEFAULT_ANTHROPIC_MODEL = "claude-haiku-5-5"
DEFAULT_OPENAI_MODEL = "gpt-5-mini"


@dataclass
class ToolCall:
    id: str
    name: str
    input: dict


@dataclass
class Response:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    data: Any = None  # json_schema 를 줬을 때의 구조화 결과
    stop_reason: str = "end_turn"  # end_turn | tool_use | max_tokens
    usage: dict = field(default_factory=dict)  # {"input_tokens": n, "output_tokens": n}
    model: str = "mock"
    mock: bool = True

    def to_message(self) -> dict:
        """이 응답을 대화 기록에 그대로 붙일 수 있는 assistant 메시지로 바꾼다."""
        blocks: list[dict] = []
        if self.text:
            blocks.append({"type": "text", "text": self.text})
        for c in self.tool_calls:
            blocks.append({"type": "tool_use", "id": c.id, "name": c.name, "input": c.input})
        return {"role": "assistant", "content": blocks or self.text}


def provider() -> str:
    """지금 쓰는 백엔드: 'anthropic' | 'openai' | 'mock'."""
    if os.environ.get("HUB_MOCK") == "1" or os.environ.get("HUB_FORCE_MOCK") == "1":
        return "mock"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    return "mock"


def is_mock() -> bool:
    return provider() == "mock"


def tool_result(call: ToolCall | str, content: Any, *, is_error: bool = False) -> dict:
    """도구 실행 결과를 담은 user 메시지를 만든다 (여러 개면 content 리스트를 합쳐 한 메시지로 보낸다)."""
    cid = call.id if isinstance(call, ToolCall) else call
    text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False, default=str)
    block = {"type": "tool_result", "tool_use_id": cid, "content": text}
    if is_error:
        block["is_error"] = True
    return {"role": "user", "content": [block]}


def _normalize(messages: str | list[dict]) -> list[dict]:
    if isinstance(messages, str):
        return [{"role": "user", "content": messages}]
    return [dict(m) for m in messages]


def chat(
    messages: str | list[dict],
    *,
    system: str | None = None,
    tools: list[dict] | None = None,
    json_schema: dict | None = None,
    model: str | None = None,
    max_tokens: int = 1024,
    temperature: float | None = None,
    mock: Any = None,
) -> Response:
    msgs = _normalize(messages)
    p = provider()
    if p == "anthropic":
        return _anthropic(msgs, system, tools, json_schema, model, max_tokens, temperature)
    if p == "openai":
        return _openai(msgs, system, tools, json_schema, model, max_tokens, temperature)
    return _mock(msgs, system, tools, json_schema, mock)


def stream(messages: str | list[dict], **kw) -> Iterator[str]:
    """텍스트 조각을 차례로 내놓는다. (Mock·OpenAI 는 완성된 응답을 단어 단위로 흘린다)"""
    msgs = _normalize(messages)
    if provider() == "anthropic" and not kw.get("tools") and not kw.get("json_schema"):
        import anthropic

        args: dict = {"model": kw.get("model") or os.environ.get("HUB_MODEL") or DEFAULT_ANTHROPIC_MODEL, "max_tokens": kw.get("max_tokens", 1024), "messages": msgs}
        if kw.get("system"):
            args["system"] = kw["system"]
        with anthropic.Anthropic().messages.stream(**args) as s:
            yield from s.text_stream
        return
    text = chat(msgs, **kw).text
    for piece in re.findall(r"\S+\s*", text):
        yield piece


# ------------------------------------------------------------------ 실제 모델
def _anthropic(msgs, system, tools, json_schema, model, max_tokens, temperature) -> Response:
    import anthropic

    args: dict = {"model": model or os.environ.get("HUB_MODEL") or DEFAULT_ANTHROPIC_MODEL, "max_tokens": max_tokens, "messages": msgs}
    if system:
        args["system"] = system
    if temperature is not None:
        args["temperature"] = temperature
    tools = list(tools or [])
    if json_schema:
        tools.append({"name": "respond", "description": "최종 답을 이 스키마에 맞춰 제출한다.", "input_schema": json_schema})
        args["tool_choice"] = {"type": "tool", "name": "respond"}
    if tools:
        args["tools"] = tools
    r = anthropic.Anthropic().messages.create(**args)
    out = Response(model=r.model, mock=False, stop_reason=r.stop_reason or "end_turn", usage={"input_tokens": r.usage.input_tokens, "output_tokens": r.usage.output_tokens})
    for b in r.content:
        if b.type == "text":
            out.text += b.text
        elif b.type == "tool_use":
            if json_schema and b.name == "respond":
                out.data = b.input
                out.stop_reason = "end_turn"
            else:
                out.tool_calls.append(ToolCall(b.id, b.name, dict(b.input)))
    if out.data is not None and not out.text:
        out.text = json.dumps(out.data, ensure_ascii=False)
    return out


def _openai(msgs, system, tools, json_schema, model, max_tokens, temperature) -> Response:
    from openai import OpenAI

    oai: list[dict] = [{"role": "system", "content": system}] if system else []
    for m in msgs:
        c = m["content"]
        if isinstance(c, str):
            oai.append({"role": m["role"], "content": c})
            continue
        text = "".join(b.get("text", "") for b in c if b.get("type") == "text")
        calls = [b for b in c if b.get("type") == "tool_use"]
        results = [b for b in c if b.get("type") == "tool_result"]
        if calls:
            oai.append({"role": "assistant", "content": text or None, "tool_calls": [{"id": b["id"], "type": "function", "function": {"name": b["name"], "arguments": json.dumps(b["input"], ensure_ascii=False)}} for b in calls]})
        elif results:
            for b in results:
                oai.append({"role": "tool", "tool_call_id": b["tool_use_id"], "content": b["content"] if isinstance(b["content"], str) else json.dumps(b["content"], ensure_ascii=False)})
        else:
            oai.append({"role": m["role"], "content": text})
    args: dict = {"model": model or os.environ.get("HUB_OPENAI_MODEL") or DEFAULT_OPENAI_MODEL, "messages": oai, "max_completion_tokens": max(max_tokens, 2048)}
    fns = [{"type": "function", "function": {"name": t["name"], "description": t.get("description", ""), "parameters": t["input_schema"]}} for t in (tools or [])]
    if json_schema:
        fns.append({"type": "function", "function": {"name": "respond", "description": "최종 답을 이 스키마에 맞춰 제출한다.", "parameters": json_schema}})
        args["tool_choice"] = {"type": "function", "function": {"name": "respond"}}
    if fns:
        args["tools"] = fns
    r = OpenAI().chat.completions.create(**args)
    msg = r.choices[0].message
    out = Response(text=msg.content or "", model=r.model, mock=False, usage={"input_tokens": r.usage.prompt_tokens, "output_tokens": r.usage.completion_tokens})
    for c in msg.tool_calls or []:
        payload = json.loads(c.function.arguments or "{}")
        if json_schema and c.function.name == "respond":
            out.data = payload
        else:
            out.tool_calls.append(ToolCall(c.id, c.function.name, payload))
    if out.tool_calls:
        out.stop_reason = "tool_use"
    if out.data is not None and not out.text:
        out.text = json.dumps(out.data, ensure_ascii=False)
    return out


# ------------------------------------------------------------------ Mock
_WORD = re.compile(r"[0-9A-Za-z가-힣_]+")
_STOP = {"알려줘", "알려", "해줘", "해", "줘", "좀", "뭐야", "뭐", "어때", "얼마야", "얼마", "찾아줘", "찾아", "검색해줘", "검색", "조회", "보여줘", "주세요",
         "무엇", "무엇인가", "what", "is", "the", "a", "of", "please", "tell", "me", "show", "find", "get"}


def _features(text: str) -> set[str]:
    """겹침 계산용 특징: 영문·숫자 단어 + 한글 글자 2-gram (조사·어미가 달라도 겹치게)."""
    out: set[str] = set()
    for w in _WORD.findall(text.lower()):
        if re.search(r"[가-힣]", w):
            out |= {w[i : i + 2] for i in range(len(w) - 1)} or {w}
        elif w not in _STOP:
            out.add(w)
    return out


def _text_of(content: Any) -> str:
    if isinstance(content, str):
        return content
    parts = []
    for b in content or []:
        if isinstance(b, str):
            parts.append(b)
        elif b.get("type") == "text":
            parts.append(b.get("text", ""))
        elif b.get("type") == "tool_result":
            c = b.get("content", "")
            parts.append(c if isinstance(c, str) else _text_of(c))
    return "\n".join(parts)


def _approx_tokens(text: str) -> int:
    return max(1, len(text.encode("utf-8")) // 3)


def _from_schema(schema: dict, text: str, depth: int = 0) -> Any:
    """스키마에 맞는 그럴듯한 값을 프롬프트에서 뽑아 만든다 (결정적)."""
    t = schema.get("type")
    if "enum" in schema:
        low = text.lower()
        return next((e for e in schema["enum"] if str(e).lower() in low), schema["enum"][0])
    if "const" in schema:
        return schema["const"]
    if "default" in schema:
        return schema["default"]
    if isinstance(t, list):
        t = next((x for x in t if x != "null"), "string")
    if t == "object" or "properties" in schema:
        props = schema.get("properties", {})
        nums = iter(re.findall(r"(?<![\w.-])-?\d+(?:\.\d+)?", text))
        out = {}
        for k, sub in props.items():
            st = sub.get("type")
            if st in ("integer", "number") and "enum" not in sub:
                n = next(nums, "0")
                out[k] = int(float(n)) if st == "integer" else float(n)
            else:
                out[k] = _from_schema({**sub, "_tool_hint": schema.get("_tool_hint", "")} if isinstance(sub, dict) else sub, text, depth + 1)
        return out
    if t == "array":
        return [_from_schema(schema.get("items", {"type": "string"}), text, depth + 1)] if depth < 3 and schema.get("minItems", 0) else []
    if t == "integer":
        m = re.search(r"-?\d+", text)
        return int(m.group()) if m else 0
    if t == "number":
        m = re.search(r"-?\d+(?:\.\d+)?", text)
        return float(m.group()) if m else 0.0
    if t == "boolean":
        return True
    q = re.search(r"[\"'“‘「]([^\"'”’」]{1,80})[\"'”’」]", text)
    if q:
        return q.group(1)
    line = text.strip().splitlines()[-1] if text.strip() else ""
    hint = _features(schema.get("description", "") + " " + schema.get("_tool_hint", ""))
    keep = [w for w in re.findall(r"[0-9A-Za-z가-힣_\-]+", line) if w.lower() not in _STOP and not (_features(w) & hint)]
    return " ".join(keep)[:80] or line[:80]


def _pick_tool(tools: list[dict], query: str) -> dict:
    q = _features(query)
    qc = set(re.findall(r"[가-힣]", query))

    def score(t: dict) -> float:
        desc = t["name"].replace("_", " ") + " " + t.get("description", "")
        return len(q & _features(desc)) + 0.2 * len(qc & set(re.findall(r"[가-힣]", desc)))

    return max(tools, key=score)


def _extractive(question: str, context: str) -> str:
    sents = [s.strip() for s in re.split(r"(?<=[.!?。다요])\s+|\n+", context) if len(s.strip()) > 8]
    q = _features(question)
    scored = sorted(((len(q & _features(s)), -i, s) for i, s in enumerate(sents) if s.strip() != question.strip() and "?" not in s), reverse=True)
    best = [s for sc, _, s in scored[:2] if sc >= 1]
    return " ".join(best)


def _mock(msgs: list[dict], system: str | None, tools, json_schema, mock: Any) -> Response:
    turns = sum(1 for m in msgs if m["role"] == "assistant")
    prompt_text = (system or "") + "\n" + "\n".join(_text_of(m["content"]) for m in msgs)
    usage_in = _approx_tokens(prompt_text)

    def done(r: Response) -> Response:
        out_text = r.text + "".join(json.dumps(c.input, ensure_ascii=False) for c in r.tool_calls)
        r.usage = {"input_tokens": usage_in, "output_tokens": _approx_tokens(out_text or "x")}
        if r.tool_calls:
            r.stop_reason = "tool_use"
        return r

    def from_item(item: Any) -> Response:
        if isinstance(item, Response):
            return item
        if isinstance(item, str):
            return Response(text=item)
        if isinstance(item, dict):
            if "tool" in item:
                return Response(text=item.get("text", ""), tool_calls=[ToolCall(item.get("id", f"toolu_mock_{turns}"), item["tool"], dict(item.get("input", {})))])
            if "tools" in item:
                return Response(text=item.get("text", ""), tool_calls=[ToolCall(c.get("id", f"toolu_mock_{turns}_{i}"), c["tool"], dict(c.get("input", {}))) for i, c in enumerate(item["tools"])])
            if "data" in item:
                return Response(text=json.dumps(item["data"], ensure_ascii=False), data=item["data"])
            if "text" in item:
                return Response(text=item["text"])
        raise TypeError(f"mock 항목을 해석할 수 없습니다: {item!r}")

    if mock is not None:
        if isinstance(mock, Callable):  # type: ignore[arg-type]
            return done(from_item(mock(msgs)))
        if isinstance(mock, list):
            return done(from_item(mock[min(turns, len(mock) - 1)]))
        return done(from_item(mock))

    last = msgs[-1] if msgs else {"role": "user", "content": ""}
    last_user_text = next((_text_of(m["content"]) for m in reversed(msgs) if m["role"] == "user" and isinstance(m["content"], str)), _text_of(last["content"]))
    has_tool_result = isinstance(last["content"], list) and any(b.get("type") == "tool_result" for b in last["content"] if isinstance(b, dict))

    if json_schema:
        data = _from_schema(json_schema, last_user_text)
        return done(Response(text=json.dumps(data, ensure_ascii=False), data=data))
    if tools and not has_tool_result:
        t = _pick_tool(tools, last_user_text)
        return done(Response(tool_calls=[ToolCall(f"toolu_mock_{turns}", t["name"], _from_schema({**t.get("input_schema", {"type": "object"}), "_tool_hint": t["name"].replace("_", " ") + " " + t.get("description", "")}, last_user_text))]))
    if has_tool_result:
        return done(Response(text=f"[Mock] 도구 결과를 바탕으로 답합니다: {_text_of(last['content'])[:300]}"))
    question = last_user_text.strip().splitlines()[-1] if last_user_text.strip() else ""
    qs = [ln for ln in last_user_text.splitlines() if "?" in ln or ln.strip().startswith(("질문", "Q:", "Question"))]
    if qs:
        question = qs[-1]
    hit = _extractive(question, prompt_text)
    if hit:
        return done(Response(text=f"[Mock] {hit}"))
    return done(Response(text=f"[Mock 응답] '{question[:60]}' 에 대한 모의 답변입니다. API 키를 설정하면 실제 모델이 답합니다."))
