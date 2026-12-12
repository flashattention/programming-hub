"""문서 인덱싱 상태 머신과 재시도·데드레터를 시뮬레이션한다.

실제 파이프라인에서는 각 단계가 큐·워커로 분리되지만, 상태 전이와 실패 처리는 같다.
"""

from collections import defaultdict

TRANSITIONS = {
    "received": "parsed",
    "parsed": "chunked",
    "chunked": "embedded",
    "embedded": "indexed",
}

# 문서별로 실패할 단계를 지정한다. 설명을 위한 고정 입력이다.
DOCS = [
    {"id": "doc-1", "fail_at": None},
    {"id": "doc-2", "fail_at": "embedded"},
    {"id": "doc-3", "fail_at": None},
    {"id": "doc-4", "fail_at": "parsed"},
]

MAX_RETRIES = 2


def run_pipeline(doc):
    state = "received"
    retries = defaultdict(int)
    history = [state]
    while state != "indexed":
        next_state = TRANSITIONS[state]
        if doc["fail_at"] == next_state and retries[next_state] < MAX_RETRIES:
            retries[next_state] += 1
            history.append(f"retry:{next_state}({retries[next_state]})")
            continue
        if doc["fail_at"] == next_state:
            state = "failed"
            history.append(state)
            break
        state = next_state
        history.append(state)
    return state, history


results = []
for doc in DOCS:
    state, history = run_pipeline(doc)
    results.append((doc["id"], state, history))
    print(f"[{doc['id']}] {state}")
    print(f"  {' -> '.join(history)}")

print("\n[요약]")
indexed = [doc_id for doc_id, state, _ in results if state == "indexed"]
failed = [doc_id for doc_id, state, _ in results if state == "failed"]
print(f"  indexed: {indexed}")
print(f"  dead-letter: {failed}")

print("\n[읽을 것]")
print("  - 같은 단계에서 재시도 한도를 넘으면 데드레터로 보낸다.")
print("  - 실패한 문서를 버리지 않고 원본 이벤트·이유·시도 횟수를 남긴다.")
print("  - 전환 전에 indexed 비율과 문서 수를 확인한다.")
print("  - 멱등 키를 쓰면 재처리해도 중복 청크가 생기지 않는다.")
