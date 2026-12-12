"""순서가 뒤섞인 Batch API 결과를 custom_id 로 매칭한다."""

import json

lines = [
    json.dumps({"custom_id": "ticket-1003", "result": {"type": "succeeded", "message": {"content": [{"type": "text", "text": "배송"}]}}}),
    json.dumps({"custom_id": "ticket-1001", "result": {"type": "errored", "error": {"type": "invalid_request_error"}}}),
    json.dumps({"custom_id": "ticket-1002", "result": {"type": "succeeded", "message": {"content": [{"type": "text", "text": "환불"}]}}}),
    json.dumps({"custom_id": "ticket-1004", "result": {"type": "expired"}}),
]

parsed: dict[str, dict] = {}
buckets: dict[str, list[str]] = {"succeeded": [], "errored": [], "canceled": [], "expired": []}

for line in lines:
    row = json.loads(line)
    result = row["result"]
    parsed[row["custom_id"]] = result
    buckets[result["type"]].append(row["custom_id"])

print("유형별 건수:")
for kind, ids in buckets.items():
    print(f"  {kind:<10}: {len(ids)} {ids}")
print()
print("custom_id 로 매칭한 결과:")
for custom_id in sorted(parsed):
    print(f"  {custom_id}: {parsed[custom_id]['type']}")

print()
print("결과는 입력 순서와 다를 수 있으므로 순번으로 매칭하면 안 됩니다.")
print("errored·expired 는 청구되지 않지만, 재시도 정책을 정해야 합니다.")
print("결과 보관 기간은 29일이므로 받은 즉시 저장합니다.")
