"""정답: 캐시·배치 비용 계산과 결과 파싱."""

from __future__ import annotations

import json
from typing import Iterable

# 달러 / 100만 토큰. 작성 시점 공개 가격을 예시로 옮긴 값이다.
PRICING = {
    "claude-fable-5-2": {"input": 8.0, "output": 40.0, "cache_write": 10.0, "cache_read": 0.2},
    "claude-opus-5-5": {"input": 4.0, "output": 20.0, "cache_write": 5.0, "cache_read": 0.2},
    "claude-sonnet-5-5": {"input": 2.0, "output": 10.0, "cache_write": 2.5, "cache_read": 0.1},
    "claude-haiku-5-5": {"input": 0.1, "output": 0.5, "cache_write": 0.125, "cache_read": 0.01},
}
RESULT_TYPES = {"succeeded", "errored", "canceled", "expired"}


def _token(usage: dict, key: str) -> int:
    value = usage.get(key, 0)
    if value is None:
        return 0
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f"usage.{key} 는 0 이상의 정수여야 합니다")
    return value


def estimate_cost(model: str, usage: dict, *, batch: bool = False) -> float:
    if model not in PRICING:
        raise ValueError(f"가격표에 없는 모델입니다: {model}")
    if not isinstance(usage, dict):
        raise ValueError("usage 는 dict 여야 합니다")

    price = PRICING[model]
    cost = (
        _token(usage, "input_tokens") * price["input"]
        + _token(usage, "output_tokens") * price["output"]
        + _token(usage, "cache_creation_input_tokens") * price["cache_write"]
        + _token(usage, "cache_read_input_tokens") * price["cache_read"]
    ) / 1_000_000
    return cost * 0.5 if batch else cost


def cache_hit_rate(usage: dict) -> float:
    if not isinstance(usage, dict):
        raise ValueError("usage 는 dict 여야 합니다")
    total = (
        _token(usage, "input_tokens")
        + _token(usage, "cache_creation_input_tokens")
        + _token(usage, "cache_read_input_tokens")
    )
    if total == 0:
        return 0.0
    return _token(usage, "cache_read_input_tokens") / total


def split_batches(requests: list, max_requests: int = 100_000) -> list[list]:
    if not isinstance(requests, list):
        raise ValueError("requests 는 목록이어야 합니다")
    if not isinstance(max_requests, int) or isinstance(max_requests, bool) or max_requests < 1:
        raise ValueError("max_requests 는 1 이상의 정수여야 합니다")
    return [requests[index : index + max_requests] for index in range(0, len(requests), max_requests)]


def parse_batch_results(lines: Iterable[str]) -> dict:
    buckets: dict[str, list[str]] = {kind: [] for kind in RESULT_TYPES}
    by_custom_id: dict[str, dict] = {}

    for line in lines:
        if not isinstance(line, str):
            raise ValueError("결과 줄은 문자열이어야 합니다")
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError("결과 줄이 올바른 JSON 이 아닙니다") from exc
        if not isinstance(row, dict):
            raise ValueError("결과 줄은 JSON 객체여야 합니다")

        custom_id = row.get("custom_id")
        if not isinstance(custom_id, str) or not custom_id:
            raise ValueError("custom_id 가 없습니다")
        if custom_id in by_custom_id:
            raise ValueError(f"custom_id 가 중복됩니다: {custom_id}")

        result = row.get("result")
        if not isinstance(result, dict):
            raise ValueError(f"{custom_id}: result 객체가 없습니다")
        kind = result.get("type")
        if kind not in RESULT_TYPES:
            raise ValueError(f"{custom_id}: 알 수 없는 결과 유형입니다: {kind}")

        by_custom_id[custom_id] = result
        buckets[kind].append(custom_id)

    return {**buckets, "by_custom_id": by_custom_id}


# ---- 자가 채점 ---------------------------------------------------------------
usage = {
    "input_tokens": 30_000,
    "output_tokens": 1_000,
    "cache_creation_input_tokens": 0,
    "cache_read_input_tokens": 20_000,
}
cost = estimate_cost("claude-sonnet-5-5", usage)
assert abs(cost - 0.072) < 1e-9, "Sonnet 5.5 예시 비용은 $0.072 여야 합니다"
batch_cost = estimate_cost("claude-sonnet-5-5", usage, batch=True)
assert abs(batch_cost - 0.036) < 1e-9, "배치는 50% 할인입니다"
assert abs(estimate_cost("claude-haiku-5-5", {"input_tokens": 100_000}) - 0.01) < 1e-9, "Haiku 입력 10만 토큰은 $0.01 입니다"
assert abs(estimate_cost("claude-opus-5-5", {"output_tokens": 1_000}) - 0.02) < 1e-9, "Opus 출력 1,000토큰은 $0.02 입니다"

try:
    estimate_cost("claude-unknown", usage)
except ValueError:
    pass
else:
    raise AssertionError("가격표에 없는 모델은 ValueError 여야 합니다")

try:
    estimate_cost("claude-sonnet-5-5", {"input_tokens": -1})
except ValueError:
    pass
else:
    raise AssertionError("음수 토큰은 ValueError 여야 합니다")

assert cache_hit_rate(usage) == 0.4, "캐시 적중률은 cache_read / 전체 입력입니다"
assert cache_hit_rate({}) == 0.0, "입력이 없으면 적중률은 0 입니다"
assert cache_hit_rate({"input_tokens": 100}) == 0.0, "캐시 읽기가 없으면 0 입니다"

items = list(range(5))
chunks = split_batches(items, max_requests=2)
assert [len(chunk) for chunk in chunks] == [2, 2, 1], "최대 개수 단위로 나누세요"
assert chunks[0] == [0, 1] and chunks[-1] == [4], "순서를 유지하세요"
assert split_batches(items, max_requests=10) == [items], "한도보다 적으면 한 덩어리입니다"
assert split_batches([], max_requests=10) == [], "빈 목록은 빈 결과입니다"
for bad_max in (0, -1, 1.5):
    try:
        split_batches(items, max_requests=bad_max)
    except ValueError:
        pass
    else:
        raise AssertionError("1 미만이거나 정수가 아닌 max_requests 는 ValueError 여야 합니다")

lines = [
    json.dumps({"custom_id": "t2", "result": {"type": "succeeded", "message": {"content": []}}}),
    "",
    json.dumps({"custom_id": "t1", "result": {"type": "errored", "error": {"type": "invalid_request_error"}}}),
    json.dumps({"custom_id": "t3", "result": {"type": "expired"}}),
    json.dumps({"custom_id": "t2b", "result": {"type": "succeeded", "message": {"content": []}}}),
]
parsed = parse_batch_results(lines)
assert parsed.get("succeeded") == ["t2", "t2b"], "성공 ID 를 입력 순서대로 모으세요"
assert parsed.get("errored") == ["t1"], "오류 결과를 분류하세요"
assert parsed.get("expired") == ["t3"], "만료 결과를 분류하세요"
assert parsed.get("canceled") == [], "취소가 없으면 빈 목록입니다"
assert parsed.get("by_custom_id", {}).get("t2", {}).get("type") == "succeeded", "custom_id 로 결과를 매칭하세요"

duplicate = [lines[0], lines[0]]
try:
    parse_batch_results(duplicate)
except ValueError:
    pass
else:
    raise AssertionError("중복 custom_id 는 ValueError 여야 합니다")

print("✅ 모든 테스트 통과!")
