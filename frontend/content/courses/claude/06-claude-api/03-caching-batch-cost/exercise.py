"""과제: 캐시·배치 비용 계산과 결과 파싱.

네 함수의 TODO 를 채우세요.

  1. estimate_cost      — 모델 단가와 usage 로 비용을 계산한다. batch=True 면 50% 할인.
  2. cache_hit_rate     — 전체 입력 중 캐시 읽기 비율을 계산한다.
  3. split_batches      — 요청 목록을 최대 개수 단위로 나눈다.
  4. parse_batch_results — JSONL 결과를 custom_id 로 매칭하고 유형별로 분류한다.

실행하면 무엇이 왜 틀렸는지 한국어로 알려 준다.
"""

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
    # TODO 1: PRICING[model] 의 input/output/cache_write/cache_read 단가를 적용하세요.
    #   - 토큰 수 / 1,000,000 * 단가의 합
    #   - batch=True 이면 결과에 0.5 를 곱합니다.
    #   - 없는 모델, 음수/비정수 토큰은 ValueError.
    return 0.0


def cache_hit_rate(usage: dict) -> float:
    # TODO 2: cache_read_input_tokens / (input + cache_creation + cache_read).
    #   전체 입력이 0 이면 0.0 을 돌려주세요.
    return 0.0


def split_batches(requests: list, max_requests: int = 100_000) -> list[list]:
    # TODO 3: requests 를 max_requests 크기로 나눈 목록의 목록을 만드세요.
    #   순서를 유지하고, 0 이하/비정수 max_requests 는 ValueError.
    return []


def parse_batch_results(lines: Iterable[str]) -> dict:
    # TODO 4: 각 줄을 JSON 으로 읽어 custom_id 와 result.type 을 확인하세요.
    #   - 빈 줄은 건너뜁니다.
    #   - 결과 유형별 ID 목록과 by_custom_id dict 를 반환합니다.
    #   - 중복 custom_id, 잘못된 JSON, 알 수 없는 유형은 ValueError.
    return {}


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
