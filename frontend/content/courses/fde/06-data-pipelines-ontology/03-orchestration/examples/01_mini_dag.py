"""예제 1: 의존성이 있는 작업을 위상 정렬해 실행하는 미니 DAG"""

import time
from collections import deque


def topo_order(deps: dict[str, list[str]]) -> list[str]:
    indeg = {n: 0 for n in deps}
    children = {n: [] for n in deps}
    for n, parents in deps.items():
        for p in parents:
            indeg[n] += 1
            children[p].append(n)
    queue = deque(n for n, d in indeg.items() if d == 0)
    order: list[str] = []
    while queue:
        n = queue.popleft()
        order.append(n)
        for c in children[n]:
            indeg[c] -= 1
            if indeg[c] == 0:
                queue.append(c)
    if len(order) != len(deps):
        raise ValueError("DAG 에 사이클이 있습니다")
    return order


def run_dag(tasks, deps, max_retries: int = 0, base_delay: float = 0.0):
    status: dict[str, str] = {}
    order = topo_order(deps)
    for name in order:
        if any(status[p] != "success" for p in deps[name]):
            status[name] = "skipped"
            continue
        for attempt in range(max_retries + 1):
            try:
                tasks[name]()
                status[name] = "success"
                break
            except Exception:
                if attempt == max_retries:
                    status[name] = "failed"
                else:
                    time.sleep(min(base_delay * (2**attempt), 1.0))
    return status, order


deps = {
    "extract": [],
    "validate": ["extract"],
    "load": ["validate"],
    "reconcile": ["load"],
    "notify": ["reconcile"],
}
tasks = {name: (lambda n=name: print("run", n)) for name in deps}

status, order = run_dag(tasks, deps)
print("order:", order)
print("status:", status)

try:
    topo_order({"a": ["b"], "b": ["a"]})
except ValueError as e:
    print("cycle:", e)
