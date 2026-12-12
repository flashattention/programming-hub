"""예제 3: 트레이스 스팬으로 호출 트리와 자기 시간(self time)을 계산합니다.

- parent_span_id 로 트리를 만듭니다.
- self time = 스팬 duration - 자식 duration 합계 로, 실제 병목을 찾습니다.
- 오류 스팬의 속성(DB 종류, 쿼리)을 함께 보여 줍니다.

실행: python examples/03_trace_tree.py
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

TRACE_PATH = Path("data/traces.json")


def load_spans(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def print_tree(span: dict, children: dict[str, list[dict]], depth: int = 0) -> None:
    kids = children.get(span["span_id"], [])
    child_total = sum(k["duration_ms"] for k in kids)
    self_time = max(0, span["duration_ms"] - child_total)
    indent = "  " * depth
    marker = " ✗" if span["status"] == "ERROR" else ""
    print(
        f"{indent}- {span['name']} [{span['service']}] "
        f"{span['duration_ms']}ms (self {self_time}ms){marker}"
    )
    for child in sorted(kids, key=lambda x: x["start_ms"]):
        print_tree(child, children, depth + 1)


spans = load_spans(TRACE_PATH)
by_trace: dict[str, list[dict]] = defaultdict(list)
for span in spans:
    by_trace[span["trace_id"]].append(span)

for trace_id in sorted(by_trace):
    trace = by_trace[trace_id]
    children: dict[str, list[dict]] = defaultdict(list)
    roots = []
    for span in trace:
        if span["parent_span_id"] is None:
            roots.append(span)
        else:
            children[span["parent_span_id"]].append(span)

    print(f"=== trace {trace_id} ===")
    for root in roots:
        print_tree(root, children)

    self_times = []
    for span in trace:
        kids = children.get(span["span_id"], [])
        self_times.append((max(0, span["duration_ms"] - sum(k["duration_ms"] for k in kids)), span))
    self_times.sort(key=lambda item: item[0], reverse=True)
    print(f"- 가장 큰 self time: {self_times[0][1]['name']} ({self_times[0][0]}ms)")

    errors = [s for s in trace if s["status"] == "ERROR"]
    if errors:
        print("- 오류 스팬:")
        for span in errors:
            attrs = span.get("attributes", {})
            detail = f" {attrs}" if attrs else ""
            print(f"  - {span['name']} ({span['service']}){detail}")
    print()

print("트리에서 부모 duration 은 자식 duration 을 포함합니다.")
print("self time 이 큰 스팬이 실제 병목일 가능성이 높습니다.")
print("오류 전파: 자식이 실패하면 부모도 ERROR 로 표시되어 사용자 영향이 드러납니다.")
