"""여러 SDK 실행의 비용을 합산하고 세션 재개 인자를 만드는 예제."""

runs = [
    {"session_id": "sess_a", "total_cost_usd": 0.021, "usage": {"input_tokens": 3200, "output_tokens": 180}},
    {"session_id": "sess_a", "total_cost_usd": 0.008, "usage": {"input_tokens": 900, "output_tokens": 60}},
    {"session_id": "sess_b", "total_cost_usd": 0.034, "usage": {"input_tokens": 5100, "output_tokens": 240}},
]

total_cost = sum(run["total_cost_usd"] for run in runs)
total_in = sum(run["usage"]["input_tokens"] for run in runs)
total_out = sum(run["usage"]["output_tokens"] for run in runs)

print(f"실행 수: {len(runs)}")
print(f"누적 비용(추정): ${total_cost:.4f}")
print(f"누적 토큰: input={total_in:,}, output={total_out:,}")
print()

# 같은 세션을 이어가려면 마지막 실행의 session_id 를 보존한다.
last = runs[-1]
resume_options = {"resume": last["session_id"], "max_turns": 6}
print("재개 옵션 예시:", resume_options)
print("새 작업은 새 세션으로, 이어서 할 작업만 resume 으로 시작합니다.")
print()

# 비용은 세션별로도 본다. 어떤 작업이 비싼지 알아야 상한을 조정할 수 있다.
by_session: dict[str, float] = {}
for run in runs:
    by_session[run["session_id"]] = by_session.get(run["session_id"], 0.0) + run["total_cost_usd"]

for session_id, cost in sorted(by_session.items()):
    print(f"  {session_id}: ${cost:.4f}")
